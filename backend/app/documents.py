"""Turn whatever a customer sends into content the AI can read.

Customers send tech packs as PDFs, Illustrator files, images (including huge TIFFs), Excel line sheets,
PowerPoint CADs, Word files and zips of all of these. The Claude API reads PDFs, images and text, within limits
(about 32 MB per request, 100 PDF pages per document, images up to 8000 px). This module converts each file into
content blocks that fit, and reports what it sent and what it had to leave out.
"""
from __future__ import annotations

import base64
import csv
import hashlib
import io
import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree

import pypdfium2 as pdfium
from PIL import Image, ImageOps

Image.MAX_IMAGE_PIXELS = 400_000_000  # buyer TIFFs and page renders are large but trusted uploads

IMAGE_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif"}
RASTER = {".tif", ".tiff", ".bmp"}
PDF_LIKE = {".pdf", ".ai"}  # Illustrator files saved with PDF compatibility (the default) are PDFs inside
SHEETS = {".xlsx", ".xlsm"}
TEXT = {".csv", ".txt"}
SUPPORTED = set(IMAGE_TYPES) | RASTER | PDF_LIKE | SHEETS | TEXT | {".pptx", ".docx", ".zip"}

LONG_EDGE = 1568  # the API scales larger images down to this, so rendering bigger only costs upload size
DIRECT_PDF_BYTES = 20_000_000  # a PDF this small with few pages goes as a document (text layer + pages)
DIRECT_PDF_PAGES = 100
DIRECT_IMAGE_BYTES = 4_500_000
MAX_IMAGES = 60  # pages and pictures per request
MAX_PAYLOAD = 24_000_000  # base64 bytes per request, under the API's 32 MB limit
MAX_TEXT = 60_000  # characters of spreadsheet or document text per file


class DocumentError(ValueError):
    """A file that cannot be read at all; the message is shown to the user."""


@dataclass
class Batch:
    """Content blocks for one request, with a budget and a note of what each file became."""
    blocks: list[dict] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    images: int = 0
    payload: int = 0
    seen: set[str] = field(default_factory=set)  # content hashes, so a file repeated inside zips is read once
    # Every page or picture the AI sees, numbered from 1 ("Picture 3"), so it can say where a garment is drawn.
    views: list[dict] = field(default_factory=list)
    # Where the file being converted came from: (index in the uploaded files, path inside a zip); None when it
    # cannot be opened again for a picture (a zip inside a zip).
    origin: tuple[int, str] | None = None

    def _view(self, name: str, page: int) -> str:
        """Record a page or picture as the next numbered view and return the label shown to the AI before it."""
        if self.origin is None:
            return ""
        self.views.append({"file": self.origin[0], "member": self.origin[1], "page": page,
                           "label": f"{name}, page {page + 1}"})
        return f"[Picture {len(self.views)}: {name}, page {page + 1}]"

    def room_for(self, size: int, images: int = 1) -> bool:
        return self.images + images <= MAX_IMAGES and self.payload + size <= MAX_PAYLOAD

    def add_image(self, data: bytes, media_type: str, name: str = "", page: int = 0) -> bool:
        """Add an image; with a name it is a page or picture of that file, numbered so the AI can refer to it."""
        b64 = base64.standard_b64encode(data).decode()
        if not self.room_for(len(b64)):
            return False
        if name and (label := self._view(name, page)):
            self.blocks.append({"type": "text", "text": label})
        self.blocks.append({"type": "image", "source": {"type": "base64", "media_type": media_type, "data": b64}})
        self.images += 1
        self.payload += len(b64)
        return True

    def add_pdf(self, data: bytes, pages: int, name: str = "") -> bool:
        b64 = base64.standard_b64encode(data).decode()
        if not self.room_for(len(b64), pages):
            return False
        if name and self.origin is not None:
            first = len(self.views) + 1
            for page in range(pages):
                self._view(name, page)
            self.blocks.append({"type": "text", "text": f"[Pictures {first} to {first + pages - 1}: pages 1 to {pages} "
                                                        f"of {name}, in order]"})
        self.blocks.append({"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": b64}})
        self.images += pages
        self.payload += len(b64)
        return True

    def add_text(self, title: str, text: str) -> None:
        text = text[:MAX_TEXT]
        self.blocks.append({"type": "text", "text": f"--- {title} ---\n{text}"})
        self.payload += len(text)


