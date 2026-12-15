"""Flat-vector drawing kit: palette, easing, Inter text, backgrounds, a simple character, arrows and bubbles."""
import math
import random
from functools import lru_cache

import cairo
from PIL import Image, ImageDraw, ImageFont

from .. import gfx

W, H, FPS = 1920, 1080, 30

NAVY = (0.13, 0.18, 0.30)
WHITE = (1.0, 1.0, 1.0)
RED = (0.93, 0.33, 0.30)
YELLOW = (1.0, 0.78, 0.25)
BLUE = (0.25, 0.55, 0.90)
GREEN = (0.30, 0.68, 0.40)
PURPLE = (0.55, 0.42, 0.85)
ORANGE = (0.98, 0.58, 0.25)
GREY = (0.62, 0.67, 0.74)
SKIN = (0.98, 0.80, 0.66)
COLORS = {"blue": BLUE, "red": RED, "green": GREEN, "yellow": YELLOW, "purple": PURPLE, "orange": ORANGE,
          "navy": NAVY, "grey": GREY}
ACCENTS = (BLUE, RED, GREEN, YELLOW, PURPLE, ORANGE)


# ------------------------------------------------------------------ easing and colour
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def win(t, start, dur):
    """0 before `start`, rising to 1 over `dur` seconds."""
    return clamp((t - start) / dur) if dur > 0 else float(t >= start)


def pop(x):
    """Ease-out with a small overshoot, for things popping in; never exactly 0 (cairo can't scale by 0)."""
    x = clamp(x) - 1
    return max(0.001, 1 + x * x * (2.7 * x + 1.7))


def mix(a, b, k):
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))


def shade(col, k):
    return tuple(clamp(v * k) for v in col)


# ------------------------------------------------------------------ shapes
def rrect(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    c.close_path()


def poly(c, pts):
    c.move_to(*pts[0])
    for p in pts[1:]:
        c.line_to(*p)
    c.close_path()


def circle(c, x, y, r):
    c.new_sub_path()
    c.arc(x, y, r, 0, 2 * math.pi)


def fill(c, col, alpha=1.0):
    c.set_source_rgba(*col, alpha)
    c.fill()


def stroke(c, col, width, alpha=1.0):
    c.set_source_rgba(*col, alpha)
    c.set_line_width(width)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.stroke()


def flat_shadow(c, draw_path, dy=10, alpha=0.12):
    """Soft flat drop shadow: the same path, shifted down, in translucent navy."""
    c.save()
    c.translate(0, dy)
    draw_path()
    fill(c, NAVY, alpha)
    c.restore()


# ------------------------------------------------------------------ text
@lru_cache(maxsize=None)
def _fonts():
    return gfx.ensure_fonts()


@lru_cache(maxsize=None)
def _font(weight, size):
    return ImageFont.truetype(str(_fonts()[weight]), size)


@lru_cache(maxsize=4096)
def _text_surface(s, weight, size, col):
    f = _font(weight, size)
    w = int(f.getlength(s)) + 20
    h = int(size * 1.45)
    im = Image.new("RGBA", (max(w, 1), h), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, size * 0.12), s, font=f, fill=tuple(int(v * 255) for v in col))
    im = im.crop(im.getbbox() or (0, 0, 1, 1))
    data = bytearray(im.tobytes("raw", "BGRa"))
    surf = cairo.ImageSurface.create_for_data(data, cairo.FORMAT_ARGB32, im.width, im.height, im.width * 4)
    return surf, data, im.width, im.height


def text_width(s, size, weight="Bold"):
    return _font(weight, size).getlength(s)


def fit_size(s, size, max_w, weight="Bold", min_size=24):
    """Largest font size up to `size` at which `s` fits in `max_w` pixels."""
    while size > min_size and text_width(s, size, weight) > max_w:
        size -= 2
    return size


