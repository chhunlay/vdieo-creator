"""`ytvc short`: vertical 1080x1920 Shorts cut from the long video, as their own Premiere timelines."""
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from . import audio, gfx, media, outputs, story as story_mod, xmeml
from .build import DEFAULT_LIBRARY, fill_artists, find_asset, load_chapters, scene_file
from .errors import PackError
from .pack import PACK, voice_file
from .timeline import _tokens, cut_time, frames, layout
from .transcript import normalize

SW, SH = 1080, 1920
FIT = 1.15            # scene width = 1.15 x the Short's width (a little cropped at the sides)
ZOOM = 1.06
END_PAD = 0.35        # seconds kept after the last word
MAX_SECONDS, WARN_SECONDS = 180, 60
GOLD = (242, 201, 78, 255)
WHITE = (255, 255, 255, 255)
INK = (15, 18, 30, 255)
CAPTION_Y, TITLE_Y = 1430, 230


def phrase_span(words, phrase, after=0):
    """
    The first and last word index of `phrase`, searched from word `after` on.

    Returns:
    tuple[int, int]: Indexes into `words`.

    Raises:
    PackError: When the phrase is not spoken.
    """
    toks = _tokens(words)
    want = normalize(phrase).split()
    for k in range(len(toks) - len(want) + 1):
        if toks[k][1] >= after and [t for t, _ in toks[k:k + len(want)]] == want:
            return toks[k][1], toks[k + len(want) - 1][1]
    raise PackError(f"Phrase not found in the voiceover: \"{phrase}\"")


def chunks(words, max_words=3):
    """Caption groups of up to 3 words, breaking after punctuation."""
    out, cur = [], []
    for i, w in enumerate(words):
        cur.append(i)
        if len(cur) == max_words or w.text[-1:] in ".,?!;:":
            out.append(cur)
            cur = []
    return out + ([cur] if cur else [])


def _series(st, k):
    return f"{st.title} Short {k}"


def next_version(folder, series):
    """One more than the highest `<series> vN.xml` or `Shorts/<series> vN` folder."""
    pat = re.compile(rf"^{re.escape(series)} v(\d+)(?:\.xml)?$")
    names = [f.name for f in Path(folder).iterdir()]
    if (Path(folder) / "Shorts").is_dir():
        names += [f.name for f in (Path(folder) / "Shorts").iterdir()]
    return max((int(m.group(1)) for n in names if (m := pat.match(n))), default=0) + 1


# ------------------------------------------------------------------ pictures made for the Short
def blurred(src, out):
    """A 1080x1920 blurred, darkened copy of a scene to fill the space above and below it."""
    vf = f"scale={SW}:{SH}:force_original_aspect_ratio=increase,crop={SW}:{SH},boxblur=40:3,eq=brightness=-0.12"
    if src.suffix.lower() in (".jpg", ".png"):
        with Image.open(src) as im:
            im = im.convert("RGB")
            s = max(SW / im.width, SH / im.height)
            im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
            x, y = (im.width - SW) // 2, (im.height - SH) // 2
            im = im.crop((x, y, x + SW, y + SH)).filter(ImageFilter.GaussianBlur(45))
            im = Image.eval(im, lambda v: int(v * 0.85))
            im.save(out, quality=90)
        return out
    media.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
               "-map", "0:v", "-map", "1:a", "-shortest", "-vf", vf, "-c:v", "libx264", "-pix_fmt", "yuv420p",
               "-crf", "23", "-c:a", "aac", "-ar", "48000", "-ac", "2", str(out)])
    return out


def _outlined(d, xy, text, font, fill, anchor="mm", stroke=10):
    d.text(xy, text, font=font, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=INK)


def _wrap(text, font, max_w):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if cur and font.getlength(trial) > max_w:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    return lines + ([cur] if cur else [])


