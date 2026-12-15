"""`ytvc short`: vertical 1080x1920 Shorts cut from the long video, as their own Premiere timelines."""
import difflib
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

from . import audio, gfx, media, outputs, script as script_mod, story as story_mod, xmeml
from .build import DEFAULT_LIBRARY, fill_artists, find_asset, load_chapters, scene_file
from .errors import PackError
from .pack import PACK, voice_file
from .timeline import _tokens, cut_time, frames, layout
from .transcript import Word, normalize

SW, SH = 1080, 1920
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


def punctuate(words, script_path, chapter=None):
    """
    The words with the punctuation of the script they were read from.

    The transcriber leaves punctuation out of long chapters, so caption groups ran across sentences
    ("in Germany in"). Words are lined up with the script's words in order; a word that matches takes the
    script's trailing punctuation. Words that don't match (e.g. "200" read from "two hundred") stay as they are.

    Parameters:
    words (list[Word]): Transcript words.
    script_path (Path): script.md; when missing, the words come back unchanged.
    chapter (int | None): Only this chapter of the script.

    Returns:
    list[Word]: New words.
    """
    if not Path(script_path).exists():
        return list(words)
    raw = [w for ch in script_mod.parse(script_path).chapters if chapter in (None, ch.n) for w in ch.text.split()]
    keys = [normalize(w) for w in raw]
    mine = [normalize(w.text) for w in words]
    out = list(words)
    sm = difflib.SequenceMatcher(None, keys, mine, autojunk=False)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            src, w = raw[blk.a + k], words[blk.b + k]
            punct = re.search(r"[.,?!;:]+[\"')\]]*$", src)
            if punct and w.text[-1:] not in ".,?!;:":
                out[blk.b + k] = Word(w.text + punct.group(0)[0], w.start, w.end)
    return out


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
def portrait_clip(src, in_s, n, overlay, offset, out):
    """
    A finished 1080x1920 clip of a picture or video scene: the scene the full width of the Short, over a blurred,
    darkened copy of itself, with the title and captions (`overlay`, read from `offset` seconds) burned in.

    Parameters:
    src (Path): The scene's picture or video.
    in_s (float): Seconds into a video scene to start from.
    n (int): Frames to write.
    overlay (Path): The Short's title and captions clip.
    offset (float): Seconds into the overlay where this scene starts.
    out (Path): The .mp4 to write.
    """
    still = src.suffix.lower() in (".jpg", ".jpeg", ".png")
    first = ["-loop", "1", "-framerate", str(media.FPS), "-i", str(src)] if still else \
        ["-ss", f"{in_s:.4f}", "-i", str(src)]
    graph = (f"[0:v]fps={media.FPS},split[a][b];"
             f"[a]scale={SW}:{SH}:force_original_aspect_ratio=increase,crop={SW}:{SH},boxblur=40:3,"
             f"eq=brightness=-0.12[bg];[b]scale={SW}:-2[fg];[bg][fg]overlay=0:(H-h)/2[m];"
             f"[m][1:v]overlay=0:0:eof_action=pass,format=yuv420p[v]")
    media.run(["ffmpeg", "-v", "error", "-y", *first, "-ss", f"{offset:.4f}", "-i", str(overlay),
               "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-filter_complex", graph, "-map", "[v]",
               "-map", "2:a", "-frames:v", str(n), "-t", f"{n / media.FPS:.4f}", "-c:v", "libx264",
               "-profile:v", "high", "-crf", "18", "-r", str(media.FPS), "-c:a", "aac", "-ar", "48000", "-ac", "2",
               str(out)])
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
def build_short(folder, k, library=DEFAULT_LIBRARY, log=print):
    """
    Builds the next version of Short number k (its entry in story.json "shorts").

    The Short plays the long video's voice from its "from" words to its "to" words with the same scenes,
    music and sound effects, on a vertical timeline. Each scene becomes one finished portrait clip with the title
    at the top and word-by-word captions below burned in: animated scenes are drawn natively at 1080x1920,
    pictures and videos sit the full width of the Short over a blurred copy of themselves. Burning the text in
    keeps Premiere from having to play a tall transparent clip, which it garbled. Captions take their
    punctuation from script.md when there is one. Its files go in "Shorts/<title> Short k vN/".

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

    short_words = punctuate(words[first:last + 1], folder / "script.md", sh.chapter)
    over = fx_dir / "Title and captions (temporary).mov"
    render_overlay(sh.title, short_words, a, total, over, gfx.ensure_fonts())
    placed = [p for p in lay.scenes if max(p.start, A) < min(p.end, B)]
    pool = None
    if any(p.item.anim for p in placed):
        from multiprocessing import Pool
        from .anim import render                               # needs the anim extra (pycairo)
        pool = Pool()
    scenes = []
    try:
        for p in placed:
            s, e = max(p.start, A), min(p.end, B)
            out = fx_dir / f"Scene {p.item.scene:03d}.mp4"
            if p.item.anim:
                ch = p.item.chapter
                rev = render.reveals(p.item.anim, p.start, p.end, transcripts[ch][0], lay.chapter_start[ch],
                                     f"Scene {p.item.scene}")
                render.render_portrait(pool, p.item.anim, (p.end - p.start) / media.FPS, rev,
                                       (s - p.start) / media.FPS, e - s, over, (s - A) / media.FPS, out)
            else:
                portrait_clip(scene_file(pack_dir, p.item.scene), (s - p.start) / media.FPS, e - s, over,
                              (s - A) / media.FPS, out)
            scenes.append(xmeml.Clip(f"Scene {p.item.scene:03d}", out, s - A, e - A, 0))
    finally:
        if pool:
            pool.close()
        over.unlink(missing_ok=True)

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

    xml = xmeml.write(folder / f"{seq}.xml", seq, total, [scenes],
                      [voice] + ([music] if music else []) + audio.lanes(sfx), SW, SH)
    changes = sh.changes or [f"First cut: \"{sh.title}\", {total / media.FPS:.0f} s from chapter {sh.chapter}"]
    (folder / f"{seq}.changes.txt").write_text(outputs.changes_txt(changes))
    desc = f"{sh.title}\n\n#Shorts\n"
    if used or sfx:
        desc += "\n" + outputs.credits([(m.track, m.artist) for m in used], bool(sfx))
    (folder / f"{seq} description.txt").write_text(desc)
    return xml, warnings
