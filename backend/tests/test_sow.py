"""Signed SOW (Nov 2026): block master, shade and operations costing, inquiries, clones, comparison, export."""
from io import BytesIO

import pytest
from openpyxl import load_workbook

from .test_api import _hm_inputs, _hm_style, as_user, client  # noqa: F401  (client is a fixture)


def _block(client, block_no="SMP-SS-001") -> dict:
    return next(b for b in client.get("/api/blocks").json() if b["block_no"] == block_no)


def test_block_master_lists_bom_and_operations(client):
    block = _block(client)
    assert [c["component"] for c in block["components"]][:3] == ["Body", "Sleeve", "Neck wrap"]
    assert len(block["operations"]) == 12
    assert [b["block_no"] for b in client.get("/api/blocks", params={"q": "bodysuit"}).json()] == ["SMP-BS-002"]


def test_only_admin_changes_blocks(client):
    body = {"block_no": "NEW-1", "description": "New block", "components": [], "operations": []}
    assert client.post("/api/blocks", json=body).status_code == 403
    assert client.post("/api/blocks", json=body, headers=as_user("admin")).status_code == 201


def test_block_suggestion_ranks_by_matching_attributes(client):
    matches = client.post("/api/blocks/suggest", json={"collar": "Envelope", "sleeve": "long", "placket": "front snap"}).json()
    assert matches[0]["block"]["block_no"] == "SMP-SS-001"
    assert matches[0]["confidence"] == 1
    bodysuit = next(m for m in matches if m["block"]["block_no"] == "SMP-BS-002")
    assert bodysuit["confidence"] == pytest.approx(1 / 3, abs=1e-4)
    assert bodysuit["mismatched"] == ["sleeve", "placket"]
    assert client.post("/api/blocks/suggest", json={}).json() == []


def test_shade_rate_is_added_to_the_base_fabric_rate(client):
    style = _hm_style(client)
    url = f"/api/styles/{style['id']}/costings/preview"
    fabric = {"description": "Body", "consumption_kg": 0.1, "rate_per_kg": 0, "base_rate_per_kg": 400}
    light = client.post(url, json=_hm_inputs(fabrics=[fabric | {"shade_code": "LIGHT"}])).json()
    dark = client.post(url, json=_hm_inputs(fabrics=[fabric | {"shade_code": "DARK"}])).json()
    assert light["fabric_rates"][0]["rate_per_kg"] == 490  # 400 + 90
    assert dark["fabric_rates"][0]["rate_per_kg"] == 560  # 400 + 160
    fabric_line = lambda r: next(line["amount"] for line in r["lines"] if line["key"] == "fabric")  # noqa: E731
    assert fabric_line(dark) - fabric_line(light) == pytest.approx(0.1 * 70 / (1 - 0.055), abs=0.01)
    bad = client.post(url, json=_hm_inputs(fabrics=[fabric | {"shade_code": "NEON"}]))
    assert bad.status_code == 422


def test_cmt_from_operations(client):
    style = _hm_style(client)
    ops = [{"operation": "Cut", "standard_minutes": 2}, {"operation": "Snaps", "standard_minutes": 3, "cost": 20}]
    r = client.post(f"/api/styles/{style['id']}/costings/preview", json=_hm_inputs(operations=ops, cpm=5)).json()
    cmt = next(line["amount"] for line in r["lines"] if line["key"] == "cmt")
    assert cmt == pytest.approx(2 * 5 + 20)
    assert r["total_sam"] == 5


def test_inquiry_fields_and_status_filter(client):
    style = _hm_style(client)
    block = _block(client)
    r = client.patch(f"/api/styles/{style['id']}", json={"inquiry_status": "sent", "reference_no": "HM-ENQ-77",
                                                        "block_id": block["id"]}).json()
    assert (r["inquiry_status"], r["reference_no"], r["block"]["block_no"]) == ("sent", "HM-ENQ-77", "SMP-SS-001")
    assert r["inquiry_date"] is not None
    _hm_style(client)
    assert [s["id"] for s in client.get("/api/styles", params={"status": "sent"}).json()] == [style["id"]]
    assert client.patch(f"/api/styles/{style['id']}", json={"inquiry_status": "won"}).status_code == 422


def test_clone_copies_latest_costing_as_draft(client):
    style = _hm_style(client)
    client.post(f"/api/styles/{style['id']}/costings", json={"change_reason": "legacy quote", "inputs": _hm_inputs(), "note": "first"})
    clone = client.post(f"/api/styles/{style['id']}/clone", json={"pack_description": "Red variant"}).json()
    assert clone["fsb_ref"] == "FSB-AW26-0002"
    assert (clone["cloned_from_id"], clone["pack_description"]) == (style["id"], "Red variant")
    log = client.get(f"/api/styles/{clone['id']}/costings").json()
    assert (log[0]["revision"], log[0]["status"], log[0]["landed_fc"]) == (1, "draft", pytest.approx(5.85))


def test_compare_styles_across_customers(client):
    hm = _hm_style(client)
    client.post(f"/api/styles/{hm['id']}/costings", json={"change_reason": "legacy quote", "inputs": _hm_inputs()})
    nxt = next(c for c in client.get("/api/customers").json() if c["code"] == "NXT")
    other = client.post("/api/styles", json={"customer_id": nxt["id"], "season": "AW-26", "pack_description": "Next pack"}).json()
    client.post(f"/api/styles/{other['id']}/costings", json={"change_reason": "legacy quote", "inputs": _hm_inputs(testing=0)})
    r = client.get("/api/compare", params={"ids": [hm["id"], other["id"]]}).json()
    assert [c["style"]["customer"]["code"] for c in r["columns"]] == ["HM", "NXT"]
    assert r["columns"][0]["amounts"]["testing"] == pytest.approx(8.71)
    assert r["columns"][1]["amounts"]["testing"] == 0
    assert ("production_cost", "Total production cost", True) in [tuple(x) for x in r["lines"]]
    assert client.get("/api/compare", params={"ids": [hm["id"]]}).status_code == 422
    assert client.get("/api/compare", params={"ids": [hm["id"], other["id"]]}, headers=as_user("maker2")).status_code == 403


def test_excel_export_with_display_currency(client):
    style = _hm_style(client)
    client.post(f"/api/styles/{style['id']}/costings", json={"change_reason": "legacy quote", "inputs": _hm_inputs()})
    r = client.get(f"/api/styles/{style['id']}/costings/1/export.xlsx", params={"currency": "EUR"})
    assert r.status_code == 200
    ws = load_workbook(BytesIO(r.content)).active
    rows = list(ws.iter_rows(values_only=True))
    header = next(row for row in rows if row[0] == "Cost line")
    assert header[2:5] == ("Amount (INR)", "Amount (USD)", "Amount (EUR)")
    landed = next(row for row in rows if row[0] and str(row[0]).startswith("Landed"))
    assert landed[4] == pytest.approx(landed[2] / 95)
    assert client.get(f"/api/styles/{style['id']}/costings/1/export.xlsx", params={"currency": "JPY"}).status_code == 422
