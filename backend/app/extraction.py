# """Read product data from a tech pack (images or PDF) with Claude.

# The result is a proposal: it fills the product data form for the user to check, and anything the
# document does not state is left blank so the "missing information" prompt asks for it.
# """
# from __future__ import annotations

# import base64
# import os
# import re
# from pathlib import Path

# import anthropic
# from pydantic import BaseModel, create_model

# from . import documents
# from .product_data import OPTIONS, FabricLine, Garment, ProductData

# MODEL = os.environ.get("EXTRACTION_MODEL", "claude-opus-5-5")
# MAX_AOP_COLOURS = 10  # the most print colours an AOP can have (checklist D.6)


# class ExtractionError(RuntimeError):
#     """Extraction could not run or returned nothing usable; the message is shown to the user."""


# class TechPackExtract(BaseModel):
#     """What Claude read: the product data (with the header and fabric lines) and what it had to infer."""
#     pack_description: str  # the document's own wording, e.g. 5PK BS
#     customer: str
#     product_data: ProductData
#     uncertain: list[str]  # fields filled by inference rather than read directly, as "BS4: fabric classification"
#     sources: list[str] = []  # what each uploaded file was sent as, and anything left out


# # The schema sent to the model. Structured output rejects schemas with many optional or nullable fields
# # ("Schema is too complex"), so every field is required and numbers travel as text ("" when not stated).
# def _flat(model: type[BaseModel], skip: set[str] = set()) -> type[BaseModel]:
#     fields = {name: (list[str] if f.annotation == list[str] else str, ...)
#               for name, f in model.model_fields.items() if name not in skip}
#     return create_model(f"Read{model.__name__}", **fields)


# ReadGarment = _flat(Garment)
# ReadFabricLine = _flat(FabricLine, skip={"line_text"})
# ReadProductData = create_model(
#     "ReadProductData", pack_type=(str, ...), style_no=(str, ...), customer_season=(str, ...),
#     country_of_origin=(str, ...), garments=(list[ReadGarment], ...), fabric_lines=(list[ReadFabricLine], ...))


# class ModelOutput(BaseModel):
#     pack_description: str
#     customer: str
#     product_data: ReadProductData
#     uncertain: list[str]


# def _number(text: str) -> float | None:
#     found = re.search(r"-?\d+(?:\.\d+)?", text.replace(",", ""))
#     return float(found.group()) if found else None


# def _to_model(read: BaseModel, model: type[BaseModel]) -> BaseModel:
#     values = {}
#     for name, f in model.model_fields.items():
#         if not hasattr(read, name):
#             continue
#         value = getattr(read, name)
#         if f.annotation in (float | None, int | None):
#             number = _number(value)
#             value = None if number is None else (int(number) if f.annotation == int | None else number)
#         values[name] = value
#     return model(**values)


# def _to_extract(out: ModelOutput) -> TechPackExtract:
#     pd = out.product_data
#     return TechPackExtract(
#         pack_description=out.pack_description, customer=out.customer, uncertain=list(out.uncertain),
#         product_data=ProductData(
#             pack_type=pd.pack_type, style_no=pd.style_no, customer_season=pd.customer_season,
#             country_of_origin=pd.country_of_origin,
#             garments=[_to_model(g, Garment) for g in pd.garments],
#             fabric_lines=[_to_model(line, FabricLine) for line in pd.fabric_lines]))


# SYSTEM = """You read garment tech packs for First Steps Babywear's costing team and extract product data.
# The material may be tech pack pages, design artwork, buyer CADs, line sheets or quote sheets (as text), in any mix;
# combine what they say about the same style.

