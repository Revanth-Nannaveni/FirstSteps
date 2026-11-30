"""Reading product data from a tech pack. The Claude call is replaced by a canned answer shaped like the
Carter's 5PK BS tech pack shown in the 27 Nov 2026 walkthrough."""
from app import extraction
from app.product_data import FabricLine, Garment, ProductData

from .test_api import _hm_style, client  # noqa: F401  (client is a fixture)


def _canned(content):
    _canned.content = content
    bs1 = Garment(name="BS1", product_category="Bodysuit", fabric_composition="100% Cotton",
                  fabric_construction="1x1 Rib", gsm=190, fabric_classification="AOP (All Over Print)",
                  aop_technique="Pigment Print", aop_ground_colour="Classic Ivory")
    bs5 = Garment(name="BS5", product_category="Bodysuit", fabric_composition="100% Cotton",
                  fabric_construction="1x1 Rib", gsm=190, fabric_classification="Solid Dyed",
                  embellishments=["Embroidery", "Sparkles"], embroidery_type="3D Embroidery")
    return extraction.TechPackExtract(
        pack_description="5PK BS", customer="Carter's", uncertain=["BS1: fabric classification"],
        product_data=ProductData(
            pack_type="Multipack", garments=[bs1, bs5], style_no="1X528810", customer_season="SU27",
            country_of_origin="India",
            fabric_lines=[FabricLine(garment="BS1", part="Body", fabric_code="RI10451", composition="100% BCI Cotton",
                                     construction="1x1 Rib", gsm=190, colour_code="WH190750", colour_name="Classic Ivory",
                                     print_reference="RBA-26-5904 R", print_technique="Pigment 2-way")]))


def _upload(client, style_id, name="techpack.png", kind="techpack", data=b"\x89PNG\r\n\x1a\nfake"):
    return client.post(f"/api/styles/{style_id}/documents", data={"kind": kind},
                       files={"file": (name, data, "application/octet-stream")}).json()


def test_extract_reads_uploaded_tech_pack(client, monkeypatch):
    monkeypatch.setattr(extraction, "call_model", _canned)
    style = _hm_style(client)
    _upload(client, style["id"])
    _upload(client, style["id"], name="measurements.pdf", kind="measurements", data=b"%PDF-1.4")
    r = client.post(f"/api/styles/{style['id']}/extract", json={})
    assert r.status_code == 200, r.text
    data = r.json()
    # Only the tech pack is sent (measurement specs are not product data), as a base64 image.
    blocks = _canned.content
    assert [b["type"] for b in blocks] == ["image", "text"]
    assert blocks[0]["source"]["media_type"] == "image/png"
    pd = data["product_data"]
    assert (pd["style_no"], pd["country_of_origin"], pd["pack_type"]) == ("1X528810", "India", "Multipack")
    assert pd["fabric_lines"][0]["fabric_code"] == "RI10451"
    # Values outside First Steps' lists are dropped and reported, not kept.
    bs5 = pd["garments"][1]
    assert bs5["embellishments"] == ["Embroidery"]
    assert bs5["embroidery_type"] == ""
    assert "BS5: embroidery_type '3D Embroidery' is not a listed choice" in data["uncertain"]
    assert client.get(f"/api/styles/{style['id']}").json()["product_data"] is None  # nothing saved


def test_extract_needs_a_readable_document(client, monkeypatch):
    monkeypatch.setattr(extraction, "call_model", _canned)
    style = _hm_style(client)
    r = client.post(f"/api/styles/{style['id']}/extract", json={})
    assert r.status_code == 422 and "upload the tech pack" in r.json()["detail"]
    doc = _upload(client, style["id"], name="techpack.xlsx")
    r = client.post(f"/api/styles/{style['id']}/extract", json={"document_ids": [doc["id"]]})
    assert r.status_code == 422 and "only images" in r.json()["detail"]


def test_extract_reports_missing_api_key(client, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    style = _hm_style(client)
    _upload(client, style["id"])
    r = client.post(f"/api/styles/{style['id']}/extract", json={})
    assert r.status_code == 422
    assert "not configured" in r.json()["detail"] or "API key" in r.json()["detail"]


def test_flat_model_output_converts_numbers():
    """The model returns every field as text; numbers become numbers and blanks become None."""
    garment = {name: "" for name in extraction.ReadGarment.model_fields}
    garment.update(name="BS1", gsm="190 GSM", aop_colours="", embroidery_stitch_count="4,500",
                   finishes=[], features=[], embellishments=[], trims=[])
    line = {name: "" for name in extraction.ReadFabricLine.model_fields}
    line.update(garment="BS1", gsm="190")
    out = extraction.ModelOutput.model_validate({
        "pack_description": "5PK BS", "customer": "Carter's", "uncertain": [],
        "product_data": {"pack_type": "Multipack", "style_no": "1X528810", "customer_season": "SU27",
                         "country_of_origin": "India", "garments": [garment], "fabric_lines": [line]}})
    result = extraction._to_extract(out)
    g = result.product_data.garments[0]
    assert (g.gsm, g.aop_colours, g.embroidery_stitch_count) == (190.0, None, 4500)
    assert result.product_data.fabric_lines[0].gsm == 190.0
