"""Draws the sign-in page's animated GIFs (our own artwork) into frontend/public/login.

Run from the repository root:  backend/.venv/Scripts/python frontend/scripts/make_login_gifs.py
Each also gets a still PNG for people who ask their system for less motion.
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "public" / "login"
ORANGE, CHARCOAL, DARK, GREY, LIGHT, WHITE = "#f16338", "#363839", "#212121", "#8f9293", "#e2e2e2", "#ffffff"
PAGE = "#f3f3f3"  # about the page's background (.login in styles.css): the footprints fade into it
SS = 4  # drawn this much larger, then reduced for smooth edges


def rgb(colour):
    return tuple(int(colour[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(rgb(a), rgb(b)))


class Pen:
    """Draws in final-size units on a larger canvas."""
    def __init__(self, width, height, ground):
        self.size = (width, height)
        self.img = Image.new("RGB", (width * SS, height * SS), ground)
        self.d = ImageDraw.Draw(self.img)

    def _s(self, points):
        return [(x * SS, y * SS) for x, y in points]

    def box(self, x0, y0, x1, y1, fill, r=0):
        self.d.rounded_rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], r * SS, fill=fill)

    def disc(self, x, y, r, fill, ry=None):
        ry = ry or r
        self.d.ellipse([(x - r) * SS, (y - ry) * SS, (x + r) * SS, (y + ry) * SS], fill=fill)

    def line(self, points, fill, width):
        self.d.line(self._s(points), fill=fill, width=round(width * SS), joint="curve")

    def poly(self, points, fill):
        self.d.polygon(self._s(points), fill=fill)

    def done(self):
        return self.img.resize(self.size, Image.LANCZOS)


def heart(pen, x, y, s, fill):
    pen.disc(x - s * .5, y - s * .25, s * .56, fill)
    pen.disc(x + s * .5, y - s * .25, s * .56, fill)
    pen.poly([(x - s * 1.02, y), (x + s * 1.02, y), (x, y + s * 1.15)], fill)


def sewing_frame(t):
    """t runs 0..1 over three stitches."""
    pen = Pen(260, 180, WHITE)
    stitch, needle_x = 14, 72
    shift = t * stitch * 3
    down = (1 - math.cos(t * 3 * 2 * math.pi)) / 2  # needle: 0 up, 1 in the fabric
    # spool and thread
    pen.box(150, 16, 154, 42, GREY)
    pen.box(141, 18, 163, 38, ORANGE, 3)
    for y in (23, 28, 33):
        pen.line([(141, y), (163, y - 2)], "#d9502a", 1)
    pen.box(138, 14, 166, 19, DARK, 2)
    pen.box(138, 37, 166, 42, DARK, 2)
    pen.line([(141, 30), (96, 32 - 3 * down), (needle_x, 40)], ORANGE, 1.6)
    # machine
    pen.box(44, 40, 224, 76, CHARCOAL, 14)
    pen.box(176, 44, 224, 146, CHARCOAL, 10)
    pen.box(44, 40, 98, 104, CHARCOAL, 12)
    pen.box(112, 54, 164, 60, ORANGE, 3)
    pen.disc(70, 60, 7, WHITE)
    pen.disc(70, 60, 3.4, ORANGE)
    # handwheel
    pen.box(222, 60, 232, 76, GREY, 2)
    pen.disc(240, 68, 15, DARK)
    pen.disc(240, 68, 11, LIGHT)
    for k in range(3):
        a = -t * 3 * 2 * math.pi + k * 2 * math.pi / 3
        pen.line([(240, 68), (240 + 11 * math.cos(a), 68 + 11 * math.sin(a))], DARK, 2.6)
    pen.disc(240, 68, 3.6, ORANGE)
    # base
    pen.box(14, 142, 246, 166, CHARCOAL, 7)
    pen.box(14, 158, 246, 166, DARK, 4)
    # fabric moving left, with hearts; seam only where it has been sewn
    pen.box(0, 124, 172, 143, "#fbd9cc", 2)
    for k in range(-1, 6):
        x = k * stitch * 3 - shift + 30
        if x < 166:
            heart(pen, x, 136, 4.2, ORANGE)
    for k in range(0, 9):
        x = needle_x - k * stitch - (shift % stitch)
        if x > 3:
            pen.line([(x - 8, 128.5), (x, 128.5)], DARK, 2)
    pen.box(172, 124, 176, 143, WHITE)
    # needle and foot, in front
    y = 104 + 14 * down
    pen.box(needle_x - 4, 98, needle_x + 4, y, GREY, 1)
    pen.line([(needle_x, y), (needle_x, y + 12)], DARK, 2)
    pen.box(needle_x + 9, 100, needle_x + 13, 120, GREY)
    pen.poly([(needle_x + 6, 119), (needle_x + 22, 119), (needle_x + 24, 124), (needle_x + 5, 124)], GREY)
    return pen.done()


def footprint(pen, cx, cy, left, fill):
    """A baby's bare footprint walking to the right."""
    inner = 1 if left else -1  # the big toe is on the inner side, towards the other foot
    pen.disc(cx - 9, cy, 6.6, fill, 6)
    pen.disc(cx - 2, cy + inner * -.8, 9, fill, 5.8)
    pen.disc(cx + 5, cy, 7.5, fill, 8)
    for dx, dy, r in [(16.4, 5.4, 3.5), (17.6, .2, 2.6), (16.6, -3.8, 2.3), (14.4, -7, 2.1), (11.4, -9.4, 1.8)]:
        pen.disc(cx + dx, cy + inner * dy, r, fill)


def steps_frame(t, width, count, rest=8):
    """One footprint after another from edge to edge, each fading behind the walker."""
    pen = Pen(width, 58, PAGE)
    first, last = 16, width - 21  # the heel and the toes just inside the picture
    now = t * (count + rest)
    for i in range(count):
        age = now - i
        if age < 0:
            continue
        strength = max(0, 1 - max(0, age - 1.5) / 6.5)
        if strength > 0:
            footprint(pen, first + i * (last - first) / (count - 1), 18 if i % 2 else 40, bool(i % 2), mix(PAGE, ORANGE, strength))
    return pen.done()


def save(name, frames, ms, still):
    """The ground is saved as transparent; `still` is the number of the frame kept as a PNG."""
    # One palette for all frames, so colours do not flicker.
    sheet = Image.new("RGB", (frames[0].width, frames[0].height * 6))
    for k in range(6):
        sheet.paste(frames[k * len(frames) // 6], (0, k * frames[0].height))
    palette = sheet.quantize(64, method=Image.Quantize.MEDIANCUT)
    flat = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    ground = flat[0].getpixel((0, 0))
    flat[0].save(OUT / f"{name}.gif", save_all=True, append_images=flat[1:], duration=ms, loop=0,
                 transparency=ground, disposal=2, optimize=False)
    flat[still].save(OUT / f"{name}.png", transparency=ground)
    print(name, frames[0].size, len(frames), "frames", (OUT / f"{name}.gif").stat().st_size // 1024, "KB")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    sewing = [sewing_frame(k / 36) for k in range(36)]
    save("sewing", sewing, 50, 0)
    for name, width, count in [("steps", 1280, 25), ("steps-short", 480, 10)]:  # short: for phones
        frames = (count + 8) * 3
        save(name, [steps_frame(k / frames, width, count) for k in range(frames)], 110, count * 2)