# Fill the schema from what the document shows. Rules:
# - Garments: one entry per garment in the pack, named exactly as the document labels it (e.g. "BS1" for "BS - 1").
# - Fields with a fixed list of choices (below) must use one of those values exactly, or "" when none fits or the
#   document does not say. Never invent a value. A blank field is better than a guess: blanks are asked of the user.
# - fabric_composition: map to the closest listed value (e.g. "100% BCI Cotton" -> "100% Cotton"); keep the exact
#   wording in the fabric line's composition.
# - fabric_classification (is the fabric plain or patterned?): decide for every garment from the artwork, swatches
#   and fabric lines. A plain colour with no print reference is "Solid Dyed"; a heather is "Melange"; a print
#   repeated over the whole garment is "AOP (All Over Print)"; a print placed to the garment panel shape is
#   "Engineered Print"; woven-in stripes or checks are "Yarn Dyed Stripe" / "Yarn Dyed Check"; a print on rib
#   fabric is "Printed Rib".
# - shade (Solid Dyed garments; dyeing cost varies by shade depth): if the document does not state the depth,
#   judge it from the colour name, Pantone / colour code or swatch: white or optic white -> "White (Bleached)";
#   undyed / natural / for later dyeing -> "RFD (Ready for Dyeing)"; pastels and pale tints -> "Light Shade";
#   mid tones -> "Medium Shade"; navy, black, bottle green, burgundy and similar -> "Dark Shade" or
#   "Extra Dark Shade". List a judged shade in uncertain.
# - AOP garments: aop_colours = number of distinct print colours, not counting the ground (count them in the
#   artwork when not stated; at most 10); aop_repeat_size = the repeat as stated or measured (e.g. "20 x 25 cm");
#   aop_coverage_pct = share of the fabric covered by print, estimated from the artwork; aop_ground_colour = the
#   base colour; aop_technique = as stated (pigment, reactive, discharge, khadi, blotch, digital), else "".
#   List estimated values in uncertain.
# - Embellishments (does the garment carry embroidery or a placement print?): look at the artwork as well as
#   the text. A print placed on the garment is "Placement Print"; any stitched motif (including 3D, applique or
#   "EMB" callouts, e.g. "3D EMBROIDERY EAR") is "Embroidery" (or "Applique"); fill print and embroidery
#   details (technique, size, colours, position, embroidery_type, stitch count) when shown.
# - product_data.fabric_lines: every fabric line as printed, split into its parts.
# - product_data.style_no, customer_season and country_of_origin: as printed in the header (COO = country of origin).
# - Every field must be present. Use "" for any text or number the document does not state; write numbers as
#   digits only (e.g. "190" for GSM).
# - uncertain: list each field you filled by inference rather than reading it directly, as "<garment>: <field>".

# Choices:
# """ + "\n".join(f"- {key}: {', '.join(values)}" for key, values in OPTIONS.items())


# def call_model(content: list[dict]) -> TechPackExtract:
#     """One structured-output request. Kept separate so tests can replace it."""
#     try:
#         client = anthropic.Anthropic()
#         response = client.beta.messages.parse(
#             model=MODEL,
#             max_tokens=16000,
#             output_config={"effort": "medium"},
#             # On a policy decline the API re-runs the request on a fallback model it picks.
#             betas=["server-side-fallback-2026-07-01"],
#             fallbacks="default",
#             system=SYSTEM,
#             messages=[{"role": "user", "content": content}],
#             output_format=ModelOutput,
#         )
#     except anthropic.AuthenticationError:
#         raise ExtractionError("the Claude API key is missing or invalid (set ANTHROPIC_API_KEY on the server)")
#     except anthropic.RateLimitError:
#         raise ExtractionError("the Claude API is busy; try again in a minute")
#     except anthropic.APIStatusError as e:
#         raise ExtractionError(f"the Claude API returned an error ({e.status_code}: {e.message})")
#     except anthropic.APIConnectionError:
#         raise ExtractionError("could not reach the Claude API")
#     except TypeError:  # the SDK found no credentials at all
#         raise ExtractionError("the Claude API is not configured on the server: set ANTHROPIC_API_KEY and restart it")
#     if response.stop_reason == "refusal":
#         raise ExtractionError("the model declined to read this document")
#     if response.stop_reason == "max_tokens" or response.parsed_output is None:
#         raise ExtractionError("the document was too long to read in one go")
#     return _to_extract(response.parsed_output)