def text(c, s, x, y, size, weight="Bold", col=NAVY, alpha=1.0, anchor="c", scale=1.0, max_w=None):
    """
    Draws one line of Inter text centred on y.

    Parameters:
    anchor (str): "c" centre, "l" starts at x, "r" ends at x.
    max_w (int): Shrinks the font until the line fits this width.

    Returns:
    float: The drawn width in pixels.
    """
    if not s or alpha <= 0:
        return 0
    if max_w:
        size = fit_size(s, size, max_w, weight)
    surf, _, w, h = _text_surface(s, weight, int(size), tuple(col))
    ox = {"c": -w / 2, "l": 0, "r": -w}[anchor]
    c.save()
    c.translate(x, y)
    c.scale(scale, scale)
    c.set_source_surface(surf, ox, -h / 2)
    c.paint_with_alpha(alpha)
    c.restore()
    return w * scale


def wrap(s, size, max_w, weight="Bold"):
    """Splits `s` into lines that fit `max_w` pixels."""
    lines, cur = [], ""
    for word in s.split():
        trial = f"{cur} {word}".strip()
        if cur and text_width(trial, size, weight) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + ([cur] if cur else [])


# ------------------------------------------------------------------ backgrounds
def _clouds(c, t, n, y0, y1, seed, col=WHITE, alpha=1.0, speed=18):
    rnd = random.Random(seed)
    for _ in range(n):
        x = (rnd.uniform(0, W) + t * speed * rnd.uniform(0.6, 1.4)) % (W + 400) - 200
        y = rnd.uniform(y0, y1)
        s = rnd.uniform(0.7, 1.2)
        rrect(c, x - 110 * s, y, 220 * s, 50 * s, 25 * s)
        circle(c, x - 20 * s, y + 5 * s, 48 * s)
        circle(c, x + 40 * s, y + 15 * s, 34 * s)
        fill(c, col, alpha)


def _hills(c, t, layers, drift=1.0):
    for k, (col, base, amp) in enumerate(layers):
        off = t * (12 + 18 * k) * drift
        c.move_to(0, H)
        for x in range(0, W + 41, 40):
            c.line_to(x, base - amp * (0.5 + 0.5 * math.sin((x + off) / (300 + k * 110) + k * 1.7)))
        c.line_to(W, H)
        c.close_path()
        fill(c, col)


def _gradient(c, top, bottom, y0=0, y1=H):
    g = cairo.LinearGradient(0, y0, 0, y1)
    g.add_color_stop_rgb(0, *top)
    g.add_color_stop_rgb(1, *bottom)
    c.set_source(g)
    c.paint()


def _city(c, t, base, col, light, seed, speed=6):
    rnd = random.Random(seed)
    x = -60
    while x < W + 120:
        w, h = rnd.randint(60, 130), rnd.randint(110, 330)
        X = x - t * speed
        c.rectangle(X, base - h, w, h)
        fill(c, col)
        for wy in range(int(base - h) + 18, int(base) - 20, 32):
            c.rectangle(X + 12, wy, w - 24, 9)
            fill(c, light)
        x += w + rnd.randint(8, 26)


def background(c, t, kind="sky"):
    """
    Paints a full-frame flat background with gentle life (drifting clouds, twinkling stars).

    Parameters:
    kind (str): "sky" (sun, clouds, hills), "plain" (calm light backdrop for charts and text),
        "city" (sky with a pale skyline) or "night" (dark sky, moon, stars).
    """
    if kind == "night":
        _gradient(c, (0.07, 0.10, 0.22), (0.20, 0.22, 0.40))
        rnd = random.Random(5)
        for _ in range(90):
            x, y = rnd.uniform(0, W), rnd.uniform(0, 700)
            a = 0.35 + 0.35 * math.sin(t * rnd.uniform(1, 3) + x)
            circle(c, x, y, rnd.uniform(1.2, 3))
            fill(c, WHITE, a)
        circle(c, 1620, 190, 70)
        fill(c, (1.0, 0.95, 0.80))
        circle(c, 1650, 170, 62)
        fill(c, (0.10, 0.13, 0.27))
        _hills(c, t, [((0.16, 0.20, 0.36), 860, 70), ((0.11, 0.15, 0.28), 960, 60)])
        return
    if kind == "plain":
        _gradient(c, (0.93, 0.97, 1.0), (0.99, 0.97, 0.93))
        rnd = random.Random(3)
        for _ in range(6):
            x, y, r = rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(140, 320)
            circle(c, x + 20 * math.sin(t * 0.3 + r), y + 15 * math.cos(t * 0.25 + r), r)
            fill(c, rnd.choice(ACCENTS), 0.06)
        return
    _gradient(c, (0.55, 0.80, 0.96), (0.88, 0.96, 1.0), 0, 820)
    circle(c, 330, 250, 150)
    fill(c, YELLOW, 0.22)
    circle(c, 330, 250, 100)
    fill(c, (1.0, 0.82, 0.32))
    _clouds(c, t, 4, 110, 340, 8)
    if kind == "city":
        _city(c, t, 860, (0.80, 0.89, 0.96), (0.90, 0.95, 0.99), 9)
        _hills(c, t, [((0.48, 0.74, 0.42), 900, 40), ((0.33, 0.62, 0.32), 990, 40)], 0.5)
    else:
        _hills(c, t, [((0.55, 0.80, 0.45), 820, 70), ((0.40, 0.70, 0.35), 920, 70), ((0.28, 0.58, 0.28), 1010, 50)])


