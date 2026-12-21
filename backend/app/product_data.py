# """Product data read from a tech pack, per First Steps' "Development Tech Pack Analysis Checklist for Costing".

# The option lists are the checklist's own (sections A-H). Which fields count as required, and how products
# are matched, are first proposals to confirm with First Steps; both live here so they change in one place.
# """
# from __future__ import annotations

# from pydantic import BaseModel

# OPTIONS: dict[str, list[str]] = {
#     "pack_type": ["Single Garment Pack", "3pk Bodysuit", "2pk Bodysuit", "5pk Sleepsuit", "2-Piece Set", "3-Piece Set",
#                   "Gift Set", "Multipack", "Layette Set", "Nightwear Set"],
#     "product_category": ["Bodysuit", "Sleepsuit", "Romper", "T-Shirt", "Polo Shirt", "Legging", "Jogger", "Short",
#                          "Dress", "Sweatshirt", "Hoodie", "Bib", "Hat", "Mittens", "Other"],
#     "fabric_composition": ["100% Cotton", "95% Cotton / 5% Elastane", "CVC", "Others"],
#     "fabric_construction": ["Interlock", "Single Jersey", "1x1 Rib", "Fleece", "Others"],
#     "fabric_classification": ["Solid Dyed", "AOP (All Over Print)", "Engineered Print", "Yarn Dyed Stripe",
#                               "Yarn Dyed Check", "Melange", "Space Dyed", "Printed Rib"],
#     "shade": ["White (Bleached)", "RFD (Ready for Dyeing)", "Light Shade", "Medium Shade", "Dark Shade",
#               "Extra Dark Shade"],
#     "aop_technique": ["Pigment Print", "Reactive Print", "Discharge Print", "Khadi Print", "Blotch Print",
#                       "Digital Print"],
#     "stripe_repeat": ["Feeder stripes", "Auto stripes"],
#     "finishes": ["Silicon Wash", "Bio Wash", "Peach Finish", "Brush Back", "Anti-Pilling Finish",
#                  "Antibacterial Finish"],
#     "neck": ["Self Fabric Binding", "Rib Neck", "Flat Knit Collar", "Polo Collar"],
#     "opening": ["Shoulder Opening", "Front Opening", "Back Opening"],
#     "features": ["Pocket", "Kangaroo Pocket", "Hood", "Gusset", "Side Slit", "Cuffs", "Waistband"],
#     "embellishments": ["Placement Print", "Embroidery", "Patch", "Badge", "Heat Transfer", "Applique",
#                        "Combination Technique"],
#     "print_technique": ["Non-PVC Print", "Pigment Print", "Reactive Print", "Discharge Print", "Khadi Print",
#                         "Puff Print", "Glitter Print", "Flock Print", "HD Print", "Foil Print"],
#     "embroidery_type": ["Normal Stitch Embroidery", "Applique Embroidery", "3D Applique Embroidery",
#                         "Boucle Embroidery", "Cornellie Embroidery", "Scallop Embroidery"],
#     "trims": ["Ring Snap", "Cap Snap", "Plastic Button", "Zipper", "Waist Elastic", "Buttonhole Elastic", "Bow",
#               "Lace", "Badge", "Twill Tape", "Drawcord"],
# }

# SOLID = "Solid Dyed"
# AOP = "AOP (All Over Print)"
# YARN_DYED = ("Yarn Dyed Stripe", "Yarn Dyed Check")
# EMBROIDERY = ("Embroidery", "Applique")


# class Garment(BaseModel):
#     name: str = ""  # the tech pack's own label, e.g. BS1
#     product_category: str = ""
#     # C. Fabric
#     fabric_composition: str = ""
#     fabric_construction: str = ""
#     gsm: float | None = None
#     yarn_count: str = ""
#     fabric_classification: str = ""
#     shade: str = ""
#     # D. Printing: AOP
#     aop_colours: int | None = None
#     aop_repeat_size: str = ""
#     aop_coverage_pct: float | None = None
#     aop_ground_colour: str = ""
#     aop_technique: str = ""
#     # D. Printing: yarn dyed
#     yarn_colours: int | None = None
#     stripe_width: str = ""
#     stripe_repeat: str = ""
#     # E. Finish
#     finishes: list[str] = []
#     # F. Construction
#     neck: str = ""
#     opening: str = ""
#     features: list[str] = []
#     # G. Embellishment
#     embellishments: list[str] = []
#     print_technique: str = ""
#     print_size: str = ""  # width x height
#     print_colours: int | None = None
#     print_position: str = ""
#     print_coverage: str = ""
#     embroidery_type: str = ""
#     embroidery_stitch_count: int | None = None
#     embroidery_size: str = ""
#     embroidery_colours: int | None = None
#     # H. Trims
#     trims: list[str] = []


