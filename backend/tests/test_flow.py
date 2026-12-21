"""First Steps' costing flow (Nov 2026): product data, missing-data prompts, similar products,
repricing from masters, and a reason for changing the proposed cost."""
import pytest

from app.product_data import Garment, ProductData, missing_fields, similarity

from .test_api import _hm_inputs, _hm_style, as_user, client  # noqa: F401  (client is a fixture)

BODYSUIT = {"name": "BS1", "product_category": "Bodysuit", "fabric_composition": "100% Cotton",
            "fabric_construction": "1x1 Rib", "gsm": 190, "fabric_classification": "Solid Dyed",
            "shade": "Light Shade", "neck": "Self Fabric Binding", "opening": "Shoulder Opening"}


def _with_product_data(client, garments, pack_type="3pk Bodysuit", costed=True) -> dict:
    style = _hm_style(client)
    client.patch(f"/api/styles/{style['id']}", json={"product_data": {"pack_type": pack_type, "garments": garments}})
    if costed:
        client.post(f"/api/styles/{style['id']}/costings", json={"inputs": _hm_inputs(quoted_price_fc=None)})
    return style


def test_missing_fields_follow_the_checklist():
    assert missing_fields(ProductData()) == ["Pack type", "At least one garment"]
    g = Garment(name="BS4", product_category="Bodysuit", fabric_composition="100% Cotton",
                fabric_construction="Interlock", gsm=180, fabric_classification="AOP (All Over Print)",
                embellishments=["Embroidery"])
    assert missing_fields(ProductData(pack_type="5pk Sleepsuit", garments=[g])) == [
        "BS4: AOP colours", "BS4: AOP coverage %", "BS4: AOP technique", "BS4: embroidery type", "BS4: stitch count"]
    solid = Garment(**BODYSUIT)
    assert missing_fields(ProductData(pack_type="3pk Bodysuit", garments=[solid])) == []
    assert missing_fields(ProductData(pack_type="3pk Bodysuit", garments=[solid.model_copy(update={"shade": ""})])) == ["BS1: shade"]


def test_similarity_scores_and_differences():
    a = ProductData(pack_type="3pk Bodysuit", garments=[Garment(**BODYSUIT)])
    assert similarity(a, a) == (1.0, [])
    darker = ProductData(pack_type="3pk Bodysuit", garments=[Garment(**BODYSUIT | {"shade": "Dark Shade", "gsm": 195})])
    score, differences = similarity(a, darker)
    assert differences == ["BS1: shade Dark Shade"]  # 5 gsm apart is within tolerance
    assert score == pytest.approx(9 / 10)


def test_style_reports_missing_product_data(client):
    style = _hm_style(client)
    assert style["missing"] == ["Pack type", "At least one garment"]
    updated = client.patch(f"/api/styles/{style['id']}", json={"product_data": {
        "pack_type": "3pk Bodysuit", "garments": [BODYSUIT | {"shade": ""}]}}).json()
    assert updated["missing"] == ["BS1: shade"]
    assert updated["product_data"]["garments"][0]["gsm"] == "190"  # GSM is kept as text, so ranges survive


def test_similar_products_show_existing_cost(client):
    old_same = _with_product_data(client, [BODYSUIT])
    _with_product_data(client, [BODYSUIT | {"fabric_construction": "Interlock", "shade": "Dark Shade"}])
    _with_product_data(client, [BODYSUIT], costed=False)  # not costed: not offered
    new = _with_product_data(client, [BODYSUIT], costed=False)
    found = client.get(f"/api/styles/{new['id']}/similar").json()
    assert [f["style"]["id"] for f in found][0] == old_same["id"]
    assert found[0]["score"] == 1 and found[0]["revision"] == 1
    assert found[0]["production_cost"] == pytest.approx(387.26, abs=0.01)
    assert len(found) == 2
    assert found[1]["differences"] == ["BS1: fabric construction Interlock", "BS1: shade Dark Shade"]
    assert client.get(f"/api/styles/{new['id']}/similar", headers=as_user("maker2")).status_code == 403


def test_reprice_takes_latest_master_prices(client):
    admin = as_user("admin")
    trim = client.post("/api/trims", json={"code": "SNAP-1", "group": "Snaps", "description": "Ring snap", "rate": 1.5},
                       headers=admin).json()
    style = _hm_style(client)
    cpm = next(c for c in client.get("/api/cpm-rates").json() if c["product_category"] == "BODYSUIT")
    inputs = _hm_inputs(trims=[{"description": "Ring snap", "consumption": 4, "rate": 1.5, "trim_id": trim["id"]}],
                        cpm_rate_id=cpm["id"], cpm=cpm["cpm"])
    client.post("/api/trims", json={"code": "SNAP-1", "group": "Snaps", "description": "Ring snap", "rate": 1.8}, headers=admin)
    client.post("/api/cpm-rates", json={"product_category": "BODYSUIT", "efficiency_pct": 60, "cpm": 3.6}, headers=admin)
    r = client.post(f"/api/styles/{style['id']}/costings/reprice", json=inputs).json()
    assert r["inputs"]["trims"][0]["rate"] == 1.8
    assert r["inputs"]["cpm"] == 3.6
    assert "Trim SNAP-1: 1.5 → 1.8" in r["changes"]


