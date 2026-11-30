"""Read product data from a tech pack (images or PDF) with Claude.

The result is a proposal: it fills the product data form for the user to check, and anything the
document does not state is left blank so the "missing information" prompt asks for it.
"""
from __future__ import annotations

import base64
import os
import re
from pathlib import Path

import anthropic
from pydantic import BaseModel, create_model

from .product_data import OPTIONS, FabricLine, Garment, ProductData

MODEL = os.environ.get("EXTRACTION_MODEL", "claude-opus-5-5")
IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif"}
PDF = ".pdf"


class ExtractionError(RuntimeError):
    """Extraction could not run or returned nothing usable; the message is shown to the user."""


class TechPackExtract(BaseModel):
    """What Claude read: the product data (with the header and fabric lines) and what it had to infer."""
    pack_description: str  # the document's own wording, e.g. 5PK BS
    customer: str
    product_data: ProductData
    uncertain: list[str]  # fields filled by inference rather than read directly, as "BS4: fabric classification"


# The schema sent to the model. Structured output rejects schemas with many optional or nullable fields
# ("Schema is too complex"), so every field is required and numbers travel as text ("" when not stated).
def _flat(model: type[BaseModel], skip: set[str] = set()) -> type[BaseModel]:
    fields = {name: (list[str] if f.annotation == list[str] else str, ...)
              for name, f in model.model_fields.items() if name not in skip}
    return create_model(f"Read{model.__name__}", **fields)


ReadGarment = _flat(Garment)
ReadFabricLine = _flat(FabricLine, skip={"line_text"})
ReadProductData = create_model(
    "ReadProductData", pack_type=(str, ...), style_no=(str, ...), customer_season=(str, ...),
    country_of_origin=(str, ...), garments=(list[ReadGarment], ...), fabric_lines=(list[ReadFabricLine], ...))


class ModelOutput(BaseModel):
    pack_description: str
    customer: str
    product_data: ReadProductData
    uncertain: list[str]


def _number(text: str) -> float | None:
    found = re.search(r"-?\d+(?:\.\d+)?", text.replace(",", ""))
    return float(found.group()) if found else None


def _to_model(read: BaseModel, model: type[BaseModel]) -> BaseModel:
    values = {}
    for name, f in model.model_fields.items():
        if not hasattr(read, name):
            continue
        value = getattr(read, name)
        if f.annotation in (float | None, int | None):
            number = _number(value)
            value = None if number is None else (int(number) if f.annotation == int | None else number)
        values[name] = value
    return model(**values)


def _to_extract(out: ModelOutput) -> TechPackExtract:
    pd = out.product_data
    return TechPackExtract(
        pack_description=out.pack_description, customer=out.customer, uncertain=list(out.uncertain),
        product_data=ProductData(
            pack_type=pd.pack_type, style_no=pd.style_no, customer_season=pd.customer_season,
            country_of_origin=pd.country_of_origin,
            garments=[_to_model(g, Garment) for g in pd.garments],
            fabric_lines=[_to_model(line, FabricLine) for line in pd.fabric_lines]))


SYSTEM = """You read garment tech packs for First Steps Babywear's costing team and extract product data.

Fill the schema from what the document shows. Rules:
- Garments: one entry per garment in the pack, named exactly as the document labels it (e.g. "BS1" for "BS - 1").
- Fields with a fixed list of choices (below) must use one of those values exactly, or "" when none fits or the
  document does not say. Never invent a value. A blank field is better than a guess: blanks are asked of the user.
- fabric_composition: map to the closest listed value (e.g. "100% BCI Cotton" -> "100% Cotton"); keep the exact
  wording in the fabric line's composition.
- fabric_classification: an all-over print on a base colour is "AOP (All Over Print)"; a heather is "Melange";
  a plain colour with no print reference is "Solid Dyed".
- shade: only when the document states the depth or the colour makes it unambiguous; otherwise "".
- Embellishments: a placement print or embroidery on the garment (e.g. "3D EMBROIDERY EAR") goes in embellishments,
  with its details when shown.
- product_data.fabric_lines: every fabric line as printed, split into its parts.
- product_data.style_no, customer_season and country_of_origin: as printed in the header (COO = country of origin).
- Every field must be present. Use "" for any text or number the document does not state; write numbers as
  digits only (e.g. "190" for GSM).
- uncertain: list each field you filled by inference rather than reading it directly, as "<garment>: <field>".

Choices:
""" + "\n".join(f"- {key}: {', '.join(values)}" for key, values in OPTIONS.items())


def _content_block(path: Path) -> dict:
    suffix = path.suffix.lower()
    data = base64.standard_b64encode(path.read_bytes()).decode("utf-8")
    if suffix in IMAGE_TYPES:
        return {"type": "image", "source": {"type": "base64", "media_type": IMAGE_TYPES[suffix], "data": data}}
    if suffix == PDF:
        return {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": data}}
    raise ExtractionError(f"{path.name}: only images (png, jpg, webp, gif) and PDFs can be read")


def call_model(content: list[dict]) -> TechPackExtract:
    """One structured-output request. Kept separate so tests can replace it."""
    try:
        client = anthropic.Anthropic()
        response = client.beta.messages.parse(
            model=MODEL,
            max_tokens=16000,
            output_config={"effort": "medium"},
            # On a policy decline the API re-runs the request on a fallback model it picks.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=SYSTEM,
            messages=[{"role": "user", "content": content}],
            output_format=ModelOutput,
        )
    except anthropic.AuthenticationError:
        raise ExtractionError("the Claude API key is missing or invalid (set ANTHROPIC_API_KEY on the server)")
    except anthropic.RateLimitError:
        raise ExtractionError("the Claude API is busy; try again in a minute")
    except anthropic.APIStatusError as e:
        raise ExtractionError(f"the Claude API returned an error ({e.status_code}: {e.message})")
    except anthropic.APIConnectionError:
        raise ExtractionError("could not reach the Claude API")
    except TypeError:  # the SDK found no credentials at all
        raise ExtractionError("the Claude API is not configured on the server: set ANTHROPIC_API_KEY and restart it")
    if response.stop_reason == "refusal":
        raise ExtractionError("the model declined to read this document")
    if response.stop_reason == "max_tokens" or response.parsed_output is None:
        raise ExtractionError("the document was too long to read in one go")
    return _to_extract(response.parsed_output)


def extract(paths: list[Path]) -> TechPackExtract:
    if not paths:
        raise ExtractionError("upload the tech pack (image or PDF) first")
    content = [_content_block(p) for p in paths]
    content.append({"type": "text", "text": "Extract the product data from this tech pack."})
    result = call_model(content)
    # Belt and braces: drop any choice the model returned that is not on First Steps' lists.
    for garment in result.product_data.garments:
        for key, values in OPTIONS.items():
            current = getattr(garment, key, None)
            if isinstance(current, str) and current and current not in values:
                result.uncertain.append(f"{garment.name}: {key} '{current}' is not a listed choice")
                setattr(garment, key, "")
            elif isinstance(current, list):
                setattr(garment, key, [v for v in current if v in values])
    if result.product_data.pack_type and result.product_data.pack_type not in OPTIONS["pack_type"]:
        result.uncertain.append(f"pack type '{result.product_data.pack_type}' is not a listed choice")
        result.product_data.pack_type = ""
    return result

