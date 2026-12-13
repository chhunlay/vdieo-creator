"""Channel-style graphics (date pills, name cards, stat cards) rendered as transparent QuickTime clips."""
import re
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import media
from .errors import PackError

W, H = 1920, 1080
CREAM, PILL, RED = (242, 232, 213), (63, 61, 61), (181, 69, 47)
PILL_ALPHA = 242
IN_FRAMES, OUT_FRAMES, SLIDE = 10, 10, 24
FONTS_DIR = Path(__file__).resolve().parent.parent / "fonts"
INTER_URL = "https://github.com/rsms/inter/releases/download/v4.0/Inter-4.0.zip"
WEIGHTS = ("Regular", "SemiBold", "Bold", "ExtraBold")
PREFIX = {"date": "D", "name": "N", "stat": "K", "list": "K", "plate": "K", "end": "99"}


def ensure_fonts(folder=FONTS_DIR):
    """Download Inter once into fonts/ (gitignored); returns {weight: path}."""
    folder = Path(folder)
    paths = {w: folder / f"Inter-{w}.ttf" for w in WEIGHTS}
    if all(p.exists() for p in paths.values()):
        return paths
    folder.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            z = Path(tmp) / "inter.zip"
            urllib.request.urlretrieve(INTER_URL, z)
            with zipfile.ZipFile(z) as zf:
                for w in WEIGHTS:
                    with zf.open(f"extras/ttf/Inter-{w}.ttf") as src, open(paths[w], "wb") as dst:
                        shutil.copyfileobj(src, dst)
    except OSError as e:
        raise PackError(f"Could not download the Inter font ({e}); put Inter-*.ttf in {folder}.") from None
    return paths


@lru_cache(maxsize=None)
def _font(path, size):
    return ImageFont.truetype(str(path), size)


def _text(draw, xy, text, font, tracking=0, fill=CREAM):
    """Draw text with letter spacing; returns its width."""
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += font.getlength(ch) + tracking
    return x - xy[0] - (tracking if text else 0)


def _width(text, font, tracking=0):
    return sum(font.getlength(c) for c in text) + tracking * max(len(text) - 1, 0)


def _blank():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def _centred(d, y, text, font, tracking=0, fill=CREAM, cx=960):
    _text(d, (cx - _width(text, font, tracking) / 2, y), text, font, tracking, fill)


