"""Pictures out of PowerPoint, Excel and Word files, so the AI can see them and a garment can be cut out of them.

- PowerPoint: a slide is rebuilt as one image, its pictures and text in place. A garment and its labels are separate
  objects on a CAD slide, so they only make sense together. Lines, arrows and shape fills are not drawn.
- Excel and Word: each embedded picture, in a fixed order, with where it sits (sheet, row and that row's text).

Everything is addressed by the file and a number from 0 (slide, or picture), like the pages of a PDF.
"""
from __future__ import annotations

import io
import posixpath
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image, ImageDraw, ImageFont, ImageOps

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
XDR = "{http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing}"
S = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

EMU_PER_POINT = 12700
MIN_PICTURE = 40  # pixels; smaller pictures are icons and tick marks


def _open(source: Path | bytes):
    return io.BytesIO(source) if isinstance(source, bytes) else str(source)


# --- PowerPoint --------------------------------------------------------------

@dataclass
class _Frame:
    """Maps a group's own coordinates to slide pixels."""
    sx: float
    sy: float
    tx: float
    ty: float

    def place(self, xfrm) -> tuple[float, float, float, float] | None:
        off, ext = (xfrm.find(f"{A}off"), xfrm.find(f"{A}ext")) if xfrm is not None else (None, None)
        if off is None or ext is None:
            return None
        return (int(off.get("x")) * self.sx + self.tx, int(off.get("y")) * self.sy + self.ty,
                int(ext.get("cx")) * self.sx, int(ext.get("cy")) * self.sy)

    def inside(self, xfrm) -> _Frame:
        box = self.place(xfrm)
        ch_off, ch_ext = (xfrm.find(f"{A}chOff"), xfrm.find(f"{A}chExt")) if xfrm is not None else (None, None)
        if box is None or ch_off is None or ch_ext is None:
            return self
        x, y, w, h = box
        sx, sy = w / (int(ch_ext.get("cx")) or 1), h / (int(ch_ext.get("cy")) or 1)
        return _Frame(sx, sy, x - int(ch_off.get("x")) * sx, y - int(ch_off.get("y")) * sy)


def slide_count(source: Path | bytes) -> int:
    from pptx import Presentation
    return len(Presentation(_open(source)).slides)


def render_slides(source: Path | bytes, edge: int, only: int | None = None):
    """Yield (slide number from 0, image) for every slide, or for one."""
    from pptx import Presentation
    deck = Presentation(_open(source))
    scale = edge / max(deck.slide_width, deck.slide_height)
    size = (round(deck.slide_width * scale), round(deck.slide_height * scale))
    slides = list(deck.slides)
    if only is not None and not 0 <= only < len(slides):
        raise IndexError("no such slide")
    for n, slide in enumerate(slides):
        if only is None or n == only:
            canvas = Image.new("RGB", size, "white")
            texts: list[tuple] = []
            _draw(slide.shapes._spTree, _Frame(scale, scale, 0, 0), canvas, slide, scale, texts)
            for item in texts:  # on top of the pictures, so a label is never hidden
                _text(canvas, scale, *item)
            yield n, canvas


