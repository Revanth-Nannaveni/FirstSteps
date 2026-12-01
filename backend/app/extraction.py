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

from . import documents
from .product_data import OPTIONS, FabricLine, Garment, ProductData

MODEL = os.environ.get("EXTRACTION_MODEL", "claude-opus-5-5")
MAX_AOP_COLOURS = 10  # the most print colours an AOP can have (checklist D.6)


class ExtractionError(RuntimeError):
    """Extraction could not run or returned nothing usable; the message is shown to the user."""


class TechPackExtract(BaseModel):
    """What Claude read: the product data (with the header and fabric lines) and what it had to infer."""
    pack_description: str  # the document's own wording, e.g. 5PK BS
    customer: str
    product_data: ProductData
    uncertain: list[str]  # fields filled by inference rather than read directly, as "BS4: fabric classification"
    sources: list[str] = []  # what each uploaded file was sent as, and anything left out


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
The material may be tech pack pages, design artwork, buyer CADs, line sheets or quote sheets (as text), in any mix;
combine what they say about the same style.

Fill the schema from what the document shows. Rules:
- Garments: one entry per garment in the pack, named exactly as the document labels it (e.g. "BS1" for "BS - 1").
- Fields with a fixed list of choices (below) must use one of those values exactly, or "" when none fits or the
  document does not say. Never invent a value. A blank field is better than a guess: blanks are asked of the user.
- fabric_composition: map to the closest listed value (e.g. "100% BCI Cotton" -> "100% Cotton"); keep the exact
  wording in the fabric line's composition.
- fabric_classification (is the fabric plain or patterned?): decide for every garment from the artwork, swatches
  and fabric lines. A plain colour with no print reference is "Solid Dyed"; a heather is "Melange"; a print
  repeated over the whole garment is "AOP (All Over Print)"; a print placed to the garment panel shape is
  "Engineered Print"; woven-in stripes or checks are "Yarn Dyed Stripe" / "Yarn Dyed Check"; a print on rib
  fabric is "Printed Rib".
- shade (Solid Dyed garments; dyeing cost varies by shade depth): if the document does not state the depth,
  judge it from the colour name, Pantone / colour code or swatch: white or optic white -> "White (Bleached)";
  undyed / natural / for later dyeing -> "RFD (Ready for Dyeing)"; pastels and pale tints -> "Light Shade";
  mid tones -> "Medium Shade"; navy, black, bottle green, burgundy and similar -> "Dark Shade" or
  "Extra Dark Shade". List a judged shade in uncertain.
- AOP garments: aop_colours = number of distinct print colours, not counting the ground (count them in the
  artwork when not stated; at most 10); aop_repeat_size = the repeat as stated or measured (e.g. "20 x 25 cm");
  aop_coverage_pct = share of the fabric covered by print, estimated from the artwork; aop_ground_colour = the
  base colour; aop_technique = as stated (pigment, reactive, discharge, khadi, blotch, digital), else "".
  List estimated values in uncertain.
- Embellishments (does the garment carry embroidery or a placement print?): look at the artwork as well as
  the text. A print placed on the garment is "Placement Print"; any stitched motif (including 3D, applique or
  "EMB" callouts, e.g. "3D EMBROIDERY EAR") is "Embroidery" (or "Applique"); fill print and embroidery
  details (technique, size, colours, position, embroidery_type, stitch count) when shown.
- product_data.fabric_lines: every fabric line as printed, split into its parts.
- product_data.style_no, customer_season and country_of_origin: as printed in the header (COO = country of origin).
- Every field must be present. Use "" for any text or number the document does not state; write numbers as
  digits only (e.g. "190" for GSM).
- uncertain: list each field you filled by inference rather than reading it directly, as "<garment>: <field>".

Choices:
""" + "\n".join(f"- {key}: {', '.join(values)}" for key, values in OPTIONS.items())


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
        raise ExtractionError("upload the tech pack first")
    try:
        batch = documents.to_batch(paths)
    except documents.DocumentError as e:
        raise ExtractionError(str(e))
    content = batch.blocks + [{"type": "text", "text": (
        "Extract the product data from this tech pack. The files are: " + "; ".join(batch.notes) + ".")}]
    result = call_model(content)
    result.sources = batch.notes
    # Belt and braces: drop any choice the model returned that is not on First Steps' lists.
    for garment in result.product_data.garments:
        for key, values in OPTIONS.items():
            current = getattr(garment, key, None)
            if isinstance(current, str) and current and current not in values:
                result.uncertain.append(f"{garment.name}: {key} '{current}' is not a listed choice")
                setattr(garment, key, "")
            elif isinstance(current, list):
                setattr(garment, key, [v for v in current if v in values])
        if garment.aop_colours is not None and garment.aop_colours > MAX_AOP_COLOURS:
            result.uncertain.append(f"{garment.name}: AOP colours {garment.aop_colours} is over the "
                                    f"{MAX_AOP_COLOURS}-colour maximum")
    if result.product_data.pack_type and result.product_data.pack_type not in OPTIONS["pack_type"]:
        result.uncertain.append(f"pack type '{result.product_data.pack_type}' is not a listed choice")
        result.product_data.pack_type = ""
    return result

