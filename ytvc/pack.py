"""`ytvc check`: copy a story pack into "Pack Media/" with clean names and files Premiere imports."""
import re
import shutil
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import media
from .errors import PackError

PACK = "Pack Media"
REFERENCE_WORDS = ("reference", "sheet", "cover")


def scene_number(name):
    m = re.match(r"scene[\s_-]*0*(\d+)", Path(name).name, re.I)
    return int(m.group(1)) if m else None


VOICE_EXT = (".mp3", ".wav", ".m4a", ".aif", ".aiff")


def voice_take(name, n):
    """Take number of a chapter voiceover file: "Chapter 1.wav" is take 1, "Chapter 1 - take 3.wav" take 3."""
    m = re.fullmatch(rf"Chapter {n}(?: - take (\d+))?(\.\w+)", name)
    if not m or m.group(2).lower() not in VOICE_EXT:
        return None
    return int(m.group(1) or 1)


def voice_file(pack_dir, n):
    """
    The newest voiceover of chapter n in Pack Media, or None.

    A re-made voice never replaces a file Premiere may have imported: it is saved as the next take, and the
    build uses the newest one.

    Parameters:
    pack_dir (Path): The "Pack Media" folder.
    n (int): The chapter number.

    Returns:
    Path | None: The newest take.
    """
    takes = [(voice_take(f.name, n), f) for f in Path(pack_dir).glob(f"Chapter {n}*")]
    takes = [t for t in takes if t[0]]
    return max(takes)[1] if takes else None


def chapter_number(name):
    m = re.match(r"chapter\s*0*(\d+)\.(mp3|wav|m4a)$", Path(name).name, re.I)
    return int(m.group(1)) if m else None


def is_reference(name):
    low = Path(name).name.lower()
    return scene_number(low) is None and any(w in low for w in REFERENCE_WORDS)


def safe_name(name):
    return re.sub(r"\s*&\s*", " and ", name)


def majority_size(sizes):
    return Counter(sizes).most_common(1)[0][0]


def scene_files(folder):
    """Map scene number -> original file in the story folder (pictures and mp4s, references skipped)."""
    found = {}
    for f in sorted(Path(folder).iterdir()):
        n = scene_number(f.name)
        if n is None or f.suffix.lower() not in media.STILL_EXT | {".mp4", ".mov"}:
            continue
        if n in found:
            raise PackError(f"Two files for scene {n}: {found[n].name} and {f.name}")
        found[n] = f
    return found


def _fix_video(src, dst):
    """Re-encode to what Premiere's XML import accepts: H.264 level 4.0, 30 fps, with an audio track."""
    info = media.probe(src)
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src)]
    if not info["has_audio"]:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest", "-map", "0:v", "-map", "1:a"]
    cmd += ["-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-r", "30", "-pix_fmt", "yuv420p",
            "-crf", "18", "-c:a", "aac", "-ar", "48000", "-ac", "2", str(dst)]
    media.run(cmd)


def contact_sheet(pictures, out, cols=8, thumb=(240, 135)):
    """Numbered grid of every scene so a person (or Claude) can spot bad pictures at a glance."""
    rows = (len(pictures) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * thumb[0], rows * (thumb[1] + 22)), "#222")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=16)
    for i, (n, path) in enumerate(pictures):
        x, y = (i % cols) * thumb[0], (i // cols) * (thumb[1] + 22)
        if path.suffix.lower() in media.STILL_EXT:
            with Image.open(path) as im:
                im = im.convert("RGB")
                im.thumbnail(thumb)
        else:
            frame = out.parent / f".frame-{n}.jpg"
            media.run(["ffmpeg", "-v", "error", "-y", "-ss", "1", "-i", str(path), "-frames:v", "1", str(frame)])
            with Image.open(frame) as im:
                im = im.convert("RGB")
                im.thumbnail(thumb)
            frame.unlink()
        sheet.paste(im, (x, y + 22))
        draw.text((x + 4, y + 3), f"{n}" + (" (video)" if path.suffix.lower() not in media.STILL_EXT else ""),
                  fill="#F2E8D5", font=font)
    sheet.save(out, quality=88)


def check(folder):
    """
    Copies the pack into "Pack Media/" with clean names and fixes what makes Premiere import an empty project.

    The originals are never changed. Pictures are resized to the size most scenes have, videos are re-encoded
    with an audio track, and a contact sheet is written for the visual check.

    Parameters:
    folder (Path): The story folder the editor saved the pack in.

    Returns:
    list[str]: Plain-language warnings for the editor.
    """
    folder = Path(folder)
    out = folder / PACK
    out.mkdir(exist_ok=True)
    warnings = []

    chapters = {chapter_number(f.name): f for f in folder.iterdir() if chapter_number(f.name)}
    made = {chapter_number(f.name) for f in out.iterdir() if chapter_number(f.name)}   # e.g. from `ytvc voice`
    if not chapters and not made:
        raise PackError(f"No chapter voiceovers (Chapter 1.mp3 ...) in {folder.name}")
    have = set(chapters) | made
    missing = [n for n in range(1, max(have) + 1) if n not in have]
    if missing:
        warnings.append(f"Chapter voiceover missing: {', '.join(map(str, missing))}")
    for n, f in sorted(chapters.items()):
        dst = out / f"Chapter {n}{f.suffix.lower()}"
        if not dst.exists():
            shutil.copy2(f, dst)

    for f in folder.iterdir():
        if is_reference(f.name):
            warnings.append(f"Skipped (reference/cover, not a scene): {f.name}")

    scenes = scene_files(folder)
    if not scenes:
        raise PackError("No scene pictures (Scene_01_... .jpg) found.")
    gaps = [n for n in range(1, max(scenes) + 1) if n not in scenes]
    if gaps:
        warnings.append(f"No file for scene(s): {', '.join(map(str, gaps))}")

    stills = {n: f for n, f in scenes.items() if f.suffix.lower() in media.STILL_EXT}
    sizes = [(media.probe(f)["width"], media.probe(f)["height"]) for f in stills.values()]
    size = majority_size(sizes) if sizes else None
    placed = []
    for n, f in sorted(scenes.items()):
        is_still = n in stills
        dst = out / f"Scene {n:03d}{'.jpg' if is_still else '.mp4'}"
        placed.append((n, dst))
        if dst.exists():
            continue
        if is_still:
            with Image.open(f) as im:
                im = im.convert("RGB")
                if im.size != size:
                    warnings.append(f"Scene {n} was {im.size[0]}x{im.size[1]}, resized to {size[0]}x{size[1]}")
                    im = im.resize(size, Image.LANCZOS)
                im.save(dst, quality=95)
        else:
            _fix_video(f, dst)

    contact_sheet(placed, out / "Contact sheet.jpg")
    return warnings