def test_changing_the_proposed_cost_needs_a_reason(client):
    style = _hm_style(client)
    url = f"/api/styles/{style['id']}/costings"
    assert client.post(url, json={"inputs": _hm_inputs(quoted_price_fc=None)}).status_code == 201
    assert client.post(url, json={"inputs": _hm_inputs()}).status_code == 422  # quoted price differs from proposed
    saved = client.post(url, json={"inputs": _hm_inputs(), "change_reason": "Buyer target price"}).json()
    assert saved["change_reason"] == "Buyer target price"


def test_block_images(client, tmp_path, monkeypatch):
    monkeypatch.setattr("app.routers.blocks.IMAGE_DIR", tmp_path)
    block = next(b for b in client.get("/api/blocks").json() if b["block_no"] == "SMP-BS-002")
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 20
    assert client.post(f"/api/blocks/{block['id']}/images", files={"file": ("bs.png", png, "image/png")}).status_code == 403
    r = client.post(f"/api/blocks/{block['id']}/images", files={"file": ("bs.png", png, "image/png")}, headers=as_user("admin"))
    assert r.status_code == 201
    image = r.json()["images"][0]
    assert client.get(f"/api/blocks/{block['id']}/images/{image['id']}").content == png
    bad = client.post(f"/api/blocks/{block['id']}/images", files={"file": ("x.exe", b"MZ", "application/x-msdownload")},
                      headers=as_user("admin"))
    assert bad.status_code == 422


def test_matching_settings_decide_what_counts_as_similar(client):
    """The admin sets the criteria, GSM tolerance and minimum match; below the minimum a product is not similar."""
    _with_product_data(client, [BODYSUIT | {"fabric_construction": "Interlock", "shade": "Dark Shade", "gsm": 200}])
    new = _with_product_data(client, [BODYSUIT], costed=False)
    settings = client.get("/api/matching-settings").json()
    assert settings["min_score"] == 0.7 and settings["gsm_tolerance"] == 10
    found = client.get(f"/api/styles/{new['id']}/similar").json()[0]
    assert found["score"] == pytest.approx(0.8) and found["similar"] is True  # 8 of 10: construction, shade differ
    assert client.put("/api/matching-settings", json=settings | {"min_score": 0.9}).status_code == 403  # admin only
    admin = as_user("admin")
    assert client.put("/api/matching-settings", json=settings | {"min_score": 0.9}, headers=admin).status_code == 200
    assert client.get(f"/api/styles/{new['id']}/similar").json()[0]["similar"] is False
    # Only category and GSM compared, GSM within 5: 190 vs 200 no longer counts as the same.
    narrow = settings | {"criteria": ["product_category", "gsm"], "pack_type": False, "gsm_tolerance": 5, "min_score": 0.9}
    client.put("/api/matching-settings", json=narrow, headers=admin)
    found = client.get(f"/api/styles/{new['id']}/similar").json()[0]
    assert found["score"] == 0.5 and found["differences"] == ["BS1: gsm 200"]
    assert client.put("/api/matching-settings", json=settings | {"criteria": ["colour_of_sky"]}, headers=admin).status_code == 422


def test_new_product_costing_sheet_is_priced_from_the_masters(client):
    """No similar product: fabrics with their shade, the category's CPM, trims at master rates, customer terms."""
    admin = as_user("admin")
    client.post("/api/trims", json={"code": "SNAP-1", "group": "Snaps", "description": "Ring snap", "rate": 1.5,
                                    "wastage_pct": 2}, headers=admin)
    garment = BODYSUIT | {"trims": ["Ring Snap"], "components": [{"kind": "Trim", "item": "Woven badge", "quantity": "2"}]}
    style = _with_product_data(client, [garment], costed=False)
    client.patch(f"/api/styles/{style['id']}", json={"product_data": {
        "pack_type": "3pk Bodysuit", "garments": [garment],
        "fabric_lines": [{"garment": "BS1", "part": "Body", "composition": "100% Cotton", "construction": "1x1 Rib", "gsm": "190"},
                         {"garment": "BS1", "part": "Binding", "composition": "95% Cotton 5% Elastane"}]}})
    r = client.post(f"/api/styles/{style['id']}/costings/new-product")
    assert r.status_code == 200, r.text
    inputs, notes = r.json()["inputs"], r.json()["changes"]
    assert [f["component"] for f in inputs["fabrics"]] == ["Body", "Binding"]
    assert {f["shade_code"] for f in inputs["fabrics"]} == {"LIGHT"}  # light shade: dyeing rate from the shade master
    assert inputs["cpm"] == 3.35 and inputs["terms_id"]  # BODYSUIT CPM from the seeded master
    snap = next(t for t in inputs["trims"] if "Ring Snap" in t["description"])
    assert (snap["rate"], snap["wastage_pct"], snap["consumption"]) == (1.5, 2, 1)
    badge = next(t for t in inputs["trims"] if "Woven badge" in t["description"])
    assert (badge["rate"], badge["consumption"]) == (0, 2)
    assert any("enter the rate for Woven badge" in n for n in notes)
    assert client.post(f"/api/styles/{style['id']}/costings/preview", json=inputs).status_code == 200


def test_costing_taken_from_a_base_uses_this_products_shade(client):
    medium = BODYSUIT | {"shade": "Medium Shade"}
    style = _with_product_data(client, [medium], costed=False)
    inputs = _hm_inputs(quoted_price_fc=None)
    inputs["fabrics"][0] |= {"shade_code": "DARK", "base_rate_per_kg": 300}
    r = client.post(f"/api/styles/{style['id']}/costings/reprice", json=inputs).json()
    assert r["inputs"]["fabrics"][0]["shade_code"] == "MEDIUM"
    assert any("DARK → MEDIUM" in c for c in r["changes"])