# def extract(paths: list[Path]) -> TechPackExtract:
#     if not paths:
#         raise ExtractionError("upload the tech pack first")
#     try:
#         batch = documents.to_batch(paths)
#     except documents.DocumentError as e:
#         raise ExtractionError(str(e))
#     content = batch.blocks + [{"type": "text", "text": (
#         "Extract the product data from this tech pack. The files are: " + "; ".join(batch.notes) + ".")}]
#     result = call_model(content)
#     result.sources = batch.notes
#     # Belt and braces: drop any choice the model returned that is not on First Steps' lists.
#     for garment in result.product_data.garments:
#         for key, values in OPTIONS.items():
#             current = getattr(garment, key, None)
#             if isinstance(current, str) and current and current not in values:
#                 result.uncertain.append(f"{garment.name}: {key} '{current}' is not a listed choice")
#                 setattr(garment, key, "")
#             elif isinstance(current, list):
#                 setattr(garment, key, [v for v in current if v in values])
#         if garment.aop_colours is not None and garment.aop_colours > MAX_AOP_COLOURS:
#             result.uncertain.append(f"{garment.name}: AOP colours {garment.aop_colours} is over the "
#                                     f"{MAX_AOP_COLOURS}-colour maximum")
#     if result.product_data.pack_type and result.product_data.pack_type not in OPTIONS["pack_type"]:
#         result.uncertain.append(f"pack type '{result.product_data.pack_type}' is not a listed choice")
#         result.product_data.pack_type = ""
#     return result

"""Read product data from a tech pack (images or PDF) with Claude.

The result is a proposal: it fills the product data form for the user to check, and anything the
document does not state is left blank so the "missing information" prompt asks for it.
"""
from __future__ import annotations

import base64
import json
import os
import re
from pathlib import Path

import anthropic
from pydantic import BaseModel, ValidationError, create_model, model_validator

from . import documents, progress
from .product_data import (COMPONENT_KINDS, OPTIONS, STRICT_FIELDS, Component, FabricLine, Garment, ProductData,
                           _norm)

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


# What the model returns. It answers in plain JSON following a template (TEMPLATE below), not with the API's
# structured output: that compiles the schema into a grammar with a size limit, which a checklist this size
# exceeds ("The compiled grammar is too large"). These models read the answer leniently instead: every field has a
# default, numbers travel as text ("" when not stated), and a number, null or single value is accepted where text or
# a list is expected, so one odd value never loses the whole reading.
class _Lenient(BaseModel):
    @model_validator(mode="before")
    @classmethod
    def _coerce(cls, data):
        if not isinstance(data, dict):
            return data
        out = dict(data)
        for name, f in cls.model_fields.items():
            if name not in out:
                continue
            value = out[name]
            if f.annotation is str:
                out[name] = "" if value is None else (f"{value:g}" if isinstance(value, float) else str(value))
            elif f.annotation == list[str]:
                items = value if isinstance(value, list) else ([] if value in (None, "") else [value])
                out[name] = [str(v) for v in items if v not in (None, "")]
            elif value is None:
                out[name] = []
        return out


def _flat(model: type[BaseModel], skip: set[str] = set(), nested: dict | None = None) -> type[BaseModel]:
    nested = nested or {}
    fields = {}
    for name, f in model.model_fields.items():
        if name in skip:
            continue
        if name in nested:
            fields[name] = (list[nested[name]], [])
        elif f.annotation == list[str]:
            fields[name] = (list[str], [])
        else:
            fields[name] = (str, "")
    return create_model(f"Read{model.__name__}", __base__=_Lenient, **fields)


