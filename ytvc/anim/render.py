"""`ytvc animate`: renders every story.json scene that has an "anim" entry to "Scene N.mp4", timed to the voice."""
import subprocess
from multiprocessing import Pool
from pathlib import Path

import cairo
from PIL import Image

from .. import story as story_mod
from ..build import load_chapters
from ..errors import PackError
from ..pack import PACK, scene_files
from ..timeline import _matches, frames, layout
from . import spec as spec_mod
from . import draw as d
from .draw import FPS, H, W
from .scenes import SCENES, bg_kind

TAIL = 0.4            # extra seconds so a clip never ends before its slot on the timeline
FIRST, SPREAD = 0.3, 0.55   # parts without "at": the first appears at 0.3 s, the rest spread over 55% of the scene
PREVIEWS = "Animation previews"

PW, PH = 1080, 1920           # portrait Shorts
P_SCALE = PW / W              # the 16:9 scene is drawn the full width of the Short, nothing cut off
P_TOP = 560                   # where its top lands, leaving room for the title above and captions below
BG_SCALE = PH / H              # the background is drawn this much larger to fill the tall frame
GROUND = {"sky": (820, (0.28, 0.58, 0.28)), "city": (900, (0.33, 0.62, 0.32)), "night": (860, (0.11, 0.15, 0.28))}


def _spread(a, b, k, ends=(False, False)):
    """k evenly spaced times between a and b; `ends` says whether a and/or b themselves may be used."""
    slots = k + 1 - sum(ends)
    pts = [a + (b - a) * j / slots for j in range(slots + 1)]
    return pts[(0 if ends[0] else 1):][:k]


def reveals(spec, start, end, words, chapter_start, where):
    """
    When each part of a scene appears, in seconds from the scene's start.

    A part with "at" appears when that phrase is spoken inside the scene. The others keep their order and are
    spread out evenly around the timed ones: before the first timed part from 0.3 s, after the last one up to
    55% of the scene (later if needed, never past its end).

    Parameters:
    spec (dict): The scene's "anim" entry.
    start (int): Scene start on the timeline, in frames.
    end (int): Scene end, in frames.
    words (list[Word]): The chapter's transcript.
    chapter_start (int): The chapter's first frame on the timeline.
    where (str): "Scene N", for messages.

    Returns:
    list[float]: One time per part (see spec.parts).
    """
    parts = spec_mod.parts(spec)
    dur = (end - start) / FPS
    times = []
    for part in parts:
        if part.get("at"):
            hits = [chapter_start + frames(words[k].start) for k in _matches(words, part["at"])]
            inside = [f for f in hits if start <= f < end]
            if not inside:
                raise PackError(f"{where}: \"{part['at']}\" is not spoken during this scene.")
            times.append((inside[0] - start) / FPS)
        else:
            times.append(None)
    i = 0
    while i < len(times):
        if times[i] is not None:
            i += 1
            continue
        j = i
        while j < len(times) and times[j] is None:
            j += 1
        k = j - i
        before = times[i - 1] if i > 0 else None
        after = times[j] if j < len(times) else None
        if before is None and after is None:
            run = _spread(FIRST, max(FIRST, dur * SPREAD), k, (True, True)) if k > 1 else [FIRST]
        elif before is None:
            run = _spread(min(FIRST, after), after, k, (True, False))
        elif after is None:
            run = _spread(before, min(dur - 0.3, max(before + 0.6 * k, dur * SPREAD)), k, (False, True))
        else:
            run = _spread(before, after, k)
        times[i:j] = run
        i = j
    return times


def draw_frame(job):
    """Renders one frame; returns raw BGRA bytes. job = (spec, dur, reveals, t)."""
    spec, dur, rev, t = job
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(surf)
    z = 1 + 0.025 * t / max(dur, 0.1)                                # slow push-in keeps still scenes alive
    c.translate(W / 2, H / 2)
    c.scale(z, z)
    c.translate(-W / 2, -H / 2)
    SCENES[spec["type"]](c, t, dur, spec, rev)
    surf.flush()
    return bytes(surf.get_data())


def portrait_background(c, t, kind):
    """
    Paints a scene background over the whole 1080x1920 frame.

    The background is drawn larger and moved so its horizon meets the horizon of the scene drawn in the middle
    (people stand on the same hills); below its bottom edge the ground colour carries on to the frame's foot.
    """
    k = BG_SCALE
    ground, col = GROUND.get(kind, (None, None))
    by = P_TOP + (P_SCALE - k) * ground if ground else (PH - H * k) / 2
    c.save()
    c.translate((PW - W * k) / 2, by)
    c.scale(k, k)
    d.background(c, t, kind)
    c.restore()
    if col:
        bottom = by + H * k
        c.rectangle(0, bottom - 2, PW, PH - bottom + 2)
        d.fill(c, col)


def draw_portrait_frame(job):
    """Renders one 1080x1920 frame of an animated scene for a Short; returns raw BGRA bytes. job as draw_frame."""
    spec, dur, rev, t = job
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, PW, PH)
    c = cairo.Context(surf)
    portrait_background(c, t, bg_kind(spec))
    z = 1 + 0.025 * t / max(dur, 0.1)
    c.translate(0, P_TOP)
    c.scale(P_SCALE, P_SCALE)
    c.translate(W / 2, H / 2)
    c.scale(z, z)
    c.translate(-W / 2, -H / 2)
    SCENES[spec["type"]](c, t, dur, dict(spec, _no_bg=True), rev)
    surf.flush()
    return bytes(surf.get_data())


