from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .product_data import ProductData


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class VersionOut(ORM):
    id: int
    version: int
    effective_from: date
    note: str
    created_at: datetime | None = None


# --- Customers and terms ----------------------------------------------------

class CustomerIn(BaseModel):
    code: str
    name: str
    currency: str = "USD"


class CustomerOut(ORM, CustomerIn):
    id: int


class TermsIn(BaseModel):
    basis: Literal["markup", "margin"] = "markup"
    fx_rate: float = Field(gt=0)
    overhead_pct: float = 0
    profit_pct: float = 0
    freight_pct: float = 0
    commission_pct: float = 0
    trade_discount_pct: float = 0
    retro_discount_pct: float = 0
    admin_pct: float = 0
    handling_india_pct: float = 0
    overseas_handling_pct: float = 0
    effective_from: date | None = None
    note: str = ""


class TermsOut(VersionOut, TermsIn):
    customer_id: int


# --- Users ------------------------------------------------------------------

class UserIn(BaseModel):
    username: str = Field(min_length=2, max_length=40, pattern=r"^[a-z0-9._-]+$")
    name: str
    role: Literal["maker", "checker", "admin"] = "maker"
    active: bool = True
    customer_ids: list[int] = []
    email: str | None = Field(None, max_length=120, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str | None = Field(None, min_length=8, max_length=200)  # sets a new one; None keeps the current


class LoginIn(BaseModel):
    email: str = Field(max_length=120)  # the username works too
    password: str = Field(max_length=200)


class UserOut(ORM):
    id: int
    username: str
    email: str | None
    has_password: bool
    name: str
    role: str
    active: bool
    customer_ids: list[int]


class UserRef(ORM):
    id: int
    username: str
    name: str


# --- Price masters ----------------------------------------------------------

class YarnPriceIn(BaseModel):
    code: str
    description: str
    season: str
    price_per_kg: float = Field(gt=0)
    effective_from: date | None = None
    note: str = ""


class YarnPriceOut(VersionOut, YarnPriceIn):
    pass


class FabricProcessIn(BaseModel):
    code: str
    short_code: str
    name: str
    rate_per_kg: float = Field(ge=0)
    effective_from: date | None = None
    note: str = ""


class FabricProcessOut(VersionOut, FabricProcessIn):
    pass


class TrimIn(BaseModel):
    code: str
    category: Literal["sewing", "packing"] = "sewing"
    group: str
    description: str
    uom: str = "Pcs"
    rate: float = Field(ge=0)
    wastage_pct: float = 0
    effective_from: date | None = None
    note: str = ""


class TrimOut(VersionOut, TrimIn):
    pass


class CpmRateIn(BaseModel):
    product_category: str
    efficiency_pct: float
    cpm: float = Field(gt=0)
    effective_from: date | None = None
    note: str = ""


class CpmRateOut(VersionOut, CpmRateIn):
    pass


class ShadeRateIn(BaseModel):
    code: str
    treatment: Literal["bleaching", "dyeing"]
    shade: str
    rate_per_kg: float = Field(ge=0)
    effective_from: date | None = None
    note: str = ""


class ShadeRateOut(VersionOut, ShadeRateIn):
    pass


class CurrencyRateIn(BaseModel):
    code: str = Field(min_length=3, max_length=3)
    season: str
    inr_per_unit: float = Field(gt=0)
    effective_from: date | None = None
    note: str = ""


class CurrencyRateOut(VersionOut, CurrencyRateIn):
    pass


# --- Block master -----------------------------------------------------------

BLOCK_ATTRIBUTES = ("product_category", "collar", "sleeve", "placket", "construction", "embellishment")


class BlockComponentIO(ORM):
    sequence: int
    component: str
    fabric: str = ""
    consumption_g: float = Field(ge=0)


class BlockOperationIO(ORM):
    sequence: int
    operation: str
    standard_minutes: float = Field(ge=0)
    cost: float | None = None


class BlockIn(BaseModel):
    block_no: str
    description: str
    product_category: str = ""
    collar: str = ""
    sleeve: str = ""
    placket: str = ""
    construction: str = ""
    embellishment: str = ""
    note: str = ""
    components: list[BlockComponentIO] = []
    operations: list[BlockOperationIO] = []


class BlockImageOut(ORM):
    id: int
    filename: str


class BlockOut(ORM, BlockIn):
    id: int
    images: list[BlockImageOut] = []


class BlockSuggestRequest(BaseModel):
    """Garment attributes read from a design. Blank attributes are ignored."""
    product_category: str = ""
    collar: str = ""
    sleeve: str = ""
    placket: str = ""
    construction: str = ""
    embellishment: str = ""


class BlockMatch(BaseModel):
    block: BlockOut
    confidence: float  # 0-1: weighted share of the given attributes that match
    matched: list[str]
    mismatched: list[str]


class TemplateStep(ORM):
    sequence: int
    process_code: str
    loss_pct: float
    charged_on: Literal["input", "output"] = "input"


class ProcessTemplateIn(BaseModel):
    name: str
    color_type: str
    base_type: str
    steps: list[TemplateStep]


class ProcessTemplateOut(ORM, ProcessTemplateIn):
    id: int


class FabricRateRequest(BaseModel):
    yarn_price: float = Field(ge=0)
    template_id: int
    # Optional per-fabric rate overrides keyed by process code.
    rate_overrides: dict[str, float] = {}


class FabricRateStep(BaseModel):
    process_code: str
    name: str
    loss_pct: float
    rate: float
    input_qty: float
    amount: float


class FabricRateOut(BaseModel):
    yarn_qty: float
    yarn_amount: float
    process_amount: float
    rate: float
    steps: list[FabricRateStep]


# --- Styles -----------------------------------------------------------------

class StyleIn(BaseModel):
    customer_id: int
    department: str = ""
    line: str = ""
    season: str
    phase: str = ""
    pack_description: str
    costing_enquiry: bool = True
    submission_3d: bool = False
    sample_development: bool = False
    inquiry_date: date | None = None
    reference_no: str = ""
    inquiry_status: Literal["draft", "sent", "confirmed", "lost"] = "draft"
    block_id: int | None = None


class StyleUpdate(BaseModel):
    """Fields that can change after the style is created; omitted fields stay as they are."""
    costing_enquiry: bool | None = None
    submission_3d: bool | None = None
    sample_development: bool | None = None
    inquiry_date: date | None = None
    reference_no: str | None = None
    inquiry_status: Literal["draft", "sent", "confirmed", "lost"] | None = None
    block_id: int | None = None
    pack_description: str | None = None
    product_data: ProductData | None = None  # saving the product data also clears the draft
    product_draft: dict | None = None  # unsaved analysis; send null to discard it


class StyleClone(BaseModel):
    pack_description: str | None = None
    reference_no: str | None = None


class BlockRef(ORM):
    id: int
    block_no: str
    description: str


class StyleOut(ORM, StyleIn):
    id: int
    fsb_ref: str
    created_at: datetime | None = None
    customer: CustomerOut
    block: BlockRef | None = None
    cloned_from_id: int | None = None
    product_data: ProductData | None = None
    product_draft: dict | None = None  # the latest reading and unsaved edits (see models.Style)
    missing: list[str] = []  # product data still to collect


class DocumentOut(ORM):
    id: int
    kind: str
    filename: str
    uploaded_at: datetime | None = None


# --- Costing ----------------------------------------------------------------

class FabricLine(BaseModel):
    description: str
    consumption_kg: float = Field(ge=0)
    rate_per_kg: float = Field(ge=0)
    yarn_price_id: int | None = None
    process_template_id: int | None = None
    # Colour/shade costing: with a shade code, the rate is base rate + that shade's treatment rate.
    component: str = ""
    base_rate_per_kg: float | None = None
    shade_code: str | None = None


class MaterialLine(BaseModel):
    description: str
    consumption: float = Field(ge=0)
    rate: float = Field(ge=0)
    wastage_pct: float = 0
    trim_id: int | None = None


class SamLine(BaseModel):
    article: str
    sam: float = Field(ge=0)


class OperationLine(BaseModel):
    operation: str
    standard_minutes: float = Field(ge=0)
    # Fixed cost for the operation; None = standard minutes x CPM.
    cost: float | None = None


class CostingInput(BaseModel):
    fabrics: list[FabricLine] = []
    fabric_wastage_pct: float = 0
    trims: list[MaterialLine] = []
    packing: list[MaterialLine] = []
    sam: list[SamLine] = []
    # Operations template (SOW use case 4). When given, CMT is the sum of operation costs.
    operations: list[OperationLine] = []
    cpm: float = 0
    cpm_rate_id: int | None = None
    applique_emb: float = 0
    print: float = 0
    testing: float = 0
    cmt_special: float = 0
    misc: float = 0
    # None = use the customer's latest commercial terms.
    terms: TermsIn | None = None
    terms_id: int | None = None
    quoted_price_fc: float | None = None
    # The existing product this costing started from, for old vs new cost.
    base_style_id: int | None = None
    base_revision: int | None = None


class CostLineOut(BaseModel):
    key: str
    label: str
    amount: float
    amount_fc: float
    pct: float | None
    is_total: bool


class FabricRateUsed(BaseModel):
    description: str
    rate_per_kg: float
    shade_rate: float = 0


class CostingResult(BaseModel):
    lines: list[CostLineOut]
    fabric_rates: list[FabricRateUsed] = []
    fx_rate: float
    terms_id: int | None
    basis: str
    total_sam: float
    fob: float
    fob_fc: float
    landed: float
    landed_fc: float


class CostingSave(BaseModel):
    inputs: CostingInput
    note: str = ""
    change_reason: str = ""  # required when the proposed cost is overridden with a quoted price


class CostingOut(ORM):
    id: int
    style_id: int
    revision: int
    status: str
    note: str
    inputs: dict
    result: dict
    fob: float
    landed_fc: float
    created_at: datetime | None = None
    created_by: UserRef | None = None
    reviewed_by: UserRef | None = None
    reviewed_at: datetime | None = None
    review_note: str = ""
    change_reason: str = ""


class StatusUpdate(BaseModel):
    status: Literal["submitted", "approved", "rejected", "released"]
    note: str = ""


# --- Comparison -------------------------------------------------------------

class CompareColumn(BaseModel):
    style: StyleOut
    revision: int | None
    status: str | None
    currency: str
    total_sam: float
    fabric_kg: float
    amounts: dict[str, float]  # cost line key -> INR amount
    landed_fc: float | None


class CompareOut(BaseModel):
    lines: list[tuple[str, str, bool]]  # key, label, is_total, in cost sheet order
    columns: list[CompareColumn]


class SimilarProduct(BaseModel):
    style: StyleOut
    score: float  # share of matching criteria, 0-1
    differences: list[str]
    revision: int | None
    landed_fc: float | None
    production_cost: float | None
    similar: bool = True  # the match reaches the minimum score in the matching settings


class MatchingSettings(BaseModel):
    """How existing products are matched ("Look for similar product, matching criteria to set")."""
    criteria: list[str] = ["product_category", "fabric_construction", "fabric_composition", "gsm",
                           "fabric_classification", "shade", "embellishments", "neck", "opening"]
    pack_type: bool = True  # the pack type counts as a criterion too
    gsm_tolerance: float = Field(10, ge=0)  # GSM within this many grams counts as the same
    min_score: float = Field(0.7, ge=0, le=1)  # the share of criteria that must match to count as similar
    limit: int = Field(5, ge=1, le=20)  # how many of the closest products to show


class ExtractRequest(BaseModel):
    document_ids: list[int] = []  # the style's uploaded files to read; none = every tech pack, design and artwork file


class ReadingOut(BaseModel):
    """How the latest AI reading of a style's tech pack is going; its result is the style's product_draft."""
    status: str = "none"  # none | running | done | failed
    seconds: int = 0  # how long it has run, or took
    percent: int | None = None  # about how far a running one is
    finished_at: str | None = None
    error: str = ""


class RepriceOut(BaseModel):
    inputs: CostingInput
    changes: list[str]
