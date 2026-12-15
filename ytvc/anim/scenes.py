"""Scene types for `ytvc animate`. Each is draw(c, t, dur, spec, reveals): t seconds into a scene of `dur` seconds;
reveals[i] is when part i (see spec.parts) appears, timed to the voice."""
import math
import random

from . import draw as d
from .icons import icon

DEFAULT_BG = {"title": "sky", "person": "sky", "place": "city"}


def bg_kind(spec):
    return spec.get("bg", DEFAULT_BG.get(spec["type"], "plain"))


def _frame(c, t, spec):
    kind = bg_kind(spec)
    if not spec.get("_no_bg"):                 # portrait Shorts paint their own, taller background
        d.background(c, t, kind)
    d.heading(c, t, spec.get("title", ""), start=0.1)
    return kind


def _shown(t, at, dur=0.45):
    return d.pop(d.win(t, at, dur)) if t >= at else 0.0


def _fmt(v, decimals=None):
    if decimals is None:
        decimals = 0 if float(v).is_integer() else 1
    return f"{v:,.{decimals}f}"


def _row(n, width=1500, max_gap=420):
    gap = min(max_gap, width / max(n, 1))
    return [d.W / 2 + (i - (n - 1) / 2) * gap for i in range(n)], gap


def fit_lines(s, size, max_w, lines):
    """The largest font size (down to 24) at which `s` wraps into at most `lines` lines; never drops words."""
    wrapped = d.wrap(s, size, max_w)
    while len(wrapped) > lines and size > 24:
        size -= 2
        wrapped = d.wrap(s, size, max_w)
    return size, wrapped


def _label(c, s, x, y, max_w, alpha, col=d.NAVY, size=46, lines=2):
    size, wrapped = fit_lines(s, size, max_w, lines)
    for i, line in enumerate(wrapped):
        d.text(c, line, x, y + i * size * 1.2, size, col=col, alpha=alpha, max_w=max_w)


# ------------------------------------------------------------------ title
def title(c, t, dur, spec, reveals):
    _frame(c, t, spec)
    k = d.pop(d.win(t, 0.15, 0.55))
    lines = d.wrap(spec["text"], 104, 1300, "ExtraBold")[:3]
    size = 104 if len(lines) < 3 else 86
    h = len(lines) * size * 1.2 + 120
    w = max(d.text_width(ln, size, "ExtraBold") for ln in lines) + 160
    c.save()
    c.translate(d.W / 2, 470)
    c.scale(k, k)
    d.flat_shadow(c, lambda: d.rrect(c, -w / 2, -h / 2, w, h, 44), 14, 0.15)
    d.rrect(c, -w / 2, -h / 2, w, h, 44)
    d.fill(c, d.WHITE)
    for i, line in enumerate(lines):
        d.text(c, line, 0, -h / 2 + 60 + size * 0.6 + i * size * 1.2, size, "ExtraBold")
    c.restore()
    if spec.get("sub"):
        c.save()
        c.translate(0, 470 + h / 2 + 30)
        d.heading(c, t, spec["sub"], y=0, start=0.6)
        c.restore()
    x = -200 + (d.W + 400) * (t / max(dur, 3))
    d.paper_plane(c, x, 210 + 30 * math.sin(t * 1.8), 1.3, -0.12 * math.cos(t * 1.8))


# ------------------------------------------------------------------ icons
def icons(c, t, dur, spec, reveals):
    kind = _frame(c, t, spec)
    items = spec["items"]
    xs, gap = _row(len(items))
    r = min(140, gap * 0.36)
    for i, (it, x) in enumerate(zip(items, xs)):
        k = _shown(t, reveals[i])
        if k <= 0:
            continue
        y = 540 + 8 * math.sin(t * 2 + i)
        d.badge(c, x, y, r, d.ACCENTS[i % len(d.ACCENTS)], k)
        icon(c, it["icon"], x, y, r * 1.25, k, 0.05 * math.sin(t * 2.5 + i))
        _label(c, it.get("label", ""), x, y + r + 70, gap - 40, d.win(t, reveals[i] + 0.15, 0.3), d.text_color(kind))


