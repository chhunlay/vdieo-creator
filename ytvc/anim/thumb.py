"""`ytvc thumbnail`: three 1280x720 YouTube thumbnail designs in the flat-vector style, to choose from."""
import math
import re
from pathlib import Path

import cairo
from PIL import Image, ImageDraw

from .. import story as story_mod
from . import draw as d
from .icons import icon

OUT_W, OUT_H = 1280, 720
YELLOW_T = (255, 214, 64, 255)
WHITE_T = (255, 255, 255, 255)
INK_T = (16, 22, 40, 255)


def _sunburst(c, cx, cy, a, b, rays=18, spin=0.0):
    c.set_source_rgb(*a)
    c.paint()
    for k in range(rays):
        t0 = spin + k * 2 * math.pi / rays
        c.move_to(cx, cy)
        c.arc(cx, cy, 2600, t0, t0 + math.pi / rays)
        c.close_path()
        d.fill(c, b)


def headline(c, s, highlight, x, y, max_w, size=150, anchor="l"):
    """
    Big uppercase thumbnail text with a thick dark outline and a hard shadow; `highlight` words in yellow.

    Parameters:
    s (str): The text (2-6 words reads best).
    highlight (str): Words of `s` to colour yellow.
    x, y (float): Left (or centre, anchor "c") and vertical centre of the block.
    max_w (int): Wrap width in pixels.
    """
    words = s.upper().split()
    marked = {w.strip(".,!?") for w in highlight.upper().split()}
    while True:
        font = d._font("ExtraBold", size)
        lines, cur = [], []
        for w in words:
            if cur and font.getlength(" ".join(cur + [w])) + size * 0.16 * len(cur) > max_w:
                lines.append(cur)
                cur = []
            cur.append(w)
        lines.append(cur)
        if len(lines) <= 3 or size <= 80:
            break
        size -= 10
    lh = size * 1.08
    gap = font.getlength(" ") + size * 0.16
    span = lambda ln: sum(font.getlength(w) for w in ln) + gap * (len(ln) - 1)  # noqa: E731
    width = int(max(span(ln) for ln in lines)) + 60
    height = int(lh * len(lines)) + 60
    im = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    space = font.getlength(" ") + size * 0.16              # the outline eats into a plain space
    for shadow in (True, False):
        for i, ln in enumerate(lines):
            lw = span(ln)
            px = 30 + (0 if anchor == "l" else (width - 60 - lw) / 2)
            py = 30 + i * lh + lh / 2
            for w in ln:
                col = YELLOW_T if w.strip(".,!?") in marked else WHITE_T
                if shadow:
                    dr.text((px + 10, py + 12), w, font=font, fill=INK_T, anchor="lm", stroke_width=14,
                            stroke_fill=INK_T)
                else:
                    dr.text((px, py), w, font=font, fill=col, anchor="lm", stroke_width=12, stroke_fill=INK_T)
                px += font.getlength(w) + space
    data = bytearray(im.tobytes("raw", "BGRa"))
    surf = cairo.ImageSurface.create_for_data(data, cairo.FORMAT_ARGB32, width, height, width * 4)
    ox = x - 30 if anchor == "l" else x - width / 2
    c.set_source_surface(surf, ox, y - height / 2)
    c.paint()


def _disc(c, x, y, r, ring):
    d.circle(c, x + 14, y + 18, r)
    d.fill(c, d.NAVY, 0.35)
    d.circle(c, x, y, r)
    d.fill(c, d.WHITE)
    d.circle(c, x, y, r - 14)
    d.stroke(c, ring, 26)


def design_icon(c, text, highlight, ic, mood):
    _sunburst(c, 1350, 540, (0.16, 0.45, 0.88), (0.22, 0.53, 0.95))
    _disc(c, 1400, 560, 330, d.YELLOW)
    icon(c, ic, 1400, 560, 460, 1, -0.08)
    headline(c, text, highlight, 90, 540, 980, 150)


def design_person(c, text, highlight, ic, mood):
    _sunburst(c, 420, 700, (1.0, 0.72, 0.20), (1.0, 0.80, 0.32), spin=0.1)
    d.person(c, 430, 1260, 2.05, 0.9, mood, d.RED, raise_arm=0.0, look=0.8)
    headline(c, text, highlight, 1330, 380, 900, 140, anchor="c")
    _disc(c, 1500, 830, 190, d.RED)
    icon(c, ic, 1500, 830, 260, 1, 0.1)
    d.arrow(c, 1040, 760, 1270, 830, 1.0, d.RED, 26)


def design_dark(c, text, highlight, ic, mood):
    g = cairo.RadialGradient(960, 400, 50, 960, 400, 1100)
    g.add_color_stop_rgb(0, 0.20, 0.24, 0.48)
    g.add_color_stop_rgb(1, 0.04, 0.05, 0.12)
    c.set_source(g)
    c.paint()
    glow = cairo.RadialGradient(960, 380, 30, 960, 380, 420)
    glow.add_color_stop_rgba(0, 1.0, 0.85, 0.35, 0.55)
    glow.add_color_stop_rgba(1, 1.0, 0.85, 0.35, 0)
    c.set_source(glow)
    c.paint()
    icon(c, ic, 960, 370, 480, 1, -0.05)
    headline(c, text, highlight, 960, 860, 1750, 130, anchor="c")


DESIGNS = (("A", design_icon), ("B", design_person), ("C", design_dark))


def settings(st):
    """Text, highlight, icon and mood from story.json "thumbnail", filled in from the title and scenes."""
    t = dict(st.thumbnail or {})
    text = t.get("text") or st.title
    ic = t.get("icon")
    if not ic:
        for sc in st.scenes:
            a = sc.anim or {}
            found = a.get("icon") or next((it.get("icon") for it in a.get("items", []) if it.get("icon")), None)
            if found:
                ic = found
                break
    return {"text": text, "highlight": t.get("highlight", text.split()[-1]), "icon": ic or "question",
            "mood": t.get("mood", "surprised")}


def next_set(out_dir, title):
    pat = re.compile(rf"^{re.escape(title)} thumbnail v(\d+) [A-Z]\.jpg$")
    found = [int(m.group(1)) for f in out_dir.iterdir() if (m := pat.match(f.name))] if out_dir.exists() else []
    return max(found, default=0) + 1


def make(folder):
    """
    Writes the three thumbnail designs as "Thumbnails/<title> thumbnail vN A/B/C.jpg" (1280x720, under 2 MB).

    A new set gets the next N, so earlier sets are kept for comparison.

    Parameters:
    folder (Path): The story folder.

    Returns:
    list[Path]: The three JPGs.
    """
    folder = Path(folder)
    st = story_mod.load(folder / "story.json")
    opts = settings(st)
    out_dir = folder / "Thumbnails"
    out_dir.mkdir(exist_ok=True)
    n = next_set(out_dir, st.title)
    out = []
    for letter, fn in DESIGNS:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, d.W, d.H)
        c = cairo.Context(surf)
        fn(c, opts["text"], opts["highlight"], opts["icon"], opts["mood"])
        surf.flush()
        im = Image.frombuffer("RGBA", (d.W, d.H), bytes(surf.get_data()), "raw", "BGRA", 0, 1).convert("RGB")
        path = out_dir / f"{st.title} thumbnail v{n} {letter}.jpg"
        im.resize((OUT_W, OUT_H), Image.LANCZOS).save(path, quality=92)
        out.append(path)
    return out