def _draw(tree, frame: _Frame, canvas: Image.Image, slide, scale: float, texts: list) -> None:
    for el in tree:
        if el.tag == f"{P}grpSp":
            _draw(el, frame.inside(el.find(f"{P}grpSpPr/{A}xfrm")), canvas, slide, scale, texts)
        elif el.tag in (f"{P}pic", f"{P}sp"):
            xfrm = el.find(f"{P}spPr/{A}xfrm")
            box = frame.place(xfrm) or _inherited(el, frame, slide)
            if box is None:
                continue
            fill = el.find(f"{P}blipFill") if el.tag == f"{P}pic" else el.find(f"{P}spPr/{A}blipFill")
            if fill is not None:
                _paste(canvas, slide, fill, xfrm, box)
            body = el.find(f"{P}txBody")
            if body is not None:
                texts.append((body, box))
        elif el.tag == f"{P}graphicFrame":
            xfrm = el.find(f"{P}xfrm")
            box = frame.place(xfrm)
            table = el.find(f".//{A}tbl")
            if box is None or table is None:
                continue
            y = box[1]
            widths = [int(c.get("w", 0)) * frame.sx for c in table.iter(f"{A}gridCol")]
            for row in table.iter(f"{A}tr"):
                height, x = int(row.get("h", 0)) * frame.sy, box[0]
                for cell, width in zip(row.findall(f"{A}tc"), widths):
                    if (body := cell.find(f"{A}txBody")) is not None:
                        texts.append((body, (x, y, width, height)))
                    x += width
                y += height


def _inherited(el, frame: _Frame, slide):
    """A placeholder without its own position takes it from the slide layout."""
    ph = el.find(f".//{P}nvPr/{P}ph")
    if ph is None:
        return None
    for shape in slide.placeholders:
        if shape._element is el and shape.width and shape.height:
            return (shape.left * frame.sx + frame.tx, shape.top * frame.sy + frame.ty,
                    shape.width * frame.sx, shape.height * frame.sy)
    return None


def _paste(canvas: Image.Image, slide, fill, xfrm, box) -> None:
    blip = fill.find(f"{A}blip")
    rid = blip.get(f"{R}embed") if blip is not None else None
    if not rid:
        return
    x, y, w, h = box
    try:
        with Image.open(io.BytesIO(slide.part.related_part(rid).blob)) as opened:
            img = opened.convert("RGBA")
    except (OSError, ValueError, KeyError):
        return  # a format Pillow cannot read
    crop = fill.find(f"{A}srcRect")
    if crop is not None:
        l, t, r, b = (int(crop.get(k, 0)) / 100000 for k in "ltrb")
        area = (round(max(l, 0) * img.width), round(max(t, 0) * img.height),
                round((1 - max(r, 0)) * img.width), round((1 - max(b, 0)) * img.height))
        if area[0] < area[2] and area[1] < area[3]:
            img = img.crop(area)
    width, height = round(w), round(h)
    if not (0 < width <= canvas.width * 4 and 0 < height <= canvas.height * 4):
        return
    img = img.resize((width, height), Image.LANCZOS)
    if xfrm is not None:
        if xfrm.get("flipH") == "1":
            img = ImageOps.mirror(img)
        if xfrm.get("flipV") == "1":
            img = ImageOps.flip(img)
        if rot := int(xfrm.get("rot", 0)) / 60000:
            img = img.rotate(-rot, expand=True, resample=Image.BICUBIC)
    canvas.paste(img, (round(x + w / 2 - img.width / 2), round(y + h / 2 - img.height / 2)), img)


def _text(canvas: Image.Image, scale: float, body, box) -> None:
    x, y, w, _ = box
    draw = ImageDraw.Draw(canvas)
    top = y + 2
    for paragraph in body.findall(f"{A}p"):
        text = "".join("\n" if n.tag == f"{A}br" else n.text or "" for n in paragraph.iter(f"{A}t", f"{A}br"))
        sizes = [int(p.get("sz")) for p in paragraph.iter(f"{A}rPr") if p.get("sz")]
        points = (max(sizes) if sizes else 1000) / 100
        font = ImageFont.load_default(size=max(9, points * EMU_PER_POINT * scale * 0.9))
        for line in text.split("\n"):
            for part in _wrap(line, font, max(w - 4, 20)):
                draw.text((x + 2, top), part, fill="black", font=font, stroke_width=2, stroke_fill="white")
                top += font.size * 1.2


def _wrap(line: str, font, width: float) -> list[str]:
    lines, current = [], ""
    for word in line.split():
        longer = f"{current} {word}".strip()
        if current and font.getlength(longer) > width:
            lines.append(current)
            current = word
        else:
            current = longer
    return [*lines, current]