# class FabricLine(BaseModel):
#     """One fabric line of the tech pack, e.g. "BS 1 - Body_RI10451_100% BCI Cotton_1x1 Rib 190 GSM_..."."""
#     garment: str = ""  # the garment label it belongs to, e.g. BS1
#     part: str = ""  # Body, Binding, ALL, 3D Embroidery Ear...
#     fabric_code: str = ""  # e.g. RI10451
#     composition: str = ""  # as written, e.g. 100% BCI Cotton
#     construction: str = ""  # as written, e.g. 1x1 Rib
#     gsm: float | None = None
#     colour_code: str = ""  # e.g. WH190750
#     colour_name: str = ""  # e.g. Classic Ivory
#     print_reference: str = ""  # artwork / print reference, e.g. RBA-26-5904 R
#     print_technique: str = ""  # as written, e.g. Pigment 2-way
#     line_text: str = ""  # the whole line as printed


# class ProductData(BaseModel):
#     pack_type: str = ""
#     garments: list[Garment] = []
#     fabric_lines: list[FabricLine] = []
#     # As read from the tech pack header.
#     style_no: str = ""
#     customer_season: str = ""
#     country_of_origin: str = ""


# def missing_fields(pd: ProductData) -> list[str]:
#     """What still has to be collected before matching and costing ("Prompt for missing information")."""
#     missing = []
#     if not pd.pack_type:
#         missing.append("Pack type")
#     if not pd.garments:
#         missing.append("At least one garment")
#     for i, g in enumerate(pd.garments, start=1):
#         label = g.name or f"Garment {i}"
#         need = [("product_category", "product category"), ("fabric_composition", "fabric composition"),
#                 ("fabric_construction", "fabric construction"), ("gsm", "GSM"),
#                 ("fabric_classification", "fabric classification")]
#         if g.fabric_classification == SOLID:
#             need.append(("shade", "shade"))
#         if g.fabric_classification == AOP:
#             need += [("aop_colours", "AOP colours"), ("aop_coverage_pct", "AOP coverage %"),
#                      ("aop_technique", "AOP technique")]
#         if g.fabric_classification in YARN_DYED:
#             need.append(("yarn_colours", "yarn colours"))
#         if "Placement Print" in g.embellishments:
#             need += [("print_technique", "print technique"), ("print_size", "print size"),
#                      ("print_colours", "print colours")]
#         if any(e in g.embellishments for e in EMBROIDERY):
#             need += [("embroidery_type", "embroidery type"), ("embroidery_stitch_count", "stitch count")]
#         missing += [f"{label}: {text}" for key, text in need if getattr(g, key) in ("", None)]
#     return missing


# # Matching criteria per garment, in the order differences are reported.
# GARMENT_CRITERIA = ("product_category", "fabric_construction", "fabric_composition", "gsm", "fabric_classification",
#                     "shade", "embellishments", "neck", "opening")
# GSM_TOLERANCE = 10


# def _same(key: str, a, b) -> bool:
#     if key == "gsm":
#         return a is not None and b is not None and abs(a - b) <= GSM_TOLERANCE
#     if isinstance(a, list):
#         return sorted(a) == sorted(b)
#     return str(a).strip().lower() == str(b).strip().lower()


# def _garment_score(a: Garment, b: Garment) -> tuple[int, int, list[str]]:
#     """Criteria compared (those the new garment has), criteria matched, and the differing ones."""
#     compared = matched = 0
#     differs = []
#     for key in GARMENT_CRITERIA:
#         mine = getattr(a, key)
#         if mine in ("", None, []) and key != "embellishments":
#             continue
#         compared += 1
#         if _same(key, mine, getattr(b, key)):
#             matched += 1
#         else:
#             differs.append(key)
#     return compared, matched, differs


# def similarity(new: ProductData, old: ProductData) -> tuple[float, list[str]]:
#     """Share of matching criteria (0-1) and a readable list of differences.