def render_portrait(pool, spec, dur, rev, t0, n, overlay, offset, out):
    """
    Encodes n portrait frames of an animated scene, from t0 seconds into it, with the Short's title and captions
    (`overlay`, read from `offset` seconds) burned in: H.264 1080x1920 30 fps with a silent stereo track.
    """
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{PW}x{PH}", "-r", str(FPS),
           "-i", "-", "-ss", f"{offset:.4f}", "-i", str(overlay), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
           "-filter_complex", "[0:v][1:v]overlay=0:0:eof_action=pass,format=yuv420p[v]", "-map", "[v]", "-map", "2:a",
           "-frames:v", str(n), "-t", f"{n / FPS:.4f}", "-c:v", "libx264", "-profile:v", "high", "-crf", "17",
           "-r", str(FPS), "-c:a", "aac", "-ar", "48000", "-ac", "2", str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for data in pool.imap(draw_portrait_frame, [(spec, dur, rev, t0 + f / FPS) for f in range(n)], chunksize=4):
            proc.stdin.write(data)
    except BrokenPipeError:
        pass
    proc.stdin.close()
    if proc.wait():
        raise PackError(f"ffmpeg could not write {out.name}")


def _image(data):
    return Image.frombuffer("RGBA", (W, H), data, "raw", "BGRA", 0, 1).convert("RGB")


def render_video(pool, spec, dur, rev, out):
    """Encodes the scene to `out` (H.264 1920x1080 30 fps with a silent stereo track, like the other scenes)."""
    n = int(round((dur + TAIL) * FPS))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest", "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-profile:v", "high", "-level", "4.0", "-pix_fmt", "yuv420p", "-crf", "17",
           "-c:a", "aac", "-ar", "48000", "-ac", "2", str(out)]
    tmp = out.with_name(out.stem + " (rendering).mp4")
    cmd[-1] = str(tmp)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for data in pool.imap(draw_frame, [(spec, dur, rev, f / FPS) for f in range(n)], chunksize=4):
        proc.stdin.write(data)
    proc.stdin.close()
    if proc.wait():
        tmp.unlink(missing_ok=True)
        raise PackError(f"ffmpeg could not write {out.name}")
    tmp.rename(out)


def render_preview(pool, spec, dur, rev, out):
    """Three stills (30%, 60% and 95% through the scene) side by side, for checking without a video."""
    shots = pool.map(draw_frame, [(spec, dur, rev, dur * k) for k in (0.3, 0.6, 0.95)])
    sheet = Image.new("RGB", (W * 3 // 2, H // 2))
    for i, data in enumerate(shots):
        sheet.paste(_image(data).resize((W // 2, H // 2)), (i * W // 2, 0))
    sheet.save(out, quality=88)


def animate(folder, preview=False, only=None, log=print):
    """
    Renders the animated scenes of a story.

    Videos go in the story folder as "Scene N.mp4" (then `ytvc check` takes them in like any scene). A scene that
    already has a file is skipped, never replaced: Premiere may be using it.

    Parameters:
    folder (Path): The story folder (story.json, voiced and transcribed chapters in Pack Media).
    preview (bool): Write still previews to "Pack Media/Animation previews" instead of videos.
    only (set[int] | None): Scene numbers to do; None does all animated scenes.
    log (callable): Progress output.

    Returns:
    tuple[list[Path], list[int]]: Files written, and scene numbers skipped because a file already exists.
    """
    folder = Path(folder)
    st = story_mod.load(folder / "story.json")
    todo = [sc for sc in st.scenes if sc.anim and (not only or sc.scene in only)]
    if not todo:
        raise PackError("No scene has an \"anim\" entry" + (f" among {sorted(only)}" if only else "") + ".")
    _, ch_frames, transcripts = load_chapters(folder, [c.n for c in st.chapters])
    lay = layout(st, transcripts, ch_frames)
    placed = {p.item.scene: p for p in lay.scenes}
    existing = scene_files(folder)
    out_dir = folder / PACK / PREVIEWS
    written, skipped = [], []
    with Pool() as pool:
        for sc in todo:
            p = placed[sc.scene]
            dur = (p.end - p.start) / FPS
            rev = reveals(sc.anim, p.start, p.end, transcripts[sc.chapter][0], lay.chapter_start[sc.chapter],
                          f"Scene {sc.scene}")
            if preview:
                out_dir.mkdir(parents=True, exist_ok=True)
                out = out_dir / f"Scene {sc.scene:03d}.jpg"
                render_preview(pool, sc.anim, dur, rev, out)
            else:
                if sc.scene in existing:
                    skipped.append(sc.scene)
                    continue
                out = folder / f"Scene {sc.scene}.mp4"
                log(f"Scene {sc.scene}: {sc.anim['type']}, {dur:.1f} s")
                render_video(pool, sc.anim, dur, rev, out)
            written.append(out)
    return written, skipped

