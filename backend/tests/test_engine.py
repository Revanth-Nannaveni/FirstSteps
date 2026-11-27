"""Engine checks against real costings exported from the legacy system."""
import json
from pathlib import Path

import pytest

from app.engine.costing import (
    CommercialTerms,
    CostComponents,
    PriceBasis,
    ProcessStep,
    build_cost_sheet,
    fabric_rate,
    material_amount,
)

SAMPLES = json.loads((Path(__file__).parent / "fixtures" / "legacy_samples.json").read_text())

# Not stored in the export; it is a per-customer commercial term.
BASIS = {
    "Costing Structure H&M.xlsx": PriceBasis.MARKUP,
    "Costing Structure Next.xlsx": PriceBasis.MARKUP,
    "Costing Structure George (1).xlsx": PriceBasis.MARKUP,
    "Costing Structure Primark.xlsx": PriceBasis.MARGIN,
    "Costing Structure Target.xlsx": PriceBasis.MARGIN,
}


@pytest.mark.parametrize("sample", SAMPLES, ids=[s["source"] for s in SAMPLES])
def test_cost_sheet_matches_legacy(sample):
    sheet = build_cost_sheet(
        CostComponents(**sample["components"]),
        CommercialTerms(basis=BASIS[sample["source"]], **sample["terms"]),
        fx_rate=sample["fx_rate"],
        quoted_price_fc=sample["quoted_price_fc"],
    )
    for key, expected in sample["expected"].items():
        assert sheet[key].amount == pytest.approx(expected, abs=0.01), key
    assert sheet.landed_fc == pytest.approx(sample["quoted_price_fc"])


@pytest.mark.parametrize("sample", SAMPLES, ids=[s["source"] for s in SAMPLES])
def test_fabric_process_chain_matches_legacy(sample):
    for fabric in sample["fabrics"]:
        legacy = fabric["processes"]
        if not legacy:
            continue
        steps = [ProcessStep(p["process_id"], p["rate"], p["loss_pct"], p["charged_on"]) for p in legacy]
        result = fabric_rate(yarn_price=0, steps=steps)
        for got, want in zip(result.processes, legacy, strict=True):
            assert got.input_qty == pytest.approx(want["input_qty"], abs=1e-4)
            assert got.amount == pytest.approx(want["amount"], abs=1e-3)


def test_fabric_rate_adds_yarn_on_gross_input():
    # H&M GF-25-99 solid: knit 0.7%, heat-set 3%, dye 8%, compact 0.5% loss.
    steps = [ProcessStep("KT", 28, 0.7), ProcessStep("HS", 16, 3), ProcessStep("DY", 90, 8), ProcessStep("PS", 8, 0.5)]
    result = fabric_rate(yarn_price=300, steps=steps)
    assert result.yarn_qty == pytest.approx(1.13415, abs=1e-5)
    assert result.rate == pytest.approx(result.process_amount + 1.13415 * 300)


def test_trim_line_uses_divisive_wastage():
    # H&M trims row: 4 pcs at 0.48 with 7% wastage.
    assert material_amount(4, 0.48, 7) == pytest.approx(2.0645, abs=1e-4)
