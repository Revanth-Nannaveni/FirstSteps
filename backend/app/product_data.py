"""Product data read from a tech pack, per First Steps' "Development Tech Pack Analysis Checklist for Costing".

The option lists are the checklist's own (sections A-H). Which fields count as required, and how products
are matched, are first proposals to confirm with First Steps; both live here so they change in one place.
"""
from __future__ import annotations

from pydantic import BaseModel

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

SOLID = "Solid Dyed"
AOP = "AOP (All Over Print)"
YARN_DYED = ("Yarn Dyed Stripe", "Yarn Dyed Check")
EMBROIDERY = ("Embroidery", "Applique")


class Garment(BaseModel):
    name: str = ""  # the tech pack's own label, e.g. BS1
    product_category: str = ""
    # C. Fabric
    fabric_composition: str = ""
    fabric_construction: str = ""
    gsm: float | None = None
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


class FabricLine(BaseModel):
    """One fabric line of the tech pack, e.g. "BS 1 - Body_RI10451_100% BCI Cotton_1x1 Rib 190 GSM_..."."""
    garment: str = ""  # the garment label it belongs to, e.g. BS1
    part: str = ""  # Body, Binding, ALL, 3D Embroidery Ear...
    fabric_code: str = ""  # e.g. RI10451
    composition: str = ""  # as written, e.g. 100% BCI Cotton
    construction: str = ""  # as written, e.g. 1x1 Rib
    gsm: float | None = None
    colour_code: str = ""  # e.g. WH190750
    colour_name: str = ""  # e.g. Classic Ivory
    print_reference: str = ""  # artwork / print reference, e.g. RBA-26-5904 R
    print_technique: str = ""  # as written, e.g. Pigment 2-way
    line_text: str = ""  # the whole line as printed


class ProductData(BaseModel):
    pack_type: str = ""
    garments: list[Garment] = []
    fabric_lines: list[FabricLine] = []
    # As read from the tech pack header.
    style_no: str = ""
    customer_season: str = ""
    country_of_origin: str = ""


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
    return missing


# Matching criteria per garment, in the order differences are reported.
GARMENT_CRITERIA = ("product_category", "fabric_construction", "fabric_composition", "gsm", "fabric_classification",
                    "shade", "embellishments", "neck", "opening")
GSM_TOLERANCE = 10


def _same(key: str, a, b) -> bool:
    if key == "gsm":
        return a is not None and b is not None and abs(a - b) <= GSM_TOLERANCE
    if isinstance(a, list):
        return sorted(a) == sorted(b)
    return str(a).strip().lower() == str(b).strip().lower()


def _garment_score(a: Garment, b: Garment) -> tuple[int, int, list[str]]:
    """Criteria compared (those the new garment has), criteria matched, and the differing ones."""
    compared = matched = 0
    differs = []
    for key in GARMENT_CRITERIA:
        mine = getattr(a, key)
        if mine in ("", None, []) and key != "embellishments":
            continue
        compared += 1
        if _same(key, mine, getattr(b, key)):
            matched += 1
        else:
            differs.append(key)
    return compared, matched, differs


def similarity(new: ProductData, old: ProductData) -> tuple[float, list[str]]:
    """Share of matching criteria (0-1) and a readable list of differences.

    The pack type counts as one criterion; each new garment is paired with the best unused old garment."""
    compared = matched = 0
    differences = []
    if new.pack_type:
        compared += 1
        if _same("pack_type", new.pack_type, old.pack_type):
            matched += 1
        else:
            differences.append(f"pack type: {old.pack_type or 'none'}")
    unused = list(old.garments)
    for i, g in enumerate(new.garments, start=1):
        label = g.name or f"Garment {i}"
        if not unused:
            c, _, _ = _garment_score(g, Garment())
            compared += max(c, 1)
            differences.append(f"{label}: no matching garment")
            continue
        best = max(unused, key=lambda o: _garment_score(g, o)[1])
        unused.remove(best)
        c, m, differs = _garment_score(g, best)
        compared += c
        matched += m
        differences += [f"{label}: {key.replace('_', ' ')} {getattr(best, key) or 'none'}" for key in differs]
    if unused:
        compared += len(unused)
        differences.append(f"{len(unused)} more garment(s) in the existing pack")
    return (round(matched / compared, 4) if compared else 0.0), differences