#     The pack type counts as one criterion; each new garment is paired with the best unused old garment."""
#     compared = matched = 0
#     differences = []
#     if new.pack_type:
#         compared += 1
#         if _same("pack_type", new.pack_type, old.pack_type):
#             matched += 1
#         else:
#             differences.append(f"pack type: {old.pack_type or 'none'}")
#     unused = list(old.garments)
#     for i, g in enumerate(new.garments, start=1):
#         label = g.name or f"Garment {i}"
#         if not unused:
#             c, _, _ = _garment_score(g, Garment())
#             compared += max(c, 1)
#             differences.append(f"{label}: no matching garment")
#             continue
#         best = max(unused, key=lambda o: _garment_score(g, o)[1])
#         unused.remove(best)
#         c, m, differs = _garment_score(g, best)
#         compared += c
#         matched += m
#         differences += [f"{label}: {key.replace('_', ' ')} {getattr(best, key) or 'none'}" for key in differs]
#     if unused:
#         compared += len(unused)
#         differences.append(f"{len(unused)} more garment(s) in the existing pack")
#     return (round(matched / compared, 4) if compared else 0.0), differences

"""Product data read from a tech pack, per First Steps' "Development Tech Pack Analysis Checklist for Costing".

The option lists are the checklist's own (sections A-H). Which fields count as required, and how products
are matched, are first proposals to confirm with First Steps; both live here so they change in one place.
"""
from __future__ import annotations

import re

from pydantic import BaseModel, field_validator

OPTIONS: dict[str, list[str]] = {
    "pack_type": ["Single Garment Pack", "3pk Bodysuit", "2pk Bodysuit", "5pk Sleepsuit", "2-Piece Set", "3-Piece Set",
                  "Gift Set", "Multipack", "Layette Set", "Nightwear Set"],
    "product_category": ["Bodysuit", "Sleepsuit", "Romper", "T-Shirt", "Polo Shirt", "Legging", "Jogger", "Short",
                         "Dress", "Sweatshirt", "Hoodie", "Bib", "Hat", "Mittens", "Other"],
    "fabric_composition": ["100% Cotton", "95% Cotton / 5% Elastane", "CVC", "Others"],
    "fabric_construction": ["Interlock", "Single Jersey", "1x1 Rib", "Fleece", "Others"],
    "fabric_classification": ["Solid Dyed", "AOP (All Over Print)", "Engineered Print", "Yarn Dyed Stripe",
                              "Yarn Dyed Check", "Melange", "Space Dyed", "Printed Rib"],
    "shade": ["White (Bleached)", "RFD (Ready for Dyeing)", "Light Shade", "Medium Shade", "Dark Shade",
              "Extra Dark Shade"],
    "aop_technique": ["Pigment Print", "Reactive Print", "Discharge Print", "Khadi Print", "Blotch Print",
                      "Digital Print"],
    "stripe_repeat": ["Feeder stripes", "Auto stripes"],
    "finishes": ["Silicon Wash", "Bio Wash", "Peach Finish", "Brush Back", "Anti-Pilling Finish",
                 "Antibacterial Finish"],
    "neck": ["Self Fabric Binding", "Rib Neck", "Flat Knit Collar", "Polo Collar"],
    "opening": ["Shoulder Opening", "Front Opening", "Back Opening"],
    "features": ["Pocket", "Kangaroo Pocket", "Hood", "Gusset", "Side Slit", "Cuffs", "Waistband"],
    "embellishments": ["Placement Print", "Embroidery", "Patch", "Badge", "Heat Transfer", "Applique",
                       "Combination Technique"],
    "print_technique": ["Non-PVC Print", "Pigment Print", "Reactive Print", "Discharge Print", "Khadi Print",
                        "Puff Print", "Glitter Print", "Flock Print", "HD Print", "Foil Print"],
    "embroidery_type": ["Normal Stitch Embroidery", "Applique Embroidery", "3D Applique Embroidery",
                        "Boucle Embroidery", "Cornellie Embroidery", "Scallop Embroidery"],
    "trims": ["Ring Snap", "Cap Snap", "Plastic Button", "Zipper", "Waist Elastic", "Buttonhole Elastic", "Bow",
              "Lace", "Badge", "Twill Tape", "Drawcord"],
}

# Fields whose value must be one of the listed choices: they select rates in the masters (process template, shade
# rates), so a value outside the list could not be costed. Every other choice field is "open": the listed values
# are suggestions, and a tech pack's own wording (e.g. "97% BCI Cotton / 3% Elastane", "Seersucker Jersey",
# "Back Neck Tape") is kept as written, because customers' packs use far more variety than any fixed list.
STRICT_FIELDS = ("fabric_classification", "shade", "stripe_repeat")

# What a garment's component lines can be (see Component).
COMPONENT_KINDS = ["Embellishment", "Trim", "Fabric part", "Label", "Packing", "Other"]