def slide_texts(source: Path | bytes) -> list[str]:
    """Each slide's text, including text in groups and tables."""
    from pptx import Presentation
    out = []
    for slide in Presentation(_open(source)).slides:
        paragraphs = ("".join(t.text or "" for t in p.iter(f"{A}t")).strip() for p in slide.shapes._spTree.iter(f"{A}p"))
        out.append("\n".join(p for p in paragraphs if p))
    return out


# --- Excel and Word ----------------------------------------------------------

@dataclass
class Embedded:
    part: str  # the picture's path inside the file
    where: str  # e.g. "sheet BB1, row 12"


def _rels(z: zipfile.ZipFile, part: str) -> dict[str, str]:
    """Relationship id -> path in the file, for one part."""
    folder, name = posixpath.split(part)
    try:
        root = ElementTree.fromstring(z.read(f"{folder}/_rels/{name}.rels"))
    except KeyError:
        return {}
    return {r.get("Id"): r.get("Target").lstrip("/") if r.get("Target").startswith("/")
            else posixpath.normpath(posixpath.join(folder, r.get("Target")))
            for r in root if r.get("TargetMode") != "External"}


def _usable(z: zipfile.ZipFile, part: str) -> bool:
    try:
        with Image.open(io.BytesIO(z.read(part))) as img:
            return min(img.size) >= MIN_PICTURE and img.format not in ("WMF", "EMF")
    except (OSError, ValueError, KeyError):
        return False


def embedded_pictures(source: Path | bytes, suffix: str) -> list[Embedded]:
    """The pictures of an Excel or Word file, in order; the same picture used again is listed once, with every
    place it is used."""
    with zipfile.ZipFile(_open(source)) as z:
        placed = _word(z) if suffix == ".docx" else _excel(z)
        places: dict[str, list[str]] = {}
        for part, where in placed:
            if where not in places.setdefault(part, []):
                places[part].append(where)
        return [Embedded(part, "; ".join(w for w in where[:4] if w) + (f" and {len(where) - 4} more" if len(where) > 4 else ""))
                for part, where in places.items() if _usable(z, part)]


def _word(z: zipfile.ZipFile):
    rels = _rels(z, "word/document.xml")
    for blip in ElementTree.fromstring(z.read("word/document.xml")).iter(f"{A}blip"):
        if part := rels.get(blip.get(f"{R}embed")):
            yield part, ""


def _excel(z: zipfile.ZipFile):
    rels = _rels(z, "xl/workbook.xml")
    for sheet in ElementTree.fromstring(z.read("xl/workbook.xml")).iter(f"{S}sheet"):
        part = rels.get(sheet.get(f"{R}id"))
        if not part or sheet.get("state") in ("hidden", "veryHidden"):
            continue
        for drawing in (t for t in _rels(z, part).values() if re.match(r"xl/drawings/drawing[^/]*\.xml$", t)):
            targets = _rels(z, drawing)
            for anchor in ElementTree.fromstring(z.read(drawing)):
                row = anchor.find(f"{XDR}from/{XDR}row")
                where = f"sheet {sheet.get('name')}" + (f", row {int(row.text) + 1}" if row is not None else "")
                for blip in anchor.iter(f"{A}blip"):
                    if target := targets.get(blip.get(f"{R}embed")):
                        yield target, where


def embedded_image(source: Path | bytes, suffix: str, number: int) -> Image.Image:
    found = embedded_pictures(source, suffix)
    if not 0 <= number < len(found):
        raise IndexError("no such picture")
    return read_part(source, found[number].part)


def read_part(source: Path | bytes, part: str) -> Image.Image:
    with zipfile.ZipFile(_open(source)) as z, Image.open(io.BytesIO(z.read(part))) as img:
        return ImageOps.exif_transpose(img.copy())