def _jpeg(img: Image.Image) -> bytes:
    img = ImageOps.exif_transpose(img)
    if img.mode not in ("RGB", "L"):
        background = Image.new("RGB", img.size, "white")
        rgba = img.convert("RGBA")
        background.paste(rgba, mask=rgba.split()[-1])
        img = background
    img.thumbnail((LONG_EDGE, LONG_EDGE))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=82, optimize=True)
    return out.getvalue()


def _image(name: str, data: bytes, batch: Batch) -> None:
    suffix = Path(name).suffix.lower()
    with Image.open(io.BytesIO(data)) as img:
        if suffix in IMAGE_TYPES and len(data) <= DIRECT_IMAGE_BYTES and max(img.size) <= 8000 and not getattr(img, "n_frames", 1) > 1:
            sent = batch.add_image(data, IMAGE_TYPES[suffix], name)
            batch.notes.append(f"{name}: image" if sent else f"{name}: left out (request full)")
            return
        frames = getattr(img, "n_frames", 1)
        sent = 0
        for i in range(frames):
            img.seek(i)
            if not batch.add_image(_jpeg(img.copy()), "image/jpeg", name, i):
                break
            sent += 1
    batch.notes.append(f"{name}: {'image' if frames == 1 else f'{sent} of {frames} frames'} resized to {LONG_EDGE} px"
                       if sent else f"{name}: left out (request full)")


def _pdf(name: str, source: Path | bytes, size: int, batch: Batch) -> None:
    try:
        pdf = pdfium.PdfDocument(source)
    except pdfium.PdfiumError:
        if name.lower().endswith(".ai"):
            raise DocumentError(f"{name}: this Illustrator file has no PDF content. Re-save it with "
                                "'Create PDF Compatible File' ticked, or export it as PDF")
        raise DocumentError(f"{name}: not a readable PDF (damaged or password protected)")
    with pdf:
        pages = len(pdf)
        if name.lower().endswith(".pdf") and size <= DIRECT_PDF_BYTES and pages <= DIRECT_PDF_PAGES:
            data = source.read_bytes() if isinstance(source, Path) else source
            if batch.add_pdf(data, pages, name):
                batch.notes.append(f"{name}: PDF, {pages} page(s)")
                return
        sent = 0
        for i in range(pages):
            page = pdf[i]
            width, height = page.get_size()
            scale = min(LONG_EDGE / max(width, height), 4.0)
            bitmap = page.render(scale=scale)
            ok = batch.add_image(_jpeg(bitmap.to_pil()), "image/jpeg", name, i)
            bitmap.close()
            page.close()
            if not ok:
                break
            sent += 1
    kind = "Illustrator file" if name.lower().endswith(".ai") else "PDF"
    if sent == pages:
        batch.notes.append(f"{name}: {kind}, {pages} page(s) as images")
    else:
        batch.notes.append(f"{name}: {kind}, first {sent} of {pages} page(s) as images (the rest did not fit one request)")


def _sheet(name: str, data: bytes, batch: Batch) -> None:
    from openpyxl import load_workbook  # already a dependency for the Excel export
    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    parts = []
    for ws in wb.worksheets:
        rows = []
        for row in ws.iter_rows(values_only=True):
            cells = ["" if v is None else str(v).strip() for v in row]
            while cells and not cells[-1]:
                cells.pop()
            if any(cells):
                rows.append("\t".join(cells))
        if rows:
            parts.append(f"[sheet {ws.title}]\n" + "\n".join(rows))
    wb.close()
    batch.add_text(f"{name} (spreadsheet)", "\n\n".join(parts))
    batch.notes.append(f"{name}: spreadsheet, {len(parts)} sheet(s) as text")


def _csv(name: str, data: bytes, batch: Batch) -> None:
    text = data.decode("utf-8", errors="replace")
    if name.lower().endswith(".csv"):
        text = "\n".join("\t".join(r) for r in csv.reader(io.StringIO(text)))
    batch.add_text(name, text)
    batch.notes.append(f"{name}: text")