SOLID = "Solid Dyed"
AOP = "AOP (All Over Print)"
YARN_DYED = ("Yarn Dyed Stripe", "Yarn Dyed Check")
EMBROIDERY = ("Embroidery", "Applique")


def gsm_text(value) -> str:
    """GSM as the tech pack writes it, tidied: 200 -> "200", "280-300GSM" -> "280-300", "190 gsm" -> "190".
    A range stays a range; anything else unusual is kept as written."""
    if value is None:
        return ""
    if isinstance(value, (int, float)):
        return f"{value:g}"
    text = str(value).strip()
    if m := re.fullmatch(r"(\d+(?:\.\d+)?)\s*(?:-|–|—|to)\s*(\d+(?:\.\d+)?)\s*(?:g/?m2|gsm|gm|g)?\.?", text, re.I):
        return f"{m.group(1)}-{m.group(2)}"
    if m := re.fullmatch(r"(\d+(?:\.\d+)?)\s*(?:g/?m2|gsm|gm|g)?\.?", text, re.I):
        return m.group(1)
    return text


def gsm_range(value: str) -> tuple[float, float] | None:
    """The lowest and highest GSM in a GSM text ("280-300" -> (280, 300), "200" -> (200, 200)), or None."""
    numbers = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", value or "")]
    return (min(numbers), max(numbers)) if numbers else None


class Component(BaseModel):
    """One costed item on a garment that the checklist's tick boxes don't size or count: a badge, buttons, a neck
    tape, an elastic, a label. Kept as the tech pack describes it, e.g. Trim · Buttons · 2 · 15 mm ·
    "4-hole mock wood effect, centre front"."""
    kind: str = ""  # one of COMPONENT_KINDS
    item: str = ""  # e.g. Woven badge, Buttons, Back neck tape
    quantity: str = ""  # per garment, as text ("2", "1 pair", "0.5 m")
    size: str = ""  # e.g. 2.5 x 2.5 cm, 15 mm, 1 cm wide
    specification: str = ""  # material, technique, colour, placement, artwork reference


class CustomField(BaseModel):
    """A detail the user adds to a garment, e.g. "Care label: 3 languages"."""
    name: str = ""
    value: str = ""


class Garment(BaseModel):
    name: str = ""  # the tech pack's own label, e.g. BS1
    product_category: str = ""
    set_name: str = ""  # the set / outfit this garment belongs to in the pack, e.g. "Set 1" (blank when not a set)
    colour: str = ""  # colourway as written, e.g. "Tofu 11-4801 TCX"
    block: str = ""  # block / fit reference as written, e.g. "UH-BOTTOMS-04 OVERSIZED"
    # C. Fabric (main body fabric; every fabric of the garment is in the fabric lines)
    fabric_composition: str = ""
    fabric_construction: str = ""
    gsm: str = ""  # as written: "200", "280-300"
    yarn_count: str = ""
    fabric_classification: str = ""
    shade: str = ""
    # D. Printing: AOP
    aop_colours: int | None = None
    aop_repeat_size: str = ""
    aop_coverage_pct: float | None = None
    aop_ground_colour: str = ""
    aop_technique: str = ""
    # D. Printing: yarn dyed
    yarn_colours: int | None = None
    stripe_width: str = ""
    stripe_repeat: str = ""
    # E. Finish
    finishes: list[str] = []
    # F. Construction
    neck: str = ""
    opening: str = ""
    features: list[str] = []
    # G. Embellishment
    embellishments: list[str] = []
    print_technique: str = ""
    print_size: str = ""  # width x height
    print_colours: int | None = None
    print_position: str = ""
    print_coverage: str = ""
    embroidery_type: str = ""
    embroidery_stitch_count: int | None = None
    embroidery_size: str = ""
    embroidery_colours: int | None = None
    # H. Trims
    trims: list[str] = []
    # Quantities, sizes and specs of badges, buttons, tapes, elastics, labels...
    components: list[Component] = []
    notes: str = ""  # anything else the tech pack says that affects cost
    custom_fields: list[CustomField] = []  # details the user adds that have no field of their own
    # The garment's picture in the tech pack: the AI names the page ("Picture 3") and the area it is drawn in;
    # the server records which uploaded file and page that is, so the picture can be cut out and shown.
    picture: str = ""  # as the AI refers to it, e.g. "Picture 3"
    picture_box: str = ""  # x0,y0,x1,y1 in thousandths of the page, e.g. "60,120,480,610"
    picture_caption: str = ""  # e.g. "Top 1 cream waffle top, front view"
    picture_source: str = ""  # stored file name of the upload, e.g. "6_GULLI GIFT SET.pdf"
    picture_member: str = ""  # path inside that zip, when the page came from a zip
    picture_page: int | None = None  # page or frame, from 0

    @field_validator("gsm", mode="before")
    @classmethod
    def _gsm(cls, v):
        return gsm_text(v)

    @field_validator("fabric_composition")
    @classmethod
    def _composition(cls, v: str) -> str:
        """Several fabrics are kept as "Body: ...; Rib: ..."; drop empty entries left by editing."""
        return "; ".join(part.strip() for part in v.split(";") if part.strip())


