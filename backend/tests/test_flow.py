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
