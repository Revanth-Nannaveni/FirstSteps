"""Reading product data from a tech pack. The Claude call is replaced by a canned answer shaped like the
Carter's 5PK BS tech pack shown in the 27 Nov 2026 walkthrough."""
import io

import pytest

from PIL import Image

from app import documents, extraction
from app.product_data import FabricLine, Garment, ProductData
from app.routers import styles

from .test_api import _hm_style, client  # noqa: F401  (client is a fixture)


@pytest.fixture(autouse=True)
def no_second_look(monkeypatch):
    """The per-page look that places each garment's picture exactly is a real AI call: off unless a test sets it."""
    monkeypatch.setattr(extraction, "call_locate", lambda page, garments: {})


@pytest.fixture(autouse=True)
def read_at_once(monkeypatch):
    """Readings run in a thread; in tests they finish within the request unless a test wants the thread."""
    monkeypatch.setattr(styles, "_in_background", lambda work, *args: work(*args))


def _read(client, style_id, **body) -> dict:
    """Read the tech pack and return the reading in one dict, as the screen shows it."""
    r = client.post(f"/api/styles/{style_id}/extract", json=body)
    assert r.status_code == 202, r.text
    status = client.get(f"/api/styles/{style_id}/extract").json()
    assert status["status"] == "done", status
    draft = client.get(f"/api/styles/{style_id}").json()["product_draft"]
    return {**draft["read"], "product_data": draft["product_data"]}


def _read_error(client, style_id, **body) -> str:
    assert client.post(f"/api/styles/{style_id}/extract", json=body).status_code == 202
    status = client.get(f"/api/styles/{style_id}/extract").json()
    assert status["status"] == "failed"
    return status["error"]


def _canned(content):
    _canned.content = content
    bs1 = Garment(name="BS1", product_category="Bodysuit", fabric_composition="100% Cotton",
                  fabric_construction="1x1 Rib", gsm=190, fabric_classification="AOP (All Over Print)",
                  aop_technique="Pigment Print", aop_ground_colour="Classic Ivory", aop_colours=12)
    bs5 = Garment(name="BS5", product_category="Bodysuit", fabric_composition="100% Cotton",
                  fabric_construction="1x1 Rib", gsm=190, fabric_classification="Solid Dyed",
                  shade="Mid Shade", embellishments=["Embroidery", "Sparkles"], embroidery_type="3D Embroidery")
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
    data = _read(client, style["id"])
    # Only the tech pack is sent (measurement specs are not product data), as a base64 image.
    blocks = _canned.content
    assert [b["type"] for b in blocks] == ["text", "image", "text"]  # each picture is labelled "[Picture N: ...]"
    assert blocks[1]["source"]["media_type"] == "image/png"
    pd = data["product_data"]
    assert (pd["style_no"], pd["country_of_origin"], pd["pack_type"]) == ("1X528810", "India", "Multipack")
    assert pd["fabric_lines"][0]["fabric_code"] == "RI10451"
    assert data["sources"] == ["techpack.png: image"]
    # A field that selects rates (shade) must be a listed value: anything else is cleared and asked for.
    bs5 = pd["garments"][1]
    assert bs5["shade"] == ""
    assert "BS5: shade 'Mid Shade' is not a listed choice" in data["uncertain"]
    # Other fields keep the tech pack's own wording.
    assert bs5["embellishments"] == ["Embroidery", "Sparkles"]
    assert bs5["embroidery_type"] == "3D Embroidery"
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
    assert "can't be read" in _read_error(client, style["id"], document_ids=[doc["id"]])
    doc = _upload(client, style["id"], name="broken.pdf", data=b"not a pdf")
    assert "not a readable PDF" in _read_error(client, style["id"], document_ids=[doc["id"]])


