"""Extract costings from legacy "Costing Structure" Excel exports into JSON.

Usage: python -I tools/import_legacy.py OUT.json "Costing Structure H&M.xlsx" ...

Each export holds one costing as dumps of the legacy tables. We keep the
cost-sheet inputs (components, %s, FX, quoted price), the expected cost lines,
and the fabric process breakdowns, which is enough to verify the engine and,
later, to seed history for consumption/SAM prediction.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl

LINE_KEYS = {
    "Fabric": "fabric",
    "Applique emb": "applique_emb",
    "Trims & Acc": "trims",
    "Packa Cost": "packing",
    "CMT": "cmt",
    "Print": "print",
    "Testing": "testing",
    "CMT(Spl)": "cmt_special",
    "Round Off": "round_off",
    "Misc": "misc",
    "Total Production Cost": "production_cost",
    "OverHead Charges": "overhead",
    "Profit %": "profit",
    "Total Cost with Profit": "total_with_profit",
    "India Freight %": "freight",
    "Total Cost with Frieght": "total_with_freight",
    "UK commission %": "commission",
    "Total with UK Commission": "total_with_commission",
    "Trading Discount / Rebate %": "trade_discount",
    "Total after discount/rebate": "total_after_discount",
    "Retro Discount %": "retro_discount",
    "FOB": "fob",
    "AdminCharges": "admin",
    "Handling (India) %": "handling_india",
    "Overseas Handling & Duty %": "overseas_handling",
    "Landed": "landed",
}
PCT_TERMS = {
    "overhead": "overhead_pct",
    "profit": "profit_pct",
    "freight": "freight_pct",
    "commission": "commission_pct",
    "trade_discount": "trade_discount_pct",
    "retro_discount": "retro_discount_pct",
    "admin": "admin_pct",
    "handling_india": "handling_india_pct",
    "overseas_handling": "overseas_handling_pct",
}
COMPONENTS = ["applique_emb", "trims", "packing", "cmt", "print", "testing", "cmt_special", "misc"]


def _num(v) -> float:
    return float(v) if isinstance(v, (int, float)) else 0.0


def _table(wb, name: str) -> list[dict]:
    rows = list(wb[name].iter_rows(values_only=True))
    header = rows[0]
    return [{k: (None if v == "NULL" else v) for k, v in zip(header, r)} for r in rows[1:]]


def extract(path: Path) -> dict:
    wb = openpyxl.load_workbook(path, data_only=True)
    master = _table(wb, "Costing Master")[0]
    lines = {}
    for row in _table(wb, "CostingChildItemDetails"):
        key = LINE_KEYS[" ".join(row["CostItemDescription"].split())]
        lines[key] = row

    components = {k: _num(lines[k]["ActualAmount"]) for k in COMPONENTS}
    components["fabric"] = _num(lines["fabric"]["Amount"])
    components["fabric_wastage_pct"] = _num(lines["fabric"]["WastagePer"])
    terms = {term: _num(lines[k]["WastagePer"]) for k, term in PCT_TERMS.items()}

    breakdown: dict[str, list] = {}
    for row in _table(wb, "CostingChildFabricItemDetailsBr"):
        breakdown.setdefault(row["CostingChildFabricItemID"], []).append(row)
    fabrics = []
    for row in _table(wb, "CostingChildFabricItemDetails"):
        steps = sorted(breakdown.get(row["CostingChildFabricItemID"], []), key=lambda r: _num(r["RowID"]))
        fabrics.append({
            "item": row["CostItemDescription"],
            "consumption": _num(row["ConsumptionQty"]),
            "unit": row["ConsumpUnitCode"],
            "rate": _num(row["Rate"]),
            "amount": _num(row["Amount"]),
            "color_type": row["ColorType"],
            # Production order (knitting first).
            "processes": [
                {"process_id": s["FabricCostID"], "rate": _num(s["Rate"]), "loss_pct": _num(s["WastagePer"]),
                 "charged_on": s["Applied"].lower(), "input_qty": _num(s["InputQty"]), "amount": _num(s["Amount"])}
                for s in steps
            ],
        })

    sam = [{k: _num(r[k]) for k in ("SAM", "SewingSAM", "FinishingSAM", "PackingSAM", "CuttingSAM")}
           for r in _table(wb, "CostingChildArticleSAMDetails")]

    return {
        "source": path.name,
        "cost_id": master["SystemCostID"],
        "description": master["CostDescription"],
        "season": master["Season"],
        "sizes": master["SizeName"],
        "fx_rate": _num(master["RelativeFactor"]),
        "quoted_price_fc": _num(lines["landed"]["FCAmount"]),
        "components": components,
        "terms": terms,
        "expected": {k: _num(r["ActualAmount"]) for k, r in lines.items()},
        "fabrics": fabrics,
        "sam": sam,
    }


def main(out: str, *paths: str) -> None:
    data = [extract(Path(p)) for p in paths]
    Path(out).write_text(json.dumps(data, indent=2, default=str))
    print(f"wrote {len(data)} costings to {out}")


if __name__ == "__main__":
    main(*sys.argv[1:])