class FabricLine(BaseModel):
    """One fabric line of the tech pack, e.g. "BS 1 - Body_RI10451_100% BCI Cotton_1x1 Rib 190 GSM_..."."""
    garment: str = ""  # the garment label it belongs to, e.g. BS1
    part: str = ""  # Body, Binding, ALL, 3D Embroidery Ear...
    fabric_code: str = ""  # e.g. RI10451
    composition: str = ""  # as written, e.g. 100% BCI Cotton
    construction: str = ""  # as written, e.g. 1x1 Rib
    gsm: str = ""  # as written: "190", "280-300"
    colour_code: str = ""  # e.g. WH190750
    colour_name: str = ""  # e.g. Classic Ivory
    print_reference: str = ""  # artwork / print reference, e.g. RBA-26-5904 R
    print_technique: str = ""  # as written, e.g. Pigment 2-way
    line_text: str = ""  # the whole line as printed

    @field_validator("gsm", mode="before")
    @classmethod
    def _gsm(cls, v):
        return gsm_text(v)


class ProductData(BaseModel):
    pack_type: str = ""
    pack_units: str = ""  # sellable units in the pack as written, e.g. "3 sets", "5 pieces"
    garments: list[Garment] = []
    fabric_lines: list[FabricLine] = []
    # As read from the tech pack header.
    style_no: str = ""
    customer_season: str = ""
    country_of_origin: str = ""
    department: str = ""  # e.g. Nightwear, Babywear
    gender_age: str = ""  # e.g. Baby Boys, 0-24M
    size_range: str = ""  # e.g. 0-3M to 18-24M
    notes: str = ""  # pack-level instructions that affect cost


def pack_sets(pd: ProductData) -> list[tuple[str, list[Garment]]]:
    """Garments grouped by set, in order of first appearance; garments with no set stand alone."""
    groups: dict[str, list[Garment]] = {}
    for i, g in enumerate(pd.garments, start=1):
        groups.setdefault(g.set_name.strip() or f"\0{g.name or i}", []).append(g)
    return [("" if key.startswith("\0") else key, garments) for key, garments in groups.items()]


def missing_fields(pd: ProductData) -> list[str]:
    """What still has to be collected before matching and costing ("Prompt for missing information")."""
    missing = []
    if not pd.pack_type:
        missing.append("Pack type")
    if not pd.garments:
        missing.append("At least one garment")
    for i, g in enumerate(pd.garments, start=1):
        label = g.name or f"Garment {i}"
        need = [("product_category", "product category"), ("fabric_composition", "fabric composition"),
                ("fabric_construction", "fabric construction"), ("gsm", "GSM"),
                ("fabric_classification", "fabric classification")]
        if g.fabric_classification == SOLID:
            need.append(("shade", "shade"))
        if g.fabric_classification == AOP:
            need += [("aop_colours", "AOP colours"), ("aop_coverage_pct", "AOP coverage %"),
                     ("aop_technique", "AOP technique")]
        if g.fabric_classification in YARN_DYED:
            need.append(("yarn_colours", "yarn colours"))
        if "Placement Print" in g.embellishments:
            need += [("print_technique", "print technique"), ("print_size", "print size"),
                     ("print_colours", "print colours")]
        if any(e in g.embellishments for e in EMBROIDERY):
            need += [("embroidery_type", "embroidery type"), ("embroidery_stitch_count", "stitch count")]
        missing += [f"{label}: {text}" for key, text in need if getattr(g, key) in ("", None)]
        missing += _component_gaps(g, label)
    return missing


# Ticked items that are costed per piece or by size, and the words that identify their component line.
COUNTED_TRIMS = {"Ring Snap": "snap", "Cap Snap": "snap", "Plastic Button": "button", "Zipper": "zip",
                 "Bow": "bow", "Badge": "badge", "Drawcord": "cord"}