def text_color(kind):
    return WHITE if kind == "night" else NAVY


# ------------------------------------------------------------------ pieces used by several scenes
def heading(c, t, s, y=120, start=0.0):
    """A red pill with white text that pops in at `start`."""
    if not s:
        return
    k = pop(win(t, start, 0.45))
    size = fit_size(s, 56, W - 400)
    w = text_width(s, size) + 110
    c.save()
    c.translate(W / 2, y)
    c.scale(k, k)
    flat_shadow(c, lambda: rrect(c, -w / 2, -52, w, 104, 52), 8, 0.15)
    rrect(c, -w / 2, -52, w, 104, 52)
    fill(c, RED)
    text(c, s, 0, 0, size, col=WHITE)
    c.restore()


def badge(c, x, y, r, col, k=1.0):
    """White disc with a coloured ring and flat shadow, scaled by k (pop-in)."""
    c.save()
    c.translate(x, y)
    c.scale(k, k)
    circle(c, 0, 12, r)
    fill(c, NAVY, 0.12)
    circle(c, 0, 0, r)
    fill(c, WHITE)
    circle(c, 0, 0, r - 6)
    stroke(c, col, 10)
    c.restore()


def arrow(c, x0, y0, x1, y1, k, col=NAVY, width=10, alpha=1.0):
    """Arrow from (x0, y0) toward (x1, y1), drawn up to fraction k of its length."""
    if k <= 0:
        return
    x, y = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
    c.move_to(x0, y0)
    c.line_to(x, y)
    stroke(c, col, width, alpha)
    a = math.atan2(y1 - y0, x1 - x0)
    head = width * 2.6
    poly(c, [(x + math.cos(a) * head * 0.4, y + math.sin(a) * head * 0.4),
             (x - math.cos(a - 0.5) * head, y - math.sin(a - 0.5) * head),
             (x - math.cos(a + 0.5) * head, y - math.sin(a + 0.5) * head)])
    fill(c, col, alpha)


def bubble(c, x, y, w, h, tail, k=1.0):
    """Speech bubble with its top-left at (x, y); the tail points at `tail` (x, y)."""
    c.save()
    cx, cy = x + w / 2, y + h / 2
    c.translate(cx, cy)
    c.scale(k, k)
    c.translate(-cx, -cy)
    flat_shadow(c, lambda: rrect(c, x, y, w, h, 40), 8, 0.12)
    tx, ty = tail
    base = min(max(tx, x + 60), x + w - 140)
    poly(c, [(base, y + h - 30), (base + 80, y + h - 4), (tx, ty)])
    fill(c, WHITE)
    rrect(c, x, y, w, h, 40)
    fill(c, WHITE)
    c.restore()