def test_extract_reports_missing_api_key(client, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_AUTH_TOKEN", raising=False)
    style = _hm_style(client)
    _upload(client, style["id"])
    error = _read_error(client, style["id"])
    assert "not configured" in error or "API key" in error


def test_flat_model_output_converts_numbers():
    """The model returns every field as text; counts become numbers, blanks become None, GSM stays text."""
    garment = {name: "" for name in extraction.ReadGarment.model_fields}
    garment.update(name="BS1", gsm="190 GSM", aop_colours="", embroidery_stitch_count="4,500",
                   finishes=[], features=[], embellishments=[], trims=[],
                   components=[{"kind": "Trim", "item": "Buttons", "quantity": 2, "size": "15 mm"}])
    line = {name: "" for name in extraction.ReadFabricLine.model_fields}
    line.update(garment="BS1", gsm="280-300GSM")
    out = extraction.ModelOutput.model_validate({
        "pack_description": "5PK BS", "customer": "Carter's", "uncertain": [],
        "product_data": {"pack_type": "Multipack", "style_no": "1X528810", "customer_season": "SU27",
                         "country_of_origin": "India", "garments": [garment], "fabric_lines": [line]}})
    result = extraction._to_extract(out)
    g = result.product_data.garments[0]
    assert (g.gsm, g.aop_colours, g.embroidery_stitch_count) == ("190", None, 4500)
    assert result.product_data.fabric_lines[0].gsm == "280-300"  # a range stays a range
    assert g.components[0].model_dump() == {"kind": "Trim", "item": "Buttons", "quantity": "2", "size": "15 mm",
                                            "specification": ""}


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
    assert types == ["text", "text", "image", "text"]
    assert "1X528810\t100% BCI Cotton 1x1 Rib\t190" in batch.blocks[0]["text"]
    assert batch.blocks[1]["text"] == "[Picture 1: cad.tif, page 1]"
    assert batch.blocks[2]["source"]["media_type"] == "image/jpeg"
    assert batch.notes == ["sheet.xlsx: spreadsheet, 1 sheet(s) as text",
                           "cad.tif: image resized to 1568 px",
                           "quote.zip › quote/line sheet.xlsx: spreadsheet, 1 sheet(s) as text",
                           "quote.zip › quote/notes.dwg: left out (file type not read)"]


def test_pages_are_numbered_and_garment_pictures_cut_out(client, monkeypatch):
    """Every page the AI sees is labelled "Picture N"; the garment's picture reference becomes its file and page,
    and the server cuts the boxed area out of that page."""
    def answer(content):
        labels = [b["text"] for b in content if b["type"] == "text" and b["text"].startswith("[Picture")]
        assert labels == ["[Picture 1: techpack.png, page 1]"]
        result = _canned(content)
        result.product_data.garments[0].picture = "Picture 1"
        result.product_data.garments[0].picture_box = "100,100,900,900"  # rough
        result.product_data.garments[1].picture = "Picture 7"  # no such picture: cleared
        return result
    monkeypatch.setattr(extraction, "call_model", answer)
    looked = []

    def second_look(page_jpeg, garments):
        looked.append(garments)
        with Image.open(io.BytesIO(page_jpeg)) as img:
            assert img.size == (1200, 900)  # the whole page, enlarged, with the grid drawn on it
        return {"bs1": "0,0,500,1000"}  # the exact box replaces the rough one
    monkeypatch.setattr(extraction, "call_locate", second_look)
    style = _hm_style(client)
    page = io.BytesIO()
    Image.new("RGB", (400, 300), "white").save(page, "PNG")
    _upload(client, style["id"], data=page.getvalue())
    data = _read(client, style["id"])
    bs1, bs5 = data["product_data"]["garments"]
    assert (bs1["picture"], bs1["picture_page"], bs1["picture_member"]) == ("Picture 1", 0, "")
    assert bs1["picture_source"].endswith("_techpack.png")
    assert bs1["picture_caption"] == "techpack.png, page 1"  # the page label when the AI gave no caption
    assert (bs5["picture"], bs5["picture_source"]) == ("", "")
    assert looked == [[("BS1", "techpack.png, page 1")]] and bs1["picture_box"] == "0,0,500,1000"  # one look, for the page BS1 is on
    r = client.get(f"/api/styles/{style['id']}/garment-picture",
                   params={"source": bs1["picture_source"], "page": 0, "box": bs1["picture_box"]})
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"
    with Image.open(io.BytesIO(r.content)) as img:
        assert img.size == (208, 300)  # the left half, widened by 4% of its width
    r = client.get(f"/api/styles/{style['id']}/garment-picture", params={"source": "99_other.png"})
    assert r.status_code == 404


def test_pictures_inside_zips_and_pdf_pages_can_be_cut_out(tmp_path):
    from app import documents
    pdf_path = tmp_path / "pack.pdf"
    Image.new("RGB", (200, 100), "white").save(pdf_path, "PDF")
    zipped = tmp_path / "2_cads.zip"
    import zipfile
    with zipfile.ZipFile(zipped, "w") as z:
        z.write(pdf_path, "cads/pack.pdf")
    batch = documents.to_batch([tmp_path / "pack.pdf", zipped])
    assert [(v["file"], v["member"], v["page"]) for v in batch.views] == [(0, "", 0), (1, "cads/pack.pdf", 0)]
    other = tmp_path / "3_other.zip"
    with zipfile.ZipFile(other, "w") as z:
        z.writestr("cad.png", _png())
    batch = documents.to_batch([other])
    assert batch.views == [{"file": 0, "member": "cad.png", "page": 0, "label": "other.zip › cad.png, page 1"}]
    with Image.open(io.BytesIO(documents.picture(zipped, "cads/pack.pdf", 0, "500,0,1000,1000"))) as img:
        assert img.size[0] < img.size[1] * 1.2  # the right half of a 2:1 page, not the whole page
    with Image.open(io.BytesIO(documents.picture(zipped, "cads/pack.pdf", 0, "not a box"))) as img:
        assert img.size[0] == 2 * img.size[1]  # no usable box: the whole page


def test_garment_of_several_fabrics_lists_every_composition():
    """A garment made of more than one fabric shows each fabric by part, main body first; one fabric is unchanged."""
    from app.product_data import FabricLine as Line
    pd = ProductData(
        garments=[Garment(name="TOP 1", fabric_composition="97% BCI Cotton / 3% Elastane"),
                  Garment(name="BS1", fabric_composition="100% Cotton")],
        fabric_lines=[Line(garment="TOP 1", part="Rib cuffs", composition="100% Cotton"),
                      Line(garment="TOP 1", part="Body", composition="97% BCI Cotton / 3% Elastane"),
                      Line(garment="TOP 1", part="Neck binding", composition="100%  cotton"),
                      Line(garment="BS1", part="Body", composition="100% BCI Cotton")])
    extraction.all_compositions(pd)
    assert pd.garments[0].fabric_composition == \
        "Body: 97% BCI Cotton / 3% Elastane; Rib cuffs, Neck binding: 100% Cotton"
    assert pd.garments[1].fabric_composition == "100% Cotton"
    # Editing in the form can leave empty entries; they are dropped on save.
    assert Garment(fabric_composition="Body: 100% Cotton; ; Rib: 95% Cotton / 5% Elastane; ").fabric_composition == \
        "Body: 100% Cotton; Rib: 95% Cotton / 5% Elastane"


def test_documents_can_be_viewed_or_downloaded(client):
    """PDFs and images open in the browser, a TIFF is converted to an image it can show, and an Excel file is
    downloaded; a document of another style is not served."""
    style = _hm_style(client)
    png = _upload(client, style["id"])
    tif = io.BytesIO()
    Image.new("RGB", (600, 400), "white").save(tif, "TIFF")
    tiff = _upload(client, style["id"], name="cad sheet.tif", data=tif.getvalue())
    sheet = _upload(client, style["id"], name="line sheet.xlsx", data=_xlsx())
    url = lambda doc: f"/api/styles/{style['id']}/documents/{doc['id']}/file"  # noqa: E731
    r = client.get(url(png))
    assert r.headers["content-type"] == "image/png" and r.headers["content-disposition"].startswith("inline")
    assert r.content == _png()
    r = client.get(url(tiff))
    assert r.headers["content-type"] == "image/jpeg" and r.headers["content-disposition"].startswith("inline")
    with Image.open(io.BytesIO(r.content)) as img:
        assert img.size == (600, 400)
    r = client.get(url(sheet))
    assert r.headers["content-disposition"] == "attachment; filename*=UTF-8''line%20sheet.xlsx"
    other = _hm_style(client)
    assert client.get(f"/api/styles/{other['id']}/documents/{png['id']}/file").status_code == 404


def test_reading_and_unsaved_edits_are_kept_as_a_draft_until_saved(client, monkeypatch):
    """A reading is kept on the style straight away, edits replace it, saving clears it; own fields are kept."""
    style = _hm_style(client)
    _upload(client, style["id"])
    read = extraction.TechPackExtract(pack_description="3PK", customer="H&M", uncertain=["G1: GSM"],
                                      product_data=ProductData(pack_type="Multipack", garments=[Garment(name="G1")]))
    monkeypatch.setattr(extraction, "extract", lambda paths: read)
    _upload(client, style["id"])
    _read(client, style["id"])
    draft = client.get(f"/api/styles/{style['id']}").json()["product_draft"]
    assert draft["product_data"]["garments"][0]["name"] == "G1" and draft["read"]["uncertain"] == ["G1: GSM"]
    assert draft["saved_at"]

    edited = {"pack_type": "Multipack", "garments": [
        {"name": "G1", "custom_fields": [{"name": "Care label", "value": "3 languages"}]}]}
    r = client.patch(f"/api/styles/{style['id']}", json={"product_draft": {"product_data": edited, "read": draft["read"]}})
    assert r.json()["product_draft"]["product_data"]["garments"][0]["custom_fields"] == [{"name": "Care label", "value": "3 languages"}]
    assert r.json()["product_data"] is None  # a draft is not the saved product data

    r = client.patch(f"/api/styles/{style['id']}", json={"product_data": edited})
    assert r.json()["product_draft"] is None
    assert r.json()["product_data"]["garments"][0]["custom_fields"][0]["value"] == "3 languages"
    assert "custom_fields" not in extraction.TEMPLATE  # the AI is not asked for them


def _picture_of(colour, size=(200, 100)) -> io.BytesIO:
    out = io.BytesIO()
    Image.new("RGB", size, colour).save(out, "PNG")
    out.seek(0)
    return out


def _colour(data: bytes) -> tuple:
    with Image.open(io.BytesIO(data)) as img:
        return img.convert("RGB").getpixel((img.width // 2, img.height // 2))


def _near(a, b) -> bool:
    return all(abs(x - y) < 12 for x, y in zip(a, b))


def test_powerpoint_slides_are_seen_whole_and_garments_cut_out(tmp_path):
    """A slide is one numbered picture, with pictures inside groups in place, and can be cut like a page."""
    from pptx import Presentation
    from pptx.util import Inches
    deck = Presentation()  # 10 x 7.5 in
    deck.slides.add_slide(deck.slide_layouts[6])
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    group = slide.shapes.add_group_shape()
    group.shapes.add_picture(_picture_of("red"), Inches(1), Inches(3), Inches(2), Inches(3))
    group.shapes.add_textbox(Inches(1), Inches(6), Inches(2), Inches(1)).text_frame.text = "Hooded romper"
    group.left, group.top = Inches(6), Inches(3)  # moved as a group: the picture goes with it
    path = tmp_path / "1_cads.pptx"
    deck.save(path)
    batch = documents.to_batch([path])
    assert [v["label"] for v in batch.views] == ["cads.pptx, slide 1", "cads.pptx, slide 2"]
    assert "Hooded romper" in batch.blocks[0]["text"]
    whole = documents.picture(path, "", 1, "")
    with Image.open(io.BytesIO(whole)) as img:
        assert img.size == (1400, 1050)
        x = next(x for x in range(0, 1400, 20) if _near(img.getpixel((x, 500)), (255, 0, 0)))
        assert x > 700  # on the right half, where the group was moved
    with pytest.raises(IndexError):
        documents.picture(path, "", 5, "")


def test_excel_pictures_are_sent_with_their_row_and_shown(tmp_path):
    from openpyxl import Workbook
    from openpyxl.drawing.image import Image as SheetImage
    wb = Workbook()
    ws = wb.active
    ws.title = "Line"
    ws["B2"], ws["B5"] = "BS1", "BS2"
    for colour, cell in (("red", "A2"), ("blue", "A5"), ("green", "A7")):
        size = (10, 10) if colour == "green" else (200, 100)  # green is an icon, not a garment
        ws.add_image(SheetImage(_picture_of(colour, size)), cell)
    path = tmp_path / "2_line.xlsx"
    wb.save(path)
    batch = documents.to_batch([path])
    assert [v["label"] for v in batch.views] == ["line.xlsx, picture 1, sheet Line, row 2", "line.xlsx, picture 2, sheet Line, row 5"]
    assert "row 5:\t\tBS2" in batch.blocks[0]["text"]
    assert _near(_colour(documents.picture(path, "", 0, "")), (255, 0, 0))
    assert _near(_colour(documents.picture(path, "", 1, "")), (0, 0, 255))


def test_every_sheet_is_read_even_after_a_huge_one(tmp_path, monkeypatch):
    """A long lookup sheet is shortened itself; the sheets after it, hidden ones included, are read whole."""
    from openpyxl import Workbook
    monkeypatch.setattr(documents, "MAX_SHEET_TEXT", 5000)
    wb = Workbook()
    wb.active.title = "Header"
    wb.active.append(["Style", "AW27-NB-02"])
    lookups = wb.create_sheet("Lookups")
    for i in range(2000):
        lookups.append([f"Choice {i}"])
    bom = wb.create_sheet("BOM")
    bom.append(["Body", "95% Cotton 5% Elastane"])
    bom.sheet_state = "hidden"
    wb.create_sheet("Copy").append(["Style", "AW27-NB-02"])
    wb.create_sheet("Blank")
    path = tmp_path / "3_pack.xlsx"
    wb.save(path)
    batch = documents.to_batch([path])
    text = batch.blocks[0]["text"]
    assert "[sheet BOM (hidden)]\nrow 1:\tBody\t95% Cotton 5% Elastane" in text
    assert "[sheet Copy]\n(same content as sheet Header)" in text
    assert "Choice 0" in text and "Choice 1999" not in text and len(text) < 5500
    assert batch.notes == ["pack.xlsx: spreadsheet, 4 sheet(s) as text (Header, Lookups, BOM, Copy); "
                           "too long, end left out: Lookups; 1 empty sheet(s)"]


def test_second_look_boxes_are_matched_by_number():
    found = [{"number": 2, "box": "0,500,1000,1000"}, {"number": "1", "box": "0,0,1000,500"}, {"number": 9, "box": "1,1,2,2"}, "x"]
    assert extraction._boxes_by_name(found, [("BS1", "blue"), ("BS2", "")]) == {
        extraction._norm("BS1"): "0,0,1000,500", extraction._norm("BS2"): "0,500,1000,1000"}


def test_reading_runs_in_the_background(client, monkeypatch):
    """Starting a reading returns at once; its progress, result or failure is asked for separately."""
    import threading
    gate, threads = threading.Event(), []

    def extract(paths):
        assert gate.wait(10)
        return extraction.TechPackExtract(pack_description="Deck", customer="Target", uncertain=[],
                                          product_data=ProductData(garments=[Garment(name="Romper")]))

    def background(work, *args):
        threads.append(threading.Thread(target=work, args=args, daemon=True))
        threads[-1].start()

    monkeypatch.setattr(extraction, "extract", extract)
    monkeypatch.setattr(styles, "_in_background", background)
    style = _hm_style(client)
    url = f"/api/styles/{style['id']}/extract"
    assert client.get(url).json()["status"] == "none"
    _upload(client, style["id"])
    assert client.post(url, json={}).json()["status"] == "running"
    assert client.post(url, json={}).json()["status"] == "running" and len(threads) == 1  # not started twice
    assert client.get(url).json()["status"] == "running"
    gate.set()
    threads[0].join(10)
    done = client.get(url).json()
    assert (done["status"], done["error"]) == ("done", "") and done["finished_at"]
    assert client.get(f"/api/styles/{style['id']}").json()["product_draft"]["product_data"]["garments"][0]["name"] == "Romper"
    client.patch(f"/api/styles/{style['id']}", json={"product_draft": None})
    assert client.get(url).json()["status"] == "none"


def test_a_reading_that_breaks_or_is_cut_off_says_so(client, monkeypatch):
    from app import db as app_db

    def broken(paths):
        raise RuntimeError("boom")

    monkeypatch.setattr(extraction, "extract", broken)
    style = _hm_style(client)
    _upload(client, style["id"])
    assert "stopped unexpectedly" in _read_error(client, style["id"])
    monkeypatch.setattr(styles, "_in_background", lambda work, *args: None)  # the server stops before it ends
    client.post(f"/api/styles/{style['id']}/extract", json={})
    styles.stop_interrupted_readings(app_db.engine)
    status = client.get(f"/api/styles/{style['id']}/extract").json()
    assert status["status"] == "failed" and "restarted" in status["error"]


def test_progress_follows_the_garments_written(monkeypatch):
    from app import progress
    start = '{"garment_count":"4","product_data":{"garments":['
    assert extraction.written("") == extraction.written(start) == 0
    two = start + '{"name":"A","colour":"red"},{"name" : "B"},{"name":"C"'
    assert extraction.written(two) == pytest.approx(0.45)  # two of four finished
    assert extraction.written(two + '}],"fabric_lines":[{') == 0.95
    assert 0 < extraction.written(two.replace("garment_count", "x")) < 0.9  # the count was left out

    clock = [0.0]
    monkeypatch.setattr(progress.time, "monotonic", lambda: clock[0])
    bar = progress.Progress()
    bar.at(5, until=20, pace=40)
    assert bar.percent == 5
    clock[0] = 40
    assert 13 <= bar.percent <= 15
    clock[0] = 9999
    assert bar.percent == 19 or bar.percent == 20
    bar.at(10)
    assert bar.percent >= 19  # never back
    bar.at(100)
    assert bar.percent == 99  # not finished until the result is stored


def test_reading_reports_its_percentage(client, monkeypatch):
    from app import progress
    seen = []

    def extract(paths):
        progress.current.get().at(42)
        seen.append(client.get(url).json())
        return extraction.TechPackExtract(pack_description="", customer="", uncertain=[],
                                          product_data=ProductData(garments=[Garment(name="Romper")]))

    monkeypatch.setattr(extraction, "extract", extract)
    style = _hm_style(client)
    url = f"/api/styles/{style['id']}/extract"
    _upload(client, style["id"])
    client.post(url, json={})
    assert (seen[0]["status"], seen[0]["percent"]) == ("running", 42)
    assert client.get(url).json()["percent"] is None