def _pptx(name: str, data: bytes, batch: Batch) -> None:
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    deck = Presentation(io.BytesIO(data))
    texts, pictures, left_out = [], 0, 0
    for n, slide in enumerate(deck.slides, 1):
        lines = []
        for shape in slide.shapes:
            if shape.has_text_frame and shape.text_frame.text.strip():
                lines.append(shape.text_frame.text.strip())
            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                try:
                    with Image.open(io.BytesIO(shape.image.blob)) as img:
                        if batch.add_image(_jpeg(img.copy()), "image/jpeg"):
                            pictures += 1
                        else:
                            left_out += 1
                except (OSError, ValueError):
                    left_out += 1
        if lines:
            texts.append(f"[slide {n}]\n" + "\n".join(lines))
    if texts:
        batch.add_text(f"{name} (slides)", "\n\n".join(texts))
    note = f"{name}: {len(deck.slides)} slide(s), text and {pictures} picture(s)"
    batch.notes.append(note + (f"; {left_out} picture(s) left out" if left_out else ""))


def _docx(name: str, data: bytes, batch: Batch) -> None:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        xml = z.read("word/document.xml")
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        paragraphs = ["".join(t.text or "" for t in p.iter(f"{ns}t")) for p in ElementTree.fromstring(xml).iter(f"{ns}p")]
        batch.add_text(f"{name} (document)", "\n".join(p for p in paragraphs if p.strip()))
        pictures = 0
        for member in z.namelist():
            if member.startswith("word/media/") and Path(member).suffix.lower() in IMAGE_TYPES | dict.fromkeys(RASTER):
                with Image.open(io.BytesIO(z.read(member))) as img:
                    if batch.add_image(_jpeg(img.copy()), "image/jpeg"):
                        pictures += 1
    batch.notes.append(f"{name}: Word document, text and {pictures} picture(s)")


def _zip(name: str, data: bytes, batch: Batch, depth: int) -> None:
    if depth > 2:
        batch.notes.append(f"{name}: left out (zip nested too deep)")
        return
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        members = [m for m in z.infolist() if not m.is_dir() and "__MACOSX" not in m.filename
                   and not Path(m.filename).name.startswith(("~$", "."))]
        outer = batch.origin
        for m in members:
            inner = f"{name} › {m.filename}"
            # Pictures can be cropped again from a file in a zip, not from a zip inside a zip.
            batch.origin = (outer[0], m.filename) if outer is not None and depth == 0 else None
            if Path(m.filename).suffix.lower() not in SUPPORTED:
                batch.notes.append(f"{inner}: left out (file type not read)")
                continue
            if m.file_size > 1_000_000_000:
                batch.notes.append(f"{inner}: left out (over 1 GB)")
                continue
            data = z.read(m)
            digest = hashlib.sha256(data).hexdigest()
            if digest in batch.seen:
                continue  # the same file again (zips often repeat it in several folders)
            batch.seen.add(digest)
            try:
                add_file(inner, data, batch, depth + 1)
            except DocumentError as e:
                batch.notes.append(str(e))
        batch.origin = outer


def add_file(name: str, source: Path | bytes, batch: Batch, depth: int = 0) -> None:
    """Convert one file (by path or bytes) and add it to the batch."""
    suffix = Path(name).suffix.lower()
    if suffix not in SUPPORTED:
        raise DocumentError(f"{name}: this file type can't be read. Send PDF, Illustrator, images, "
                            "Excel, PowerPoint, Word or a zip of these")
    size = source.stat().st_size if isinstance(source, Path) else len(source)
    try:
        if suffix in PDF_LIKE:
            return _pdf(name, source, size, batch)
        data = source.read_bytes() if isinstance(source, Path) else source
        if suffix in IMAGE_TYPES or suffix in RASTER:
            return _image(name, data, batch)
        if suffix in SHEETS:
            return _sheet(name, data, batch)
        if suffix in TEXT:
            return _csv(name, data, batch)
        if suffix == ".pptx":
            return _pptx(name, data, batch)
        if suffix == ".docx":
            return _docx(name, data, batch)
        return _zip(name, data, batch, depth)
    except DocumentError:
        raise
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as e:
        raise DocumentError(f"{name}: could not be opened ({type(e).__name__})") from e


def display_name(path: Path) -> str:
    """Stored uploads are named '<id>_<original name>'; show the original."""
    return re.sub(r"^\d+_", "", path.name)