def _layers(label, fonts):
    """
    The graphic split into parts at full opacity: [(image, (dx, dy) entrance slide), ...].

    Part 0 appears when the graphic starts; part k appears at the k-th reveal frame (list rows, the plate's
    second line).
    """
    im, d = _blank()
    if label.type == "date":
        f = _font(fonts["SemiBold"], 28)
        text = label.text.upper()
        w = _width(text, f, 2.8)
        d.rounded_rectangle((70, 66, 70 + 32 + w + 36, 128), 10, fill=PILL + (PILL_ALPHA,))
        d.rectangle((70, 66, 76, 128), fill=RED + (255,))
        _text(d, (102, 82), text, f, 2.8)
        return [(im, (-SLIDE, 0))]
    if label.type == "name":
        f1, f2 = _font(fonts["Bold"], 39), _font(fonts["Regular"], 26)
        name = label.text.upper()
        w = max(_width(name, f1, 0.8), _width(label.sub, f2))
        top = 906 if label.sub else 938
        d.rounded_rectangle((70, top, 70 + 33 + w + 40, 1010), 10, fill=PILL + (PILL_ALPHA,))
        d.rectangle((70, top, 77, 1010), fill=RED + (255,))
        _text(d, (103, top + 18), name, f1, 0.8)
        if label.sub:
            _text(d, (103, top + 66), label.sub, f2)
        return [(im, (-SLIDE, 0))]
    if label.type == "stat":
        big, small = _font(fonts["ExtraBold"], 150), _font(fonts["SemiBold"], 34)
        d.rounded_rectangle((310, 290, 1610, 710), 18, fill=PILL + (PILL_ALPHA,))
        if label.kicker:
            _centred(d, 338, label.kicker.upper(), _font(fonts["SemiBold"], 32), 4)
        _centred(d, 395, label.text, big)
        d.rectangle((830, 582, 1090, 588), fill=RED + (255,))
        if label.sub:
            _centred(d, 614, label.sub.upper(), small, 4)
        return [(im, (0, SLIDE))]
    if label.type == "list":
        title, date_f, text_f = _font(fonts["SemiBold"], 26), _font(fonts["Bold"], 31), _font(fonts["Regular"], 31)
        rows = label.items
        h = 120 + 92 * len(rows) + 30
        top = 540 - h // 2
        date_w = max([_width(str(r.get("date", "")), date_f) for r in rows] + [0])
        text_x = 1236 + (date_w + 48 if date_w else 0)
        right = max(1840, int(text_x + max(_width(r["text"], text_f) for r in rows) + 60))
        left = min(1200, 1840 - (right - 1200))
        shift = left - 1200
        d.rounded_rectangle((left, top, left + (right - 1200), top + h), 18, fill=PILL + (PILL_ALPHA,))
        d.rectangle((left, top, left + 7, top + h), fill=RED + (255,))
        _text(d, (1236 + shift, top + 36), label.text.upper(), title, 5)
        parts = [(im, (SLIDE, 0))]
        for k, r in enumerate(rows):
            row, rd = _blank()
            y = top + 117 + 92 * k
            if r.get("date"):
                _text(rd, (1236 + shift, y), str(r["date"]).upper(), date_f, fill=RED)
            _text(rd, (text_x + shift, y), r["text"], text_f)
            parts.append((row, (-SLIDE // 2, 0)))
        return parts
    if label.type == "plate":
        big = _font(fonts["ExtraBold"], 126)
        w = max(640, int(_width(label.text, big) + 180))
        x0 = 960 - w // 2
        d.rounded_rectangle((x0, 445, x0 + w, 635), 22, fill=(235, 229, 214, 255), outline=(28, 26, 23, 255), width=9)
        _centred(d, 475, label.text, big, fill=(28, 26, 23))
        parts = [(im, (0, SLIDE))]
        if label.reveal:
            rv, rd = _blank()
            f, small = _font(fonts["Bold"], 54), _font(fonts["SemiBold"], 28)
            rw = max(w + 10, int(_width(label.reveal, f, 1) + 70))
            rd.rounded_rectangle((960 - rw // 2, 695, 960 + rw // 2, 779), 12, fill=PILL + (PILL_ALPHA,))
            _centred(rd, 705, label.reveal, f, 1, fill=RED)
            if label.reveal_sub:
                _centred(rd, 790, label.reveal_sub.upper(), small, 5, fill=CREAM)
            parts.append((rv, (0, SLIDE)))
        return parts
    if label.type == "end":
        d.rectangle((0, 0, W, H), fill=(0, 0, 0, 150))
        _centred(d, 172, label.text.upper(), _font(fonts["Bold"], 66), 6)
        d.rectangle((900, 272, 1020, 278), fill=RED + (255,))
        _text(d, (171, 332), (label.sub or "WATCH NEXT").upper(), _font(fonts["SemiBold"], 30), 4)
        d.rounded_rectangle((171, 381, 969, 829), 12, fill=(64, 64, 64, 255), outline=CREAM + (255,), width=3)
        d.ellipse((1290, 400, 1610, 720), fill=(64, 64, 64, 255), outline=CREAM + (255,), width=3)
        d.rounded_rectangle((1302, 770, 1598, 850), 14, fill=RED + (255,))
        _centred(d, 790, "SUBSCRIBE", _font(fonts["Bold"], 34), 3, cx=1450)
        return [(im, (0, 0))]
    raise PackError(f"Unknown label type: {label.type}")


_CACHE = {}


def _layers_cached(label, fonts):
    key = (label.type, label.text, label.sub, getattr(label, "kicker", ""), repr(getattr(label, "items", [])),
           getattr(label, "reveal", ""), getattr(label, "reveal_sub", ""), tuple(sorted(fonts.items())))
    if key not in _CACHE:
        _CACHE.clear()          # one graphic at a time is rendered; keep memory small
        _CACHE[key] = _layers(label, fonts)
    return _CACHE[key]


def _ease(t):
    return 1 - (1 - t) ** 3


def frame_state(n_parts, frame, total, reveals=()):
    """Per part (alpha, entrance progress) at this frame; parts not shown yet get alpha 0."""
    starts = [0] + list(reveals)[: n_parts - 1]
    k_out = min(1, (total - frame) / OUT_FRAMES)
    state = []
    for s in starts:
        if frame < s:
            state.append((0.0, 0.0))
            continue
        k_in = _ease(min(1, (frame - s + 1) / IN_FRAMES))
        state.append((round(min(k_in, k_out), 3), round(k_in, 3)))
    return tuple(state)


def compose(parts, state):
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for (layer, (dx, dy)), (alpha, k_in) in zip(parts, state):
        if alpha <= 0:
            continue
        if alpha < 1:
            layer = layer.copy()
            layer.putalpha(layer.getchannel("A").point(lambda a: int(a * alpha)))
        off = (round(dx * (1 - k_in)), round(dy * (1 - k_in)))
        # slide: a negative offset crops the layer's left/top edge instead of placing it off-canvas
        out.alpha_composite(layer, dest=(max(off[0], 0), max(off[1], 0)),
                            source=(max(-off[0], 0), max(-off[1], 0)))
    return out


def render_frame(label, frame, total, fonts, reveals=()):
    """One RGBA frame: each part eases in over 10 frames from its start, everything fades out over the last 10."""
    parts = _layers_cached(label, fonts)
    return compose(parts, frame_state(len(parts), frame, total, reveals))


def file_name(label, index):
    if label.type == "end":
        return "GFX 99 - End Screen.mov"
    text = f"{label.text} {label.sub}" if label.type == "stat" else label.text
    clean = re.sub(r"[/:\\]", "-", text.replace("&", "and"))
    clean = re.sub(r"\s+", " ", clean).strip()
    return f"GFX {PREFIX[label.type]}{index:02d} - {clean}.mov"


def render(label, out_mov, frames, fonts, reveals=()):
    """
    Writes one graphic as a QuickTime Animation (qtrle, argb) clip, the transparent format Premiere imports.

    Parameters:
    label (Label): A label from story.json (date, name, stat, list, plate, end).
    out_mov (Path): The .mov to write (must not exist yet).
    frames (int): Clip length in frames.
    fonts (dict): Font paths from ensure_fonts().
    reveals (list[int]): Frames where the later parts (list rows, plate reveal) appear.
    """
    media.need("ffmpeg")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", "30",
           "-i", "-", "-c:v", "qtrle", "-pix_fmt", "argb", str(out_mov)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    parts = _layers_cached(label, fonts)
    last_state, last_bytes = None, None
    for f in range(frames):
        state = frame_state(len(parts), f, frames, reveals)
        if state != last_state:     # most frames are a still hold: reuse the bytes
            last_state, last_bytes = state, compose(parts, state).tobytes()
        p.stdin.write(last_bytes)
    p.stdin.close()
    if p.wait():
        raise PackError(f"ffmpeg could not write {Path(out_mov).name}: {p.stderr.read().decode()[-200:]}")


def placeholder(number, text, out, fonts):
    """
    A stand-in picture for a scene that has no picture or animation yet: its number and what it must show.

    Parameters:
    number (int): The scene number.
    text (str): The words spoken over the scene.
    out (Path): The JPG to write.
    fonts (dict): From ensure_fonts().
    """
    import textwrap
    im = Image.new("RGB", (W, H), (34, 32, 31))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 14), fill=RED)
    _centred(d, 300, f"SCENE {number}", _font(fonts["Bold"], 96), tracking=6)
    d.rectangle((900, 430, 1020, 436), fill=RED)
    body = _font(fonts["Regular"], 40)
    lines = textwrap.wrap(text, 62)[:5]
    for i, line in enumerate(lines):
        _centred(d, 490 + i * 58, line, body)
    _centred(d, 900, "PLACEHOLDER  ·  PICTURE OR ANIMATION NOT MADE YET", _font(fonts["SemiBold"], 24),
             tracking=3, fill=(150, 140, 125))
    im.save(out, quality=92)
