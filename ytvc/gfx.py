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
PREFIX = {"date": "D", "name": "N", "stat": "K"}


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


def _card(label, fonts):
    """The finished graphic at full opacity, plus the slide direction (dx, dy) for the entrance."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if label.type == "date":
        f = _font(fonts["SemiBold"], 28)
        text = label.text.upper()
        w = _width(text, f, 2.8)
        d.rounded_rectangle((70, 66, 70 + 32 + w + 36, 128), 10, fill=PILL + (PILL_ALPHA,))
        d.rectangle((70, 66, 76, 128), fill=RED + (255,))
        _text(d, (102, 82), text, f, 2.8)
        return im, (-SLIDE, 0)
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
        return im, (-SLIDE, 0)
    if label.type == "stat":
        big, small = _font(fonts["ExtraBold"], 150), _font(fonts["SemiBold"], 34)
        d.rounded_rectangle((310, 290, 1610, 710), 18, fill=PILL + (PILL_ALPHA,))
        bw = _width(label.text, big)
        _text(d, (960 - bw / 2, 395), label.text, big)
        d.rectangle((830, 582, 1090, 588), fill=RED + (255,))
        if label.sub:
            sub = label.sub.upper()
            _text(d, (960 - _width(sub, small, 4) / 2, 614), sub, small, 4)
        return im, (0, SLIDE)
    raise PackError(f"Unknown label type: {label.type}")


@lru_cache(maxsize=32)
def _card_cached(type_, text, sub, fonts_key):
    from types import SimpleNamespace
    return _card(SimpleNamespace(type=type_, text=text, sub=sub), dict(fonts_key))


def _ease(t):
    return 1 - (1 - t) ** 3


def render_frame(label, frame, total, fonts):
    """One RGBA frame of a graphic: eases in over 10 frames, holds, fades out over the last 10."""
    card, (dx, dy) = _card_cached(label.type, label.text, label.sub or "", tuple(sorted(fonts.items())))
    k_in = _ease(min(1, (frame + 1) / IN_FRAMES))
    k_out = min(1, (total - frame) / OUT_FRAMES)
    alpha = min(k_in, k_out)
    off = (round(dx * (1 - k_in)), round(dy * (1 - k_in)))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    layer = card if alpha >= 1 else card.copy()
    if alpha < 1:
        layer.putalpha(layer.getchannel("A").point(lambda a: int(a * alpha)))
    # slide: a negative offset crops the layer's left/top edge instead of placing it off-canvas
    out.alpha_composite(layer, dest=(max(off[0], 0), max(off[1], 0)), source=(max(-off[0], 0), max(-off[1], 0)))
    return out


def file_name(label, index):
    text = label.text if label.type != "stat" else f"{label.text} {label.sub}"
    clean = re.sub(r"[/:\\]", "-", text.replace("&", "and"))
    clean = re.sub(r"\s+", " ", clean).strip()
    return f"GFX {PREFIX[label.type]}{index:02d} - {clean}.mov"


def render(label, out_mov, frames, fonts):
    """
    Writes one graphic as a QuickTime Animation (qtrle, argb) clip, the transparent format Premiere imports.

    Parameters:
    label (Label): A date/name/stat label from story.json.
    out_mov (Path): The .mov to write (must not exist yet).
    frames (int): Clip length in frames.
    fonts (dict): Font paths from ensure_fonts().
    """
    media.need("ffmpeg")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", "30",
           "-i", "-", "-c:v", "qtrle", "-pix_fmt", "argb", str(out_mov)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    for f in range(frames):
        p.stdin.write(render_frame(label, f, frames, fonts).tobytes())
    p.stdin.close()
    if p.wait():
        raise PackError(f"ffmpeg could not write {Path(out_mov).name}: {p.stderr.read().decode()[-200:]}")
