"""Channel graphics in the clean cinematic style (white text, soft shadow, gold accents) as transparent QuickTime clips."""
import re
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from . import media
from .errors import PackError

W, H = 1920, 1080
CREAM, PILL, RED = (242, 232, 213), (63, 61, 61), (181, 69, 47)
PILL_ALPHA = 242
WHITE, GOLD = (255, 255, 255), (242, 201, 78)
SHADOW_BLUR, SHADOW_ALPHA, SHADOW_OFFSET = 10, 0.75, (3, 5)
DIM_ALPHA = 90                 # how much a stat darkens the picture behind it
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


def _shadowed(im):
    """Adds a soft drop shadow under everything drawn on a transparent layer, so text reads on any picture."""
    a = im.getchannel("A").filter(ImageFilter.GaussianBlur(SHADOW_BLUR)).point(lambda v: int(v * SHADOW_ALPHA))
    shadow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    shadow.putalpha(0)
    black = Image.new("RGBA", im.size, (0, 0, 0, 255))
    shadow.paste(black, SHADOW_OFFSET, a)
    shadow.alpha_composite(im)
    return shadow


def _scrim(box, alpha=130, blur=55):
    """A soft, heavily blurred dark glow behind text (no visible edges), so gold and white read on light pictures."""
    im, d = _blank()
    x0, y0, x1, y1 = box
    d.rounded_rectangle((x0, y0, x1, y1), min(60, (y1 - y0) // 2), fill=(0, 0, 0, alpha))
    return im.filter(ImageFilter.GaussianBlur(blur))


def _on_scrim(im, box, alpha=130):
    out = _scrim(box, alpha)
    out.alpha_composite(_shadowed(im))
    return out


def _fit(fonts, weight, size, text, max_w, tracking=0):
    """The largest font up to `size` that keeps `text` within max_w pixels."""
    while size > 20 and _width(text, _font(fonts[weight], size), tracking) > max_w:
        size -= 4
    return _font(fonts[weight], size)


def _layers(label, fonts):
    """
    The graphic split into parts at full opacity: [(image, (dx, dy) entrance slide), ...].

    Part 0 appears when the graphic starts; part k appears at the k-th reveal frame (list rows, the plate's
    second line). Text is white with gold accents and a soft shadow, without boxes.
    """
    im, d = _blank()
    if label.type == "date":
        f = _font(fonts["SemiBold"], 30)
        d.rectangle((80, 70, 85, 116), fill=GOLD + (255,))
        w = _text(d, (104, 76), label.text.upper(), f, 3, fill=WHITE)
        return [(_on_scrim(im, (60, 60, 104 + w + 30, 126), 110), (-SLIDE, 0))]
    if label.type == "name":
        name_f = _fit(fonts, "ExtraBold", 78, label.text, 1100)
        sub_f = _font(fonts["SemiBold"], 26)
        top = 852 if label.sub else 890
        bottom = 966 if label.sub else 978
        d.rectangle((110, top, 116, bottom), fill=GOLD + (255,))
        _text(d, (140, top - 12), label.text, name_f, fill=WHITE)
        w = _width(label.text, name_f)
        if label.sub:
            w = max(w, _text(d, (144, top + 80), label.sub.upper(), sub_f, 2.5, fill=GOLD))
        return [(_on_scrim(im, (80, top - 20, 140 + w + 40, bottom + 20), 140), (-SLIDE, 0))]
    if label.type == "stat":
        dim, _ = _blank()
        dim.paste((0, 0, 0, DIM_ALPHA), (0, 0, W, H))
        big = _fit(fonts, "ExtraBold", 220, label.text, 1600)
        if label.kicker:
            _centred(d, 300, label.kicker.upper(), _font(fonts["SemiBold"], 34), 5, fill=GOLD)
        _centred(d, 350, label.text, big, fill=WHITE)
        if label.sub:
            _centred(d, 630, label.sub.upper(), _fit(fonts, "Bold", 44, label.sub.upper(), 1500, 3), 3, fill=GOLD)
        half = _width(label.text, big) / 2 + 40
        dim.alpha_composite(_scrim((960 - half, 290, 960 + half, 700), 90))
        dim.alpha_composite(_shadowed(im))
        return [(dim, (0, SLIDE))]
    if label.type == "list":
        title, date_f, text_f = _font(fonts["SemiBold"], 28), _font(fonts["Bold"], 32), _font(fonts["Regular"], 32)
        rows = label.items
        h = 120 + 92 * len(rows) + 30
        top = 540 - h // 2
        date_w = max([_width(str(r.get("date", "")), date_f) for r in rows] + [0])
        text_x = 1236 + (date_w + 48 if date_w else 0)
        right = max(1840, int(text_x + max(_width(r["text"], text_f) for r in rows) + 60),
                    int(1236 + _width(label.text.upper(), title, 5) + 60))
        shift = min(1200, 1840 - (right - 1200)) - 1200
        shade = _scrim((1180 + shift, top, right + shift + 20, top + h), 150)
        d.rectangle((1206 + shift, top + 30, 1211 + shift, top + h - 30), fill=GOLD + (255,))
        _text(d, (1236 + shift, top + 36), label.text.upper(), title, 5, fill=GOLD)
        shade.alpha_composite(_shadowed(im))
        parts = [(shade, (SLIDE, 0))]
        for k, r in enumerate(rows):
            row, rd = _blank()
            y = top + 117 + 92 * k
            if r.get("date"):
                _text(rd, (1236 + shift, y), str(r["date"]).upper(), date_f, fill=GOLD)
            _text(rd, (text_x + shift, y), r["text"], text_f, fill=WHITE)
            parts.append((_shadowed(row), (-SLIDE // 2, 0)))
        return parts
    if label.type == "plate":
        big = _font(fonts["ExtraBold"], 126)
        w = max(640, int(_width(label.text, big) + 180))
        x0 = 960 - w // 2
        d.rounded_rectangle((x0, 445, x0 + w, 635), 22, fill=(235, 229, 214, 255), outline=(28, 26, 23, 255), width=9)
        _centred(d, 475, label.text, big, fill=(28, 26, 23))
        parts = [(_shadowed(im), (0, SLIDE))]
        if label.reveal:
            rv, rd = _blank()
            _centred(rd, 690, label.reveal, _fit(fonts, "ExtraBold", 64, label.reveal, 1600, 1), 1, fill=GOLD)
            if label.reveal_sub:
                _centred(rd, 785, label.reveal_sub.upper(), _font(fonts["SemiBold"], 30), 4, fill=WHITE)
            rw = _width(label.reveal, _fit(fonts, "ExtraBold", 64, label.reveal, 1600, 1), 1)
            parts.append((_on_scrim(rv, (960 - rw / 2 - 40, 680, 960 + rw / 2 + 40, 830), 140), (0, SLIDE)))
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