ReadComponent = _flat(Component)
# The AI says which picture shows the garment; the server works out the file and page from it.
PICTURE_FROM_SERVER = {"picture_source", "picture_member", "picture_page"}
NOT_READ = PICTURE_FROM_SERVER | {"custom_fields"}  # filled by the server or the user, not the AI
ReadGarment = _flat(Garment, skip=NOT_READ, nested={"components": ReadComponent})
ReadFabricLine = _flat(FabricLine, skip={"line_text"})
HEADER = ("pack_type", "pack_units", "style_no", "customer_season", "country_of_origin", "department", "gender_age",
          "size_range", "notes")
ReadProductData = create_model(
    "ReadProductData", __base__=_Lenient, **{k: (str, "") for k in HEADER},
    garments=(list[ReadGarment], []), fabric_lines=(list[ReadFabricLine], []))


class ModelOutput(_Lenient):
    garment_count: str = ""  # written first, so the loading bar knows how much is still to come
    pack_description: str = ""
    customer: str = ""
    product_data: ReadProductData = ReadProductData()
    uncertain: list[str] = []


def _template(model: type[BaseModel]) -> dict:
    """An empty example of a model, used to show the model the exact JSON shape to answer in."""
    out = {}
    for name, f in model.model_fields.items():
        if f.annotation is str:
            out[name] = ""
        elif f.annotation == list[str]:
            out[name] = []
        else:  # a list of objects, or a nested object
            inner = getattr(f.annotation, "__args__", (f.annotation,))[0]
            out[name] = [_template(inner)] if f.annotation != inner else _template(inner)
    return out


TEMPLATE = json.dumps(_template(ModelOutput), separators=(",", ":"))


def _number(text: str) -> float | None:
    found = re.search(r"-?\d+(?:\.\d+)?", text.replace(",", ""))
    return float(found.group()) if found else None


def _to_model(read: BaseModel, model: type[BaseModel]) -> BaseModel:
    values = {}
    for name, f in model.model_fields.items():
        if not hasattr(read, name):
            continue
        value = getattr(read, name)
        if name == "components":
            value = [Component(**c.model_dump()) for c in value]
        elif f.annotation in (float | None, int | None):
            number = _number(value)
            value = None if number is None else (int(number) if f.annotation == int | None else number)
        values[name] = value
    return model(**values)


def _to_extract(out: ModelOutput) -> TechPackExtract:
    pd = out.product_data
    return TechPackExtract(
        pack_description=out.pack_description, customer=out.customer, uncertain=list(out.uncertain),
        product_data=ProductData(
            **{k: getattr(pd, k) for k in HEADER},
            garments=[_to_model(g, Garment) for g in pd.garments],
            fabric_lines=[_to_model(line, FabricLine) for line in pd.fabric_lines]))