# ------------------------------------------------------------------ flow
def flow(c, t, dur, spec, reveals):
    kind = _frame(c, t, spec)
    items = spec["items"]
    xs, gap = _row(len(items), 1560, 440)
    r = min(115, gap * 0.3)
    y = 540
    for i in range(len(items) - 1):                                  # arrows grow as the next step appears
        k = d.smooth(d.win(t, reveals[i + 1] - 0.15, 0.4))
        d.arrow(c, xs[i] + r + 18, y, xs[i + 1] - r - 22, y, k, d.NAVY if kind != "night" else d.WHITE, 10)
    for i, (it, x) in enumerate(zip(items, xs)):
        k = _shown(t, reveals[i])
        if k <= 0:
            continue
        d.badge(c, x, y, r, d.ACCENTS[i % len(d.ACCENTS)], k)
        icon(c, it["icon"], x, y, r * 1.25, k)
        _label(c, it.get("label", ""), x, y + r + 66, gap - 50, d.win(t, reveals[i] + 0.15, 0.3), d.text_color(kind))
    done = reveals[-1] + 0.6
    if t > done and len(items) > 1:                                  # a coin travels along the chain
        u = ((t - done) / 1.6) % 1.0
        seg = u * (len(items) - 1)
        i = min(int(seg), len(items) - 2)
        f = d.smooth(seg - i)
        cx = xs[i] + (xs[i + 1] - xs[i]) * f
        icon(c, "coin", cx, y - r - 55 - 30 * math.sin(f * math.pi), 70)


# ------------------------------------------------------------------ compare
def compare(c, t, dur, spec, reveals):
    kind = _frame(c, t, spec)
    for i, (side, x, col) in enumerate(((spec["left"], 520, d.BLUE), (spec["right"], 1400, d.RED))):
        k = d.smooth(d.win(t, reveals[i], 0.5))
        if k <= 0:
            continue
        dx = (1 - k) * (-500 if i == 0 else 500)
        w, h, top = 620, 640, 250
        c.save()
        c.translate(dx, 0)
        d.flat_shadow(c, lambda: d.rrect(c, x - w / 2, top, w, h, 40), 12, 0.13)
        d.rrect(c, x - w / 2, top, w, h, 40)
        d.fill(c, d.WHITE)
        d.rrect(c, x - w / 2, top, w, 26, 13)
        d.fill(c, col)
        if side.get("icon"):
            icon(c, side["icon"], x, top + 200, 230, 1 + 0.03 * math.sin(t * 3 + i))
        d.text(c, side["label"], x, top + 390, 54, max_w=w - 70)
        if side.get("value") is not None:
            d.text(c, str(side["value"]), x, top + 500, 86, "ExtraBold", col, max_w=w - 70)
        c.restore()
    k = _shown(t, reveals[1] + 0.2)
    if k > 0:
        c.save()
        c.translate(d.W / 2, 570)
        c.scale(k, k)
        d.circle(c, 0, 0, 72)
        d.fill(c, d.NAVY if kind != "night" else d.YELLOW)
        d.text(c, "VS", 0, 2, 58, "ExtraBold", d.WHITE if kind != "night" else d.NAVY)
        c.restore()


# ------------------------------------------------------------------ bars
def bars(c, t, dur, spec, reveals):
    kind = _frame(c, t, spec)
    ink = d.text_color(kind)
    items = spec["items"]
    top_v = max(abs(it["value"]) for it in items) or 1
    decimals = 0 if all(float(it["value"]).is_integer() for it in items) else 1
    left, right, base, tall = 300, 1620, 900, 560
    c.move_to(left - 40, base)
    c.line_to(right + 40, base)
    d.stroke(c, ink, 6)
    slot = (right - left) / len(items)
    bw = min(220, slot * 0.6)
    for i, it in enumerate(items):
        g = d.smooth(d.win(t, reveals[i], 0.9))
        if t < reveals[i]:
            continue
        x = left + slot * (i + 0.5)
        h = tall * abs(it["value"]) / top_v * g
        col = d.COLORS.get(it.get("color"), d.ACCENTS[i % len(d.ACCENTS)])
        d.rrect(c, x - bw / 2, base - h, bw, h + 14, 16)
        d.fill(c, col)
        c.rectangle(x - bw / 2, base - 2, bw, 16)
        d.fill(c, col)
        val = f"{spec.get('prefix', '')}{_fmt(it['value'] * g, decimals)}{spec.get('suffix', '')}"
        d.text(c, val, x, base - h - 46, 52, "ExtraBold", ink, max_w=slot - 10)
        _label(c, it["label"], x, base + 56, slot - 20, d.win(t, reveals[i], 0.3), ink, 40)