SIZED_EMBELLISHMENTS = {"Badge": "badge", "Patch": "patch", "Heat Transfer": "transfer", "Applique": "appliq"}


def _component_for(g: Garment, word: str) -> Component | None:
    return next((c for c in g.components if word in f"{c.item} {c.specification}".lower()), None)


def _component_gaps(g: Garment, label: str) -> list[str]:
    """Quantities and sizes a costing needs for what is ticked, and items ticked twice."""
    gaps = []
    for trim in g.trims:
        # Listed trims that are counted, and any trim the tech pack names that is not on the list.
        word = COUNTED_TRIMS.get(trim) or (trim.split()[-1].lower().rstrip("s") if trim not in OPTIONS["trims"] else None)
        if not word:
            continue
        component = _component_for(g, word)
        if component is None or not component.quantity:
            gaps.append(f"{label}: quantity of {trim.lower()}")
    for emb in g.embellishments:
        word = SIZED_EMBELLISHMENTS.get(emb)
        if word and not ((c := _component_for(g, word)) and c.size):
            gaps.append(f"{label}: {emb.lower()} size")
    for twice in sorted(set(map(_norm, g.trims)) & set(map(_norm, g.embellishments))):
        gaps.append(f"{label}: '{twice}' is ticked as both embellishment and trim; keep it in one so it is costed once")
    return gaps


# Matching criteria per garment, in the order differences are reported.
GARMENT_CRITERIA = ("product_category", "fabric_construction", "fabric_composition", "gsm", "fabric_classification",
                    "shade", "embellishments", "neck", "opening")
GSM_TOLERANCE = 10


def _norm(value) -> str:
    """Text compared without case, spacing or punctuation differences ("95% Cotton/5% Elastane" = "95% cotton / 5% elastane")."""
    return re.sub(r"[^a-z0-9%]+", " ", str(value).lower()).strip()


def _same(key: str, a, b, gsm_tolerance: float = GSM_TOLERANCE) -> bool:
    if key == "gsm":  # ranges match when they come within the tolerance of each other
        ra, rb = gsm_range(a), gsm_range(b)
        return bool(ra and rb) and ra[0] - gsm_tolerance <= rb[1] and rb[0] - gsm_tolerance <= ra[1]
    if isinstance(a, list):
        return sorted(map(_norm, a)) == sorted(map(_norm, b))
    return _norm(a) == _norm(b)


def _garment_score(a: Garment, b: Garment, criteria=GARMENT_CRITERIA,
                   gsm_tolerance: float = GSM_TOLERANCE) -> tuple[int, int, list[str]]:
    """Criteria compared (those the new garment has), criteria matched, and the differing ones."""
    compared = matched = 0
    differs = []
    for key in criteria:
        mine = getattr(a, key)
        if mine in ("", None, []) and key != "embellishments":
            continue
        compared += 1
        if _same(key, mine, getattr(b, key), gsm_tolerance):
            matched += 1
        else:
            differs.append(key)
    return compared, matched, differs


def similarity(new: ProductData, old: ProductData, criteria=GARMENT_CRITERIA, gsm_tolerance: float = GSM_TOLERANCE,
               pack_type: bool = True) -> tuple[float, list[str]]:
    """Share of matching criteria (0-1) and a readable list of differences.

    The pack type counts as one criterion; each new garment is paired with the best unused old garment."""
    compared = matched = 0
    differences = []
    score = lambda g, o: _garment_score(g, o, criteria, gsm_tolerance)  # noqa: E731
    if pack_type and new.pack_type:
        compared += 1
        if _same("pack_type", new.pack_type, old.pack_type):
            matched += 1
        else:
            differences.append(f"pack type: {old.pack_type or 'none'}")
    unused = list(old.garments)
    for i, g in enumerate(new.garments, start=1):
        label = g.name or f"Garment {i}"
        if not unused:
            c, _, _ = score(g, Garment())
            compared += max(c, 1)
            differences.append(f"{label}: no matching garment")
            continue
        best = max(unused, key=lambda o: score(g, o)[1])
        unused.remove(best)
        c, m, differs = score(g, best)
        compared += c
        matched += m
        differences += [f"{label}: {key.replace('_', ' ')} {getattr(best, key) or 'none'}" for key in differs]
    if unused:
        compared += len(unused)
        differences.append(f"{len(unused)} more garment(s) in the existing pack")
    return (round(matched / compared, 4) if compared else 0.0), differences