SYSTEM = """You read garment tech packs for First Steps Babywear's costing team and extract product data.
The material may be tech pack pages, design artwork, buyer CADs, sample request forms, line sheets, BOMs or quote
sheets, from any customer and in any layout, in any mix; combine what they say about the same style.

Fill the schema from what the documents show. Rules:
- A spreadsheet is given sheet by sheet ("[sheet NAME]"). Read all of them and combine what they say about each
  style: one sheet may hold the header, another the BOM, fabrics, colourways or trims. A sheet of lookup or dropdown
  lists only holds the possible choices, and is not product data.
- Garments: one entry per garment in the pack, named exactly as the document labels it (e.g. "BS1", "TOP 1").
  A pack of sets (e.g. "3PK" of top + bottom outfits, pyjama sets, 2-piece sets): give every garment of the same
  outfit the same set_name ("Set 1", "Set 2"... or the document's own name for the set), and say how many units the
  pack holds in pack_units (e.g. "3 sets", "5 pieces"). Single garments have set_name "".
- colour: the garment's colourway as written (name and code, e.g. "Tofu 11-4801 TCX").
- block: the block / pattern / fit reference that applies to the garment as written (e.g. "NEW CREW O/S BLOCK",
  "UH-BOTTOMS-04 OVERSIZED"), else "".
- Keep values as the document writes them. Never round, convert or force a value onto a list:
  - fabric_composition: exactly as stated for the garment's main body fabric (e.g. "97% BCI Cotton / 3% Elastane").
    Use a listed value only when it says the same thing.
  - fabric_construction: as stated (e.g. "Seersucker Lycra Jersey", "Waffle", "2x2 Rib") unless a listed value
    says the same thing.
  - gsm: as written, including ranges ("280-300"), digits only, no unit. "" when not stated anywhere. A GSM printed
    on a fabric label, swatch or approval photo counts; say so in uncertain.
  - Other choice fields (product_category, pack_type, neck, opening, techniques, embroidery_type): use the listed
    value when one fits; otherwise the document's own short wording. Lists (finishes, features, embellishments,
    trims): listed values where they fit, plus the document's own short name for anything else it specifies
    (e.g. "Rib Hem Band", "CF Button Placket", "Back Neck Tape", "Internal Elastic").
- fabric_classification, shade and stripe_repeat MUST be one of their listed values or "" (they select rates).
- fabric_classification (is the fabric plain or patterned?): decide for every garment from the artwork, swatches
  and fabric lines. A plain colour with no print reference is "Solid Dyed"; a heather is "Melange"; a print
  repeated over the whole garment is "AOP (All Over Print)"; a print placed to the garment panel shape is
  "Engineered Print"; woven-in stripes or checks are "Yarn Dyed Stripe" / "Yarn Dyed Check"; a print on rib
  fabric is "Printed Rib".
- shade (Solid Dyed garments; dyeing cost varies by shade depth): if the document does not state the depth,
  judge it from the colour name, Pantone / colour code or swatch: white or optic white -> "White (Bleached)";
  undyed / natural / for later dyeing -> "RFD (Ready for Dyeing)"; pastels, pale tints and off-whites ->
  "Light Shade"; mid tones -> "Medium Shade"; navy, black, bottle green, burgundy and similar -> "Dark Shade" or
  "Extra Dark Shade". List a judged shade in uncertain.
- AOP garments: aop_colours = number of distinct print colours, not counting the ground (count them in the
  artwork when not stated; at most 10); aop_repeat_size = the repeat as stated or measured (e.g. "20 x 25 cm");
  aop_coverage_pct = share of the fabric covered by print, estimated from the artwork; aop_ground_colour = the
  base colour; aop_technique = as stated, else "". List estimated values in uncertain.
- Embellishments (does the garment carry embroidery, a print, a badge or patch?): look at the artwork as well as
  the text. A print placed on the garment is "Placement Print"; any stitched motif (including 3D, applique, "EMB"
  callouts, embroidered tapes) is "Embroidery" (or "Applique"); a woven or printed badge is "Badge"; fill print and
  embroidery details (technique, size, colours, position, embroidery_type, stitch count) when shown.
- An item is either an embellishment or a trim, never both: badges and patches go under embellishments only.
- components: one line per costed item the tick boxes don't size or count, with kind (one of """ + ", ".join(COMPONENT_KINDS) + """),
  item, quantity per garment, size and specification (material, technique, colour, placement, artwork reference)
  as written. Include every badge, patch, button, snap, zip, elastic, tape, drawcord, bow, label and any fabric
  part made of another fabric (rib cuffs, neck tape, placket). Leave quantity or size "" when not stated.
- notes (per garment and for the pack): short instructions that change cost and fit nowhere else (e.g. "topstitch
  DTM", "need elastane adding to spec", "scale buttons to sample").
- picture: each page, slide or image is labelled "[Picture N: file, page P]" (or "slide P", or for a spreadsheet
  "picture K, sheet S, row R": it shows the product of that row). For every garment give the picture that
  shows it best, preferring a clear front view of that garment alone (a flat sketch, CAD or photo) over a page of
  text, as "Picture N"; picture_box = the area around that garment on the picture as "x0,y0,x1,y1" in thousandths
  of the picture's width and height from the top left (e.g. "60,120,480,610"), close around the garment and its
  own label but leaving out other garments; picture_caption = a short description (e.g. "Top 1 cream waffle top,
  front view"). Leave all three "" when no picture shows the garment.
- product_data.fabric_lines: every fabric line as printed, one per garment part, split into its parts (gsm as
  written, ranges kept). When the document gives a part's fabric without a line, make a line for it.
- Header: style_no, customer_season, country_of_origin (COO), department (e.g. Nightwear), gender_age (e.g. Baby
  Boys, 0-24M), size_range as printed; "" when not stated.
- Leave out every field the document does not state (do not write "" or []), so a pack of many garments stays
  short; always give each garment's name. A blank is better than a guess: blanks are asked of the user.
- garment_count: always the first field: how many garment entries you are about to write.
- uncertain: list each field you filled by inference rather than reading it directly, as "<garment>: <field>".
- pack_description: the document's own name for the pack (e.g. "BABY BOYS 3PK WAFFLE"); customer: the buyer / brand.

Answer with ONE JSON object only, no text before or after it, in this shape minus the blank fields. Repeat the garment, component
and fabric line objects as many times as needed (or leave the list empty); every value is a string or a list of
strings:
""" + TEMPLATE + """

Listed values:
""" + "\n".join(f"- {key}: {', '.join(values)}" for key, values in OPTIONS.items())