def person(c, x, y, s=1.0, t=0.0, mood="happy", shirt=BLUE, raise_arm=0.0, look=0.0):
    """
    A friendly flat-style person standing with feet at (x, y); about 520 px tall at s=1.

    Parameters:
    mood (str): happy, sad, think, surprised or angry (sets eyes, brows and mouth).
    raise_arm (float): 0 arm down, 1 right arm raised (waving or presenting).
    look (float): -1..1, moves the pupils sideways.
    """
    bob = math.sin(t * 2.4) * 4
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    c.save()
    c.scale(1, 0.18)
    circle(c, 0, 0, 120)
    c.restore()
    fill(c, NAVY, 0.10)
    for dx in (-34, 34):                                             # legs
        rrect(c, dx - 24, -170, 48, 165, 22)
        fill(c, (0.20, 0.26, 0.42))
        rrect(c, dx - 32 + (8 if dx > 0 else -8), -26, 64, 26, 13)
        fill(c, NAVY)
    c.translate(0, bob)
    swing = 0.06 * math.sin(t * 2.4)
    for side in (-1, 1):                                             # arms
        up = raise_arm if side == 1 else 0.0
        c.save()
        c.translate(side * 112, -330)
        c.rotate(side * (0.18 + swing) - side * up * 2.5)
        rrect(c, -20, -10, 40, 170, 20)
        fill(c, shade(shirt, 0.85))
        circle(c, 0, 170, 24)
        fill(c, SKIN)
        c.restore()
    rrect(c, -100, -360, 200, 210, 60)                               # body
    fill(c, shirt)
    rrect(c, -100, -200, 200, 40, 14)
    fill(c, shade(shirt, 0.88))
    c.rectangle(-22, -380, 44, 30)                                   # neck
    fill(c, shade(SKIN, 0.92))
    c.translate(0, -470)                                             # head
    circle(c, -92, 10, 22)
    circle(c, 92, 10, 22)
    fill(c, SKIN)
    circle(c, 0, 0, 100)
    fill(c, SKIN)
    c.move_to(-104, 0)                                               # hair
    c.curve_to(-110, -120, 110, -120, 104, 0)
    c.curve_to(70, -40, 0, -60, -40, -30)
    c.curve_to(-60, -40, -90, -20, -104, 0)
    c.close_path()
    fill(c, (0.20, 0.15, 0.14))
    blink = (t % 3.3) < 0.13
    for side in (-1, 1):                                             # eyes
        ex, ey = side * 38, 10
        if mood == "happy" and not blink:
            c.arc(ex, ey + 6, 14, math.pi * 1.1, math.pi * 1.9)
            stroke(c, NAVY, 7)
        elif blink:
            c.move_to(ex - 14, ey)
            c.line_to(ex + 14, ey)
            stroke(c, NAVY, 6)
        else:
            r = 15 if mood == "surprised" else 11
            circle(c, ex + look * 6, ey, r)
            fill(c, NAVY)
            circle(c, ex + look * 6 + 4, ey - 4, 3.5)
            fill(c, WHITE)
        if mood in ("sad", "angry", "think"):
            tilt = {"sad": -0.35, "angry": 0.35, "think": 0.2 * side}[mood]
            c.save()
            c.translate(ex, ey - 32)
            c.rotate(tilt * side)
            c.move_to(-16, 0)
            c.line_to(16, 0)
            c.restore()
            stroke(c, NAVY, 6)
    for side in (-1, 1):
        circle(c, side * 60, 40, 14)
        fill(c, RED, 0.25)
    if mood == "surprised":                                          # mouth
        c.save()
        c.translate(0, 58)
        c.scale(1, 1.3)
        circle(c, 0, 0, 14)
        c.restore()
        fill(c, NAVY)
    elif mood == "sad" or mood == "angry":
        c.arc(0, 78, 24, math.pi * 1.2, math.pi * 1.8)
        stroke(c, NAVY, 7)
    elif mood == "think":
        c.move_to(-18, 58)
        c.line_to(16, 52)
        stroke(c, NAVY, 7)
    else:
        c.arc(0, 38, 28, math.pi * 0.15, math.pi * 0.85)
        stroke(c, NAVY, 7)
    c.restore()


def paper_plane(c, x, y, s, ang=0.0):
    c.save()
    c.translate(x, y)
    c.rotate(ang)
    c.scale(s, s)
    poly(c, [(70, 0), (-25, 3), (-48, 24)])
    fill(c, (0.75, 0.84, 0.95))
    poly(c, [(70, 0), (-55, -30), (-25, 3)])
    fill(c, WHITE)
    c.restore()