def overlay_frame(title, words, group, active, fonts):
    """
    One 1080x1920 transparent frame: the Short's title at the top and the current caption group,
    with the word being spoken in gold.

    Parameters:
    title (str): The Short's title.
    words (list[Word]): The Short's words.
    group (list[int] | None): Indexes of the caption group on screen.
    active (int | None): Index of the word being spoken.
    fonts (dict): From gfx.ensure_fonts().

    Returns:
    Image: RGBA frame.
    """
    im = Image.new("RGBA", (SW, SH), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    tf = gfx._font(fonts["ExtraBold"], 78)
    lines = _wrap(title.upper(), tf, SW - 180)[:3]
    gap = tf.getlength(" ") + 18                               # the outline eats into a plain space
    for i, line in enumerate(lines):
        ws = line.split()
        x = (SW - sum(tf.getlength(w) for w in ws) - gap * (len(ws) - 1)) / 2
        for w in ws:
            _outlined(d, (x, TITLE_Y + (i - (len(lines) - 1) / 2) * 92), w, tf, WHITE, anchor="lm", stroke=9)
            x += tf.getlength(w) + gap
    if group:
        cf = gfx._font(fonts["ExtraBold"], 96)
        texts = [words[i].text.upper() for i in group]
        space = cf.getlength(" ") + 22
        widths = [cf.getlength(t) for t in texts]
        rows, cur, w = [], [], 0
        for j, tw in enumerate(widths):                          # one or two rows that fit the width
            if cur and w + space + tw > SW - 120:
                rows.append(cur)
                cur, w = [], 0
            cur.append(j)
            w += (space if len(cur) > 1 else 0) + tw
        rows.append(cur)
        for r, row in enumerate(rows):
            total = sum(widths[j] for j in row) + space * (len(row) - 1)
            x = (SW - total) / 2
            y = CAPTION_Y + (r - (len(rows) - 1) / 2) * 118
            for j in row:
                col = GOLD if group[j] == active else WHITE
                _outlined(d, (x, y), texts[j], cf, col, anchor="lm", stroke=11)
                x += widths[j] + space
    return im


def render_overlay(title, words, t0, n_frames, out, fonts):
    """Writes the title + captions overlay as a QuickTime Animation (qtrle, argb) clip of n_frames."""
    groups = chunks(words)
    starts = [words[g[0]].start - t0 for g in groups]
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{SW}x{SH}", "-r", "30",
           "-i", "-", "-c:v", "qtrle", "-pix_fmt", "argb", str(out)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    last_key, last = None, None
    for f in range(n_frames):
        t = f / media.FPS
        g = max((i for i, s in enumerate(starts) if s <= t), default=None)
        group = groups[g] if g is not None else None
        active = max((i for i in group if words[i].start - t0 <= t), default=None) if group else None
        key = (g, active)
        if key != last_key:
            last_key, last = key, overlay_frame(title, words, group, active, fonts).tobytes()
        p.stdin.write(last)
    p.stdin.close()
    if p.wait():
        raise PackError(f"ffmpeg could not write {out.name}: {p.stderr.read().decode()[-200:]}")


# ------------------------------------------------------------------ the timeline
def _scene_motion(info, still):
    base = SW / info["width"] * 100 * FIT
    return {"scale": (base, base * ZOOM if still else base), "center": ((0, 0), (0, 0))}


def build_short(folder, k, library=DEFAULT_LIBRARY, log=print):
    """
    Builds the next version of Short number k (its entry in story.json "shorts").

    The Short plays the long video's voice from its "from" words to its "to" words with the same scenes,
    music and sound effects, on a vertical timeline: each scene centred over a blurred copy of itself,
    the title at the top and word-by-word captions below. Its files go in "Shorts/<title> Short k vN/".

    Parameters:
    folder (Path): The story folder (story.json, checked pack with every scene of the Short).
    k (int): Short number, counted from 1.
    library (Path): Shared Music/SFX library.
    log (callable): Progress output.

    Returns:
    tuple[Path, list[str]]: The XML and warnings.
    """
    folder = Path(folder)
    pack_dir = folder / PACK
    st = story_mod.load(folder / "story.json")
    if not 1 <= k <= len(st.shorts):
        raise PackError(f"story.json has {len(st.shorts)} short(s); there is no short {k}.")
    sh = st.shorts[k - 1]
    files, ch_frames, transcripts = load_chapters(folder, [c.n for c in st.chapters])
    if sh.chapter not in transcripts:
        raise PackError(f"Short {k}: chapter {sh.chapter} is not in story.json.")
    lay = layout(st, transcripts, ch_frames)
    words, silences = transcripts[sh.chapter]
    try:
        first, _ = phrase_span(words, sh.start)
        _, last = phrase_span(words, sh.end, first)
    except PackError as e:
        raise PackError(f"Short {k}: {e}") from None
    a = cut_time(words, first, silences) if first else 0.0
    b = min(words[last].end + END_PAD, ch_frames[sh.chapter] / media.FPS)
    base = lay.chapter_start[sh.chapter]
    A, B = base + frames(a), base + frames(b)
    total = B - A
    warnings = []
    if total > MAX_SECONDS * media.FPS:
        raise PackError(f"Short {k} is {total / media.FPS:.0f} s; Shorts can be at most {MAX_SECONDS} s.")
    if total > WARN_SECONDS * media.FPS:
        warnings.append(f"Short {k} is {total / media.FPS:.0f} s: over a minute, so it can't use most music.")

    series = _series(st, k)
    n = next_version(folder, series)
    seq = f"{series} v{n}"
    fx_dir = folder / "Shorts" / seq
    fx_dir.mkdir(parents=True)
    log(f"Building {seq} ({total / media.FPS:.0f} s)")

    backs, scenes = [], []
    for p in lay.scenes:
        s, e = max(p.start, A), min(p.end, B)
        if s >= e:
            continue
        f = scene_file(pack_dir, p.item.scene)
        info = media.probe(f)
        still = info["frames"] is None
        in_ = 0 if still else s - p.start
        bg = blurred(f, fx_dir / f"BG Scene {p.item.scene:03d}{f.suffix}")
        backs.append(xmeml.Clip(f"BG Scene {p.item.scene:03d}", bg, s - A, e - A, in_))
        clip = xmeml.Clip(f"Scene {p.item.scene:03d}", f, s - A, e - A, in_)
        clip.motion = _scene_motion(info, still)
        scenes.append(clip)

    short_words = words[first:last + 1]
    over = fx_dir / f"{seq} - Title and captions.mov"
    render_overlay(sh.title, short_words, a, total, over, gfx.ensure_fonts())
    overlay = [xmeml.Clip("Title and captions", over, 0, total)]

    voice = [xmeml.Clip(f"Chapter {sh.chapter}", files[sh.chapter], 0, total, frames(a))]
    music, used = [], []
    if sh.music:
        fill_artists(st, pack_dir, library, warnings)
        for m in st.music:
            if sh.chapter in m.chapters:
                path, length = find_asset(pack_dir, library, "Music", m.track)
                end = min(total, length)
                clip = xmeml.Clip(m.track, path, 0, end, level=m.level)
                clip.name = f"{m.track} - {m.artist}" if m.artist else m.track
                fade = min(audio.FADE, end // 3)
                clip.level_keys = sorted({(0, 0.0), (fade, m.level), (end - fade, m.level), (end, 0.0)})
                music.append(clip)
                used = [m]
                break
    sfx = []
    for c in audio.sfx_clips(lay, lambda name: find_asset(pack_dir, library, "SFX", name)):
        if A <= c.start < B:
            c.start, c.end = c.start - A, min(c.end, B) - A
            sfx.append(c)

    xml = xmeml.write(folder / f"{seq}.xml", seq, total, [backs, scenes, overlay],
                      [voice] + ([music] if music else []) + audio.lanes(sfx), SW, SH)
    changes = sh.changes or [f"First cut: \"{sh.title}\", {total / media.FPS:.0f} s from chapter {sh.chapter}"]
    (folder / f"{seq}.changes.txt").write_text(outputs.changes_txt(changes))
    desc = f"{sh.title}\n\n#Shorts\n"
    if used or sfx:
        desc += "\n" + outputs.credits([(m.track, m.artist) for m in used], bool(sfx))
    (folder / f"{seq} description.txt").write_text(desc)
    return xml, warnings