# ------------------------------------------------------------------ counter
def counter(c, t, dur, spec, reveals):
    kind = _frame(c, t, spec)
    ink = d.text_color(kind)
    start, end = spec.get("from", 0), spec["value"]
    run = min(2.5, max(0.8, dur * 0.55))
    g = 1 - (1 - d.clamp((t - 0.3) / run)) ** 3
    v = start + (end - start) * g
    decimals = spec.get("decimals", 0 if float(end).is_integer() and float(start).is_integer() else 1)
    if spec.get("icon"):
        rnd = random.Random(4)
        for _ in range(10):                                          # faint copies drifting up
            x = rnd.uniform(100, d.W - 100)
            y = (rnd.uniform(0, d.H) - t * rnd.uniform(30, 70)) % (d.H + 200) - 100
            c.save()
            c.push_group()
            icon(c, spec["icon"], x, y, rnd.uniform(60, 110), 1, 0.3 * math.sin(t + x))
            c.pop_group_to_source()
            c.paint_with_alpha(0.18)
            c.restore()
        icon(c, spec["icon"], d.W / 2, 330, 220, _shown(t, 0.1))
    pulse = 1 + (0.04 * math.sin((t - 0.3 - run) * 5) if t > 0.3 + run else 0)
    s = f"{spec.get('prefix', '')}{_fmt(v, decimals)}{spec.get('suffix', '')}"
    y = 600 if spec.get("icon") else 500
    d.text(c, s, d.W / 2, y, 190, "ExtraBold", ink, scale=pulse, max_w=d.W - 200)
    if spec.get("label"):
        _label(c, spec["label"], d.W / 2, y + 160, 1400, d.win(t, 0.5, 0.4), ink, 56)


# ------------------------------------------------------------------ person
def person(c, t, dur, spec, reveals):
    _frame(c, t, spec)
    mood = spec.get("mood", "happy")
    say, ic = spec.get("say", ""), spec.get("icon")
    at = reveals[0] if reveals else 0.4
    wave = d.smooth(d.win(t, 0.2, 0.4)) * (1 - d.smooth(d.win(t, 1.6, 0.4))) if mood == "happy" else 0.0
    d.person(c, 560, 1010, 1.35, t, mood, d.BLUE, raise_arm=wave * (0.85 + 0.15 * math.sin(t * 9)), look=0.6)
    if not say and not ic:
        return
    k = d.pop(d.win(t, at, 0.4)) if t >= at else 0.0
    if k <= 0:
        return
    if say:
        icon_w = 200 if ic else 0
        lines = d.wrap(say, 58, 900 - icon_w)[:4]
        w = max(d.text_width(ln, 58) for ln in lines) + 110 + icon_w
        h = max(len(lines) * 72 + 90, 260 if ic else 0)
        x, y = min(860, d.W - 60 - w), 300 - h / 2 + 60
        d.bubble(c, x, y, w, h, (800, 470), k)
        c.save()
        c.translate(x + w / 2, y + h / 2)
        c.scale(k, k)
        c.translate(-(x + w / 2), -(y + h / 2))
        if ic:
            icon(c, ic, x + 60 + icon_w / 2 - 20, y + h / 2, 170)
        for i, line in enumerate(lines):
            d.text(c, line, x + 55 + icon_w, y + h / 2 + (i - (len(lines) - 1) / 2) * 72, 58, anchor="l")
        c.restore()
    else:
        for j, (bx, by, r) in enumerate(((800, 420, 16), (850, 370, 26))):
            d.circle(c, bx, by, r * k)
            d.fill(c, d.WHITE)
        c.save()
        c.translate(1050, 270)
        c.scale(k, k)
        d.circle(c, 0, 0, 160)
        d.fill(c, d.WHITE)
        icon(c, ic, 0, 0, 200, 1, 0.06 * math.sin(t * 2.5))
        c.restore()