def parse_answer(text: str) -> ModelOutput:
    """The JSON object in the model's answer (tolerating a ```json fence or a stray line around it)."""
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ExtractionError("the AI's answer had no product data in it; try again")
    try:
        return ModelOutput.model_validate(json.loads(text[start:end + 1]))
    except (json.JSONDecodeError, ValidationError) as e:
        raise ExtractionError(f"the AI's answer could not be read ({type(e).__name__}); try again") from e


def written(text: str) -> float:
    """How much of the answer (0 to 1) is in the text received so far, by the garments started out of those announced."""
    total = re.search(r'"garment_count"\s*:\s*"?(\d+)', text)
    start = text.find('"garments"')
    if start < 0:
        return 0
    if '"fabric_lines"' in text[start:]:
        return 0.95
    done = max(0, len(re.findall(r'"name"\s*:', text[start:])) - 1)  # the last one is still being written
    return 0.9 * min(1, done / max(1, int(total.group(1)) if total else 2 * done))


def call_model(content: list[dict]) -> TechPackExtract:
    """One request, streamed (a large pack can take minutes to read). Kept separate so tests can replace it."""
    try:
        client = anthropic.Anthropic()
        with client.beta.messages.stream(
            model=MODEL,
            max_tokens=128_000,  # the model's limit: a buyer's CAD deck can hold 70+ garments
            output_config={"effort": "medium"},
            # On a policy decline the API re-runs the request on a fallback model it picks.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            system=SYSTEM,
            messages=[{"role": "user", "content": content}],
        ) as stream:
            bar, text = progress.current.get(), ""
            bar.at(5, until=20, pace=40)  # the AI looks through the files before it writes anything
            for piece in stream.text_stream:
                text += piece
                if "}" in piece:
                    bar.at(20 + 60 * written(text))
            response = stream.get_final_message()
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
    if response.stop_reason == "max_tokens":
        raise ExtractionError("the document was too long to read in one go")
    text = "".join(block.text for block in response.content if getattr(block, "type", "") == "text")
    return _to_extract(parse_answer(text))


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
    _locate_pictures(result, paths, batch.views)
    refine_picture_boxes(result, paths)
    all_compositions(result.product_data)
    return tidy(result)



LOCATE = """You find garments on one page of a garment tech pack. The page has a red grid drawn over it: numbers along
the edges run from 0 to 1000 across (left to right) and down (top to bottom), with a line every 100 and a faint line
every 50. For each garment named below, give the box around that garment's own picture (photo, flat sketch or CAD)
on this page, read off the grid as "x0,y0,x1,y1": tight around the garment itself, including its label if the label
is right next to it, but leaving out other garments, text boxes, colour swatches and logos. When two garments are
drawn touching (e.g. a top over a bottom), split at the line where one ends and the other begins.
Answer with one JSON object only: {"boxes": [{"number": <the garment's number in the list>, "box": "x0,y0,x1,y1"}]}. Use "" for a
garment that is not on this page."""


