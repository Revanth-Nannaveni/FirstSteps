"""Pre-costing calculations.

The rules here were reverse-engineered from the legacy costing system's exports
(H&M, Next, George, Primark, Target, AW-26) and are verified line by line in
tests/test_engine.py. All money is in the base currency (INR) unless a field
name ends in _fc (foreign currency, e.g. USD).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


def gross_up(qty: float, loss_pct: float) -> float:
    """Quantity needed so that `qty` remains after losing `loss_pct` percent.

    Legacy wastage is always divisive (qty / (1 - w)), never multiplicative.
    """
    return qty / (1 - loss_pct / 100)


def material_amount(consumption: float, rate: float, wastage_pct: float = 0) -> float:
    """Cost of a fabric or trim line per garment, including wastage."""
    return gross_up(consumption, wastage_pct) * rate


def cmt_amount(sam: float, cpm: float) -> float:
    """Cut-make-trim cost: standard allowed minutes x factory cost per minute."""
    return sam * cpm


# --- Fabric rate: yarn price + knitting/dyeing/finishing process chain -------

@dataclass(frozen=True)
class ProcessStep:
    code: str
    rate: float  # per kg
    loss_pct: float
    charged_on: str = "input"  # "input" (usual) or "output" kg of the process


@dataclass(frozen=True)
class ProcessCost:
    code: str
    input_qty: float
    amount: float


@dataclass(frozen=True)
class FabricRate:
    yarn_qty: float
    yarn_amount: float
    processes: list[ProcessCost]

    @property
    def process_amount(self) -> float:
        return sum(p.amount for p in self.processes)

    @property
    def rate(self) -> float:
        """Cost of 1 kg of finished fabric."""
        return self.yarn_amount + self.process_amount


def fabric_rate(yarn_price: float, steps: list[ProcessStep]) -> FabricRate:
    """Price 1 kg of finished fabric.

    `steps` are in production order (knitting first). We walk backwards from
    1 kg of finished fabric: each step needs output / (1 - loss) of input and is
    charged on that input (or, for some processes, on its output). Whatever
    enters the first step is yarn. Quantities are rounded to 5 decimals at each
    step, as in the legacy system, so rates reconcile to the paisa.
    """
    qty = 1.0
    costs: list[ProcessCost] = []
    for step in reversed(steps):
        output_qty, qty = qty, round(gross_up(qty, step.loss_pct), 5)
        charged_qty = output_qty if step.charged_on == "output" else qty
        costs.append(ProcessCost(step.code, qty, charged_qty * step.rate))
    costs.reverse()
    return FabricRate(yarn_qty=qty, yarn_amount=qty * yarn_price, processes=costs)


# --- Garment cost sheet ------------------------------------------------------

class PriceBasis(str, Enum):
    # Overhead/profit/freight/discount % are added on top of cost (H&M, Next, George).
    MARKUP = "markup"
    # The same % are a share of the selling price: FOB = cost / (1 - sum%) (Primark, Target).
    MARGIN = "margin"


@dataclass
class CommercialTerms:
    basis: PriceBasis = PriceBasis.MARKUP
    overhead_pct: float = 0
    profit_pct: float = 0
    freight_pct: float = 0
    commission_pct: float = 0
    trade_discount_pct: float = 0
    retro_discount_pct: float = 0
    admin_pct: float = 0
    handling_india_pct: float = 0
    overseas_handling_pct: float = 0


@dataclass
class CostComponents:
    """Per-garment (or per-pack) cost components, base currency."""
    fabric: float = 0  # before fabric wastage
    fabric_wastage_pct: float = 0
    applique_emb: float = 0
    trims: float = 0
    packing: float = 0
    cmt: float = 0
    print: float = 0
    testing: float = 0
    cmt_special: float = 0
    misc: float = 0


@dataclass(frozen=True)
class CostLine:
    key: str
    label: str
    amount: float
    amount_fc: float
    pct: float | None = None
    is_total: bool = False


@dataclass
class CostSheet:
    fx_rate: float
    lines: list[CostLine] = field(default_factory=list)

    def __getitem__(self, key: str) -> CostLine:
        return next(line for line in self.lines if line.key == key)

    @property
    def fob(self) -> float:
        return self["fob"].amount

    @property
    def landed_fc(self) -> float:
        return self["landed"].amount_fc


# Display order and labels follow the legacy cost sheet.
_MATERIAL_LINES = [
    ("fabric", "Fabric"),
    ("applique_emb", "Applique / embroidery"),
    ("trims", "Trims & accessories"),
    ("packing", "Packing"),
    ("cmt", "CMT"),
    ("print", "Print"),
    ("testing", "Testing"),
    ("cmt_special", "CMT (special)"),
    ("misc", "Misc"),
]


def build_cost_sheet(
    c: CostComponents,
    terms: CommercialTerms,
    fx_rate: float,
    quoted_price_fc: float | None = None,
) -> CostSheet:
    """Run the costing waterfall from components to landed price.

    If `quoted_price_fc` is given, a round-off line absorbs the gap between the
    calculated price and the quoted one, as the legacy sheet does.
    """
    t = terms
    material = {key: getattr(c, key) for key, _ in _MATERIAL_LINES}
    material["fabric"] = gross_up(c.fabric, c.fabric_wastage_pct)
    production = sum(material.values())

    if t.basis is PriceBasis.MARKUP:
        overhead = production * t.overhead_pct / 100
        profit = production * t.profit_pct / 100
        with_profit = production + overhead + profit
        freight = with_profit * t.freight_pct / 100
        with_freight = with_profit + freight
        commission = with_freight * t.commission_pct / 100
        with_commission = with_freight + commission
        trade = with_commission * t.trade_discount_pct / 100
        after_discount = with_commission + trade
        retro = after_discount * t.retro_discount_pct / 100
        fob = after_discount + retro
    else:
        share = (t.overhead_pct + t.profit_pct + t.freight_pct + t.commission_pct
                 + t.trade_discount_pct + t.retro_discount_pct) / 100
        fob = production / (1 - share)

    admin = fob * t.admin_pct / 100
    handling_india = fob * t.handling_india_pct / 100
    overseas_handling = fob * t.overseas_handling_pct / 100
    before_round = fob + admin + handling_india + overseas_handling
    round_off = quoted_price_fc * fx_rate - before_round if quoted_price_fc is not None else 0.0
    landed = before_round + round_off

    if t.basis is PriceBasis.MARGIN:
        # The legacy sheet shows each % line against the final (landed) price,
        # so these lines do not sum exactly to FOB.
        overhead, profit, freight, commission, trade, retro = (
            landed * p / 100 for p in (t.overhead_pct, t.profit_pct, t.freight_pct,
                                       t.commission_pct, t.trade_discount_pct, t.retro_discount_pct))
        with_profit = production + overhead + profit
        with_freight = with_profit + freight
        with_commission = with_freight + commission
        after_discount = with_commission + trade

    sheet = CostSheet(fx_rate=fx_rate)

    def add(key: str, label: str, amount: float, pct: float | None = None, is_total: bool = False):
        sheet.lines.append(CostLine(key, label, amount, amount / fx_rate, pct, is_total))

    for key, label in _MATERIAL_LINES:
        add(key, label, material[key], c.fabric_wastage_pct if key == "fabric" else None)
    add("production_cost", "Total production cost", production, is_total=True)
    add("overhead", "Overheads", overhead, t.overhead_pct)
    add("profit", "Profit", profit, t.profit_pct)
    add("total_with_profit", "Total cost with profit", with_profit, is_total=True)
    add("freight", "India freight", freight, t.freight_pct)
    add("total_with_freight", "Total cost with freight", with_freight, is_total=True)
    add("commission", "Commission", commission, t.commission_pct)
    add("total_with_commission", "Total with commission", with_commission, is_total=True)
    add("trade_discount", "Trade discount / rebate", trade, t.trade_discount_pct)
    add("total_after_discount", "Total after discount / rebate", after_discount, is_total=True)
    add("retro_discount", "Retro discount", retro, t.retro_discount_pct)
    add("fob", "FOB", fob, is_total=True)
    add("admin", "Admin charges", admin, t.admin_pct)
    add("handling_india", "Handling (India)", handling_india, t.handling_india_pct)
    add("overseas_handling", "Overseas handling & duty", overseas_handling, t.overseas_handling_pct)
    add("round_off", "Round off", round_off)
    add("landed", "Landed", landed, is_total=True)
    return sheet
