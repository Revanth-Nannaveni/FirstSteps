"""Reading product data from a tech pack. The Claude call is replaced by a canned answer shaped like the
Carter's 5PK BS tech pack shown in the 27 Nov 2026 walkthrough."""
import io

from PIL import Image

from app import extraction
from app.product_data import FabricLine, Garment, ProductData

from .test_api import _hm_style, client  # noqa: F401  (client is a fixture)


def _canned(content):
    _canned.content = content
    bs1 = Garment(name="BS1", product_category="Bodysuit", fabric_composition="100% Cotton",
                  fabric_construction="1x1 Rib", gsm=190, fabric_classification="AOP (All Over Print)",
                  aop_technique="Pigment Print", aop_ground_colour="Classic Ivory", aop_colours=12)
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


def _png() -> bytes:
    out = io.BytesIO()
    Image.new("RGB", (40, 30), "white").save(out, "PNG")
    return out.getvalue()


def _upload(client, style_id, name="techpack.png", kind="techpack", data=None):
    data = _png() if data is None else data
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
    assert data["sources"] == ["techpack.png: image"]
    # Values outside First Steps' lists are dropped and reported, not kept.
    bs5 = pd["garments"][1]
    assert bs5["embellishments"] == ["Embroidery"]
    assert bs5["embroidery_type"] == ""
    assert "BS5: embroidery_type '3D Embroidery' is not a listed choice" in data["uncertain"]
    # More AOP colours than the 10-colour maximum are kept but flagged.
    assert pd["garments"][0]["aop_colours"] == 12
    assert "BS1: AOP colours 12 is over the 10-colour maximum" in data["uncertain"]
    assert client.get(f"/api/styles/{style['id']}").json()["product_data"] is None  # nothing saved


def test_extract_needs_a_readable_document(client, monkeypatch):
    monkeypatch.setattr(extraction, "call_model", _canned)
    style = _hm_style(client)
    r = client.post(f"/api/styles/{style['id']}/extract", json={})
    assert r.status_code == 422 and "upload the tech pack" in r.json()["detail"]
    doc = _upload(client, style["id"], name="techpack.dwg", data=b"CAD")
    r = client.post(f"/api/styles/{style['id']}/extract", json={"document_ids": [doc["id"]]})
    assert r.status_code == 422 and "can't be read" in r.json()["detail"]
    doc = _upload(client, style["id"], name="broken.pdf", data=b"not a pdf")
    r = client.post(f"/api/styles/{style['id']}/extract", json={"document_ids": [doc["id"]]})
    assert r.status_code == 422 and "not a readable PDF" in r.json()["detail"]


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


def _xlsx() -> bytes:
    from openpyxl import Workbook
    wb = Workbook()
    wb.active.append(["Style", "Fabric", "GSM"])
    wb.active.append(["1X528810", "100% BCI Cotton 1x1 Rib", 190])
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def test_other_formats_become_readable_content(tmp_path):
    """Spreadsheets become text, TIFFs become JPEGs, and zips are opened and each file converted."""
    from app import documents
    tif = io.BytesIO()
    Image.new("RGB", (3000, 2000), "white").save(tif, "TIFF")
    zipped = io.BytesIO()
    import zipfile
    with zipfile.ZipFile(zipped, "w") as z:
        z.writestr("quote/line sheet.xlsx", _xlsx())
        z.writestr("quote/notes.dwg", b"CAD")
    files = {"1_sheet.xlsx": _xlsx(), "2_cad.tif": tif.getvalue(), "3_quote.zip": zipped.getvalue()}
    for name, data in files.items():
        (tmp_path / name).write_bytes(data)
    batch = documents.to_batch([tmp_path / n for n in files])
    types = [b["type"] for b in batch.blocks]
    assert types == ["text", "image", "text"]
    assert "1X528810\t100% BCI Cotton 1x1 Rib\t190" in batch.blocks[0]["text"]
    assert batch.blocks[1]["source"]["media_type"] == "image/jpeg"
    assert batch.notes == ["sheet.xlsx: spreadsheet, 1 sheet(s) as text",
                           "cad.tif: image resized to 1568 px",
                           "quote.zip › quote/line sheet.xlsx: spreadsheet, 1 sheet(s) as text",
                           "quote.zip › quote/notes.dwg: left out (file type not read)"]