def call_locate(page_jpeg: bytes, garments: list[tuple[str, str]]) -> dict[str, str]:
    """Boxes for the named garments on one gridded page, by garment name. Kept separate so tests can replace it."""
    client = anthropic.Anthropic()
    names = "\n".join(f"{n}. {name}: {caption}" if caption else f"{n}. {name}" for n, (name, caption) in enumerate(garments, 1))
    response = client.messages.create(
        model=MODEL, max_tokens=4000, output_config={"effort": "medium"}, system=LOCATE,
        messages=[{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                         "data": base64.standard_b64encode(page_jpeg).decode()}},
            {"type": "text", "text": "Garments to find on this page:\n" + names}]}])
    text = "".join(b.text for b in response.content if getattr(b, "type", "") == "text")
    start, end = text.find("{"), text.rfind("}")
    found = json.loads(text[start:end + 1]).get("boxes", []) if 0 <= start < end else []
    return _boxes_by_name(found, garments)


def _boxes_by_name(found: list, garments: list[tuple[str, str]]) -> dict[str, str]:
    """The answer goes by list number: a name often comes back with its description attached, and would not match."""
    boxes = {}
    for b in found:
        number = str(b.get("number", "")).strip() if isinstance(b, dict) else ""
        if number.isdigit() and 1 <= int(number) <= len(garments):
            boxes[_norm(garments[int(number) - 1][0])] = str(b.get("box", ""))
    return boxes


def refine_picture_boxes(result: TechPackExtract, paths: list[Path]) -> None:
    """The first reading finds the right page for each garment but places its box only roughly. Ask again per page,
    with a numbered grid drawn on it, for each garment's exact box; keep the rough box when that fails."""
    from concurrent.futures import ThreadPoolExecutor
    pages: dict[tuple[str, str, int], list[Garment]] = {}
    for g in result.product_data.garments:
        if g.picture_source and g.picture_page is not None:
            pages.setdefault((g.picture_source, g.picture_member, g.picture_page), []).append(g)
    by_name = {p.name: p for p in paths}

    def locate(item):
        (source, member, page), garments = item
        try:
            grid = documents.grid_page(by_name[source], member, page)
            return garments, call_locate(grid, [(g.name, g.picture_caption) for g in garments])
        except Exception:  # noqa: BLE001 - a failed refinement only means the rough box is kept
            return garments, {}

    bar = progress.current.get()
    with ThreadPoolExecutor(max_workers=4) as pool:
        for n, (garments, boxes) in enumerate(pool.map(locate, pages.items()), 1):
            bar.at(80 + 19 * n / len(pages))
            for g in garments:
                box = boxes.get(_norm(g.name), "")
                if documents._box(box, 1000, 1000):
                    g.picture_box = box


MAIN_PARTS = ("body", "main", "self", "shell", "all")


def all_compositions(pd: ProductData) -> None:
    """A garment made of more than one fabric gets every fabric's composition, by part, from its fabric lines:
    "Body: 97% BCI Cotton / 3% Elastane; Rib cuffs: 100% Cotton". The main body fabric comes first; parts in the
    same fabric are named together. A garment with one fabric keeps its composition as read."""
    for garment in pd.garments:
        by_fabric: dict[str, tuple[str, list[str]]] = {}
        for line in pd.fabric_lines:
            if _norm(line.garment) != _norm(garment.name) or not line.composition.strip():
                continue
            entry = by_fabric.setdefault(_norm(line.composition), (line.composition.strip(), []))
            part = line.part.strip() or "Other"
            if part not in entry[1]:
                entry[1].append(part)
        if len(by_fabric) < 2:
            continue
        main = _norm(garment.fabric_composition)
        ordered = sorted(by_fabric.items(), key=lambda kv: (
            not (kv[0] == main or any(p.lower().startswith(MAIN_PARTS) for p in kv[1][1]))))
        garment.fabric_composition = "; ".join(f"{', '.join(parts)}: {text}" for _, (text, parts) in ordered)