# ------------------------------------------------------------------ pie
def pie(c, t, dur, spec, reveals):
    kind = _frame(c, t, spec)
    ink = d.text_color(kind)
    items = spec["items"]
    total = sum(max(0, it["value"]) for it in items) or 1
    cx, cy, r = 640, 590, 300
    d.circle(c, cx, cy + 14, r)
    d.fill(c, d.NAVY, 0.10)
    a = -math.pi / 2
    for i, it in enumerate(items):
        span = 2 * math.pi * max(0, it["value"]) / total
        g = d.smooth(d.win(t, reveals[i], 0.7))
        col = d.COLORS.get(it.get("color"), d.ACCENTS[i % len(d.ACCENTS)])
        if g > 0:
            c.move_to(cx, cy)
            c.arc(cx, cy, r, a, a + span * g)
            c.close_path()
            d.fill(c, col)
            ly = 330 + i * 100
            al = d.win(t, reveals[i], 0.3)
            d.rrect(c, 1100, ly - 24, 48, 48, 10)
            d.fill(c, col, al)
            pct = f"{100 * it['value'] / total:.0f}%"
            d.text(c, pct, 1180, ly, 52, "ExtraBold", ink, al, anchor="l")
            d.text(c, it["label"], 1350, ly, 44, "SemiBold", ink, al, anchor="l", max_w=520)
        a += span
    d.circle(c, cx, cy, r * 0.45)
    d.fill(c, (0.96, 0.97, 0.99) if kind != "night" else (0.12, 0.15, 0.30))


# ------------------------------------------------------------------ timeline
def timeline(c, t, dur, spec, reveals):
    kind = _frame(c, t, spec)
    ink = d.text_color(kind)
    items = spec["items"]
    xs, gap = _row(len(items), 1500, 400)
    y = 600
    shown = [x for x, at in zip(xs, reveals) if t >= at]
    if shown:
        k = d.smooth(d.win(t, reveals[len(shown) - 1] - 0.1, 0.4))
        prev = xs[len(shown) - 2] if len(shown) > 1 else xs[0] - 80
        reach = prev + (shown[-1] - prev) * k
        c.move_to(xs[0] - 80, y)
        c.line_to(reach, y)
        d.stroke(c, ink, 8)
    for i, (it, x) in enumerate(zip(items, xs)):
        k = _shown(t, reveals[i] + 0.2)
        if k <= 0:
            continue
        col = d.ACCENTS[i % len(d.ACCENTS)]
        d.circle(c, x, y, 26 * k)
        d.fill(c, col)
        d.circle(c, x, y, 11 * k)
        d.fill(c, d.WHITE)
        al = d.win(t, reveals[i] + 0.25, 0.3)
        if it.get("icon"):
            icon(c, it["icon"], x, 330, 150, k)
        if it.get("date"):
            d.text(c, str(it["date"]), x, 500, 58, "ExtraBold", col, al, max_w=gap - 30)
        _label(c, it["label"], x, 690, gap - 40, al, ink, 40, 3)


# ------------------------------------------------------------------ place
def place(c, t, dur, spec, reveals):
    _frame(c, t, spec)
    c.save()
    c.translate(d.W / 2, 1000)
    c.scale(1, 0.12)
    d.circle(c, 0, 0, 330)
    c.restore()
    d.fill(c, d.NAVY, 0.12)
    k = d.pop(d.win(t, 0.1, 0.6))
    icon(c, spec["icon"], d.W / 2, 1000 - 300 * k, 600, k)
    for i, (shirt, speed, scale_) in enumerate(((d.GREEN, 150, 0.42), (d.ORANGE, -110, 0.38), (d.PURPLE, 90, 0.36))):
        span = d.W + 400
        x = ((i * 700 + t * speed) % span) - 200
        c.save()
        if speed < 0:
            c.translate(2 * x, 0)
            c.scale(-1, 1)
        d.person(c, x, 1050 - i * 6, scale_, t * 3 + i, "happy", shirt)
        c.restore()


SCENES = {"title": title, "icons": icons, "flow": flow, "compare": compare, "bars": bars, "counter": counter,
          "person": person, "pie": pie, "timeline": timeline, "place": place}