def to_batch(paths: list[Path]) -> Batch:
    batch = Batch()
    for i, path in enumerate(paths):
        batch.origin = (i, "")
        add_file(display_name(path), path, batch)
    if not batch.blocks:
        raise DocumentError("nothing in the uploaded files could be read")
    return batch


PICTURE_EDGE = 1400  # long edge of a garment picture cut from a page


def _box(box: str, width: int, height: int) -> tuple[int, int, int, int] | None:
    """A "x0,y0,x1,y1" box in thousandths of the page, widened a little, as pixels; None when unusable."""
    try:
        x0, y0, x1, y1 = (float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", box)[:4])
    except ValueError:
        return None
    if not (0 <= x0 < x1 <= 1000 and 0 <= y0 < y1 <= 1000):
        return None
    pad_x, pad_y = (x1 - x0) * 0.04, (y1 - y0) * 0.04
    return (int(max(0, x0 - pad_x) * width / 1000), int(max(0, y0 - pad_y) * height / 1000),
            int(min(1000, x1 + pad_x) * width / 1000), int(min(1000, y1 + pad_y) * height / 1000))


def picture(path: Path, member: str, page: int, box: str, edge: int = PICTURE_EDGE) -> bytes:
    """A garment's picture as JPEG: the boxed area of one page or frame of an uploaded file (or of a file inside an
    uploaded zip), or the whole page when there is no usable box."""
    name = member or display_name(path)
    if member:
        with zipfile.ZipFile(path) as z:
            source: Path | bytes = z.read(member)
    else:
        source = path
    suffix = Path(name).suffix.lower()
    if suffix in PDF_LIKE:
        with pdfium.PdfDocument(source) as pdf:
            pg = pdf[page]
            width, height = pg.get_size()
            region = _box(box, 1000, 1000)
            # Render so the cut-out comes out about PICTURE_EDGE wide, within sensible limits.
            share = max((region[2] - region[0]) / 1000, (region[3] - region[1]) / 1000) if region else 1
            scale = min(max(edge / (max(width, height) * max(share, 0.05)), 0.5), 8.0)
            bitmap = pg.render(scale=scale)
            img = bitmap.to_pil()
            bitmap.close()
            pg.close()
    else:
        with Image.open(io.BytesIO(source) if isinstance(source, bytes) else source) as opened:
            opened.seek(page)
            img = ImageOps.exif_transpose(opened.copy())
    region = _box(box, *img.size)
    if region:
        img = img.crop(region)
    img = img.convert("RGB")
    img.thumbnail((edge, edge))
    out = io.BytesIO()
    img.save(out, "JPEG", quality=88)
    return out.getvalue()


def grid_page(path: Path, member: str, page: int) -> bytes:
    """A whole page with a numbered grid over it (0-1000 across and down, lines every 100, ticks every 50), so the
    AI can point to an area by reading the numbers rather than estimating."""
    from PIL import ImageDraw, ImageFont
    with Image.open(io.BytesIO(picture(path, member, page, ""))) as page_img:
        img = page_img.convert("RGB")
    width, height = img.size
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font = ImageFont.load_default(size=max(12, width // 70))
    for k in range(0, 1001, 50):
        x, y = k * (width - 1) / 1000, k * (height - 1) / 1000
        strong = k % 100 == 0
        colour = (220, 0, 0, 150) if strong else (220, 0, 0, 60)
        draw.line([(x, 0), (x, height)], fill=colour, width=2 if strong else 1)
        draw.line([(0, y), (width, y)], fill=colour, width=2 if strong else 1)
        if strong:
            for tx, ty in ((x + 3, 2), (x + 3, height - font.size - 4)):
                draw.text((tx, ty), str(k), fill=(200, 0, 0, 255), font=font, stroke_width=2, stroke_fill=(255, 255, 255, 255))
            for tx, ty in ((3, y + 2), (width - font.size * 2.6, y + 2)):
                draw.text((tx, ty), str(k), fill=(200, 0, 0, 255), font=font, stroke_width=2, stroke_fill=(255, 255, 255, 255))
    img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    out = io.BytesIO()
    img.save(out, "JPEG", quality=85)
    return out.getvalue()