def _locate_pictures(result: TechPackExtract, paths: list[Path], views: list[dict]) -> None:
    """Turn each garment's "Picture N" into the uploaded file and page it is; clear a reference to no picture."""
    for garment in result.product_data.garments:
        found = re.search(r"\d+", garment.picture or "")
        n = int(found.group()) if found else 0
        if 1 <= n <= len(views):
            view = views[n - 1]
            garment.picture = f"Picture {n}"
            garment.picture_source = paths[view["file"]].name
            garment.picture_member = view["member"]
            garment.picture_page = view["page"]
            if not garment.picture_caption:
                garment.picture_caption = view["label"]
        else:
            garment.picture = garment.picture_box = garment.picture_caption = ""


def tidy(result: TechPackExtract) -> TechPackExtract:
    """Checks on what the model returned, the same for any customer's tech pack:
    - the fields that select rates (STRICT_FIELDS) must be listed values, else they are cleared and asked for;
    - other values outside First Steps' lists are kept as written and listed for the user to check;
    - a listed value written differently ("95% cotton/5% elastane") is set to the listed spelling;
    - an item ticked as both embellishment and trim is kept as an embellishment only."""
    lowered = {key: {_norm(v): v for v in values} for key, values in OPTIONS.items()}
    for garment in result.product_data.garments:
        label = garment.name or "garment"
        for key, values in OPTIONS.items():
            current = getattr(garment, key, None)
            if isinstance(current, str) and current:
                listed = lowered[key].get(_norm(current))
                if listed:
                    setattr(garment, key, listed)
                elif key in STRICT_FIELDS:
                    result.uncertain.append(f"{label}: {key.replace('_', ' ')} '{current}' is not a listed choice")
                    setattr(garment, key, "")
                elif key in ("product_category", "fabric_composition", "fabric_construction") and "; " not in current:
                    result.uncertain.append(f"{label}: {key.replace('_', ' ')} '{current}' kept as written "
                                            "(not one of the listed choices)")
            elif isinstance(current, list):
                setattr(garment, key, list(dict.fromkeys(lowered[key].get(_norm(v), v) for v in current if v.strip())))
        both = [t for t in garment.trims if _norm(t) in set(map(_norm, garment.embellishments))]
        if both:
            garment.trims = [t for t in garment.trims if t not in both]
            result.uncertain.append(f"{label}: {', '.join(both)} kept under embellishments only, not trims")
        if garment.aop_colours is not None and garment.aop_colours > MAX_AOP_COLOURS:
            result.uncertain.append(f"{label}: AOP colours {garment.aop_colours} is over the "
                                    f"{MAX_AOP_COLOURS}-colour maximum")
    pd = result.product_data
    if pd.pack_type and (listed := lowered["pack_type"].get(_norm(pd.pack_type))):
        pd.pack_type = listed
    elif pd.pack_type:
        result.uncertain.append(f"pack type '{pd.pack_type}' kept as written (not one of the listed choices)")
    result.uncertain = _grouped(result.uncertain, [g.name for g in pd.garments if g.name])
    return result


def _grouped(notes: list[str], labels: list[str]) -> list[str]:
    """The same note for several garments once: "TOP 1, TOP 2: fabric construction 'Waffle' kept as written"."""
    by_text: dict[str, list[str]] = {}
    for note in dict.fromkeys(notes):
        label = next((lb for lb in labels if note.startswith(f"{lb}: ")), None)
        key, who = (note[len(label) + 2:], label) if label else (note, None)
        by_text.setdefault(key, []).append(who) if who else by_text.setdefault(key, [])
    return [f"{', '.join(who)}: {text}" if who else text for text, who in by_text.items()]