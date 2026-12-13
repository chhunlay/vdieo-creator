"""Text files that go with each version: changes, captions, YouTube description and music credits."""
import re
from pathlib import Path

from .media import FPS

KEVIN = ("Music by Kevin MacLeod (incompetech.com)\n"
         "Licensed under Creative Commons: By Attribution 4.0 License\n"
         "http://creativecommons.org/licenses/by/4.0/\n")
SFX_CREDIT = "Sound effects: BigSoundBank.com (CC0), myinstants.com"
CREDITS_FILE = "Music Credits (paste in YouTube description).txt"


def next_version(folder, title):
    """One more than the highest `<title> vN.xml` or `GFX vN` folder, so nothing already imported is touched."""
    pat = re.compile(rf"^(?:{re.escape(title)} v(\d+)\.xml|GFX v(\d+))$")
    found = [int(a or b) for f in Path(folder).iterdir() if (m := pat.match(f.name)) for a, b in [m.groups()]]
    return max(found, default=0) + 1


def changes_txt(lines):
    return "".join(f"- {line}\n" for line in lines) or "- Rebuilt\n"


def _stamp(sec):
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def srt(transcripts, chapter_start, max_words=4):
    """
    Captions in 2–4 word chunks, breaking after punctuation, shifted from chapter time to timeline time.

    Parameters:
    transcripts (dict[int, tuple[list[Word], list]]): Words per chapter.
    chapter_start (dict[int, int]): Chapter start frames on the timeline.
    max_words (int): Longest caption chunk.

    Returns:
    str: The .srt text.
    """
    cues = []
    for ch in sorted(transcripts):
        off = chapter_start[ch] / FPS
        chunk = []
        for w in transcripts[ch][0]:
            chunk.append(w)
            if len(chunk) == max_words or (len(chunk) >= 2 and w.text[-1:] in ".,?!;:"):
                cues.append((chunk[0].start + off, chunk[-1].end + off, " ".join(x.text for x in chunk)))
                chunk = []
        if chunk:
            cues.append((chunk[0].start + off, chunk[-1].end + off, " ".join(x.text for x in chunk)))
    out = []
    for i, (a, b, text) in enumerate(cues, 1):
        if i < len(cues):
            b = min(b, cues[i][0])
        out.append(f"{i}\n{_stamp(a)} --> {_stamp(b)}\n{text}\n")
    return "\n".join(out)


def _clock(frames):
    s = frames // FPS
    h, rem = divmod(s, 3600)
    return f"{h}:{rem // 60:02d}:{rem % 60:02d}" if h else f"{rem // 60}:{rem % 60:02d}"


def credits(music_used, sfx_used):
    """Credits for only the tracks actually on the timeline; music_used is a list of (track, artist)."""
    parts = []
    kevin = [t for t, a in music_used if a == "Kevin MacLeod"]
    if kevin:
        parts.append(KEVIN + "\n" + "".join(f"\"{t}\" Kevin MacLeod (incompetech.com)\n" for t in kevin))
    others = [(t, a) for t, a in music_used if a != "Kevin MacLeod"]
    if others:
        parts.append("".join(f"\"{t}\" {a}\n" for t, a in others))
    if sfx_used:
        parts.append(SFX_CREDIT + "\n")
    return "\n".join(parts)


def description(story, layout, credits_text):
    """YouTube description: chapter timestamps (first one at 0:00) followed by the credits."""
    lines = [f"{_clock(layout.chapter_start[c.n])} {c.title or f'Chapter {c.n}'}"
             for c in story.chapters if c.n in layout.chapter_start]
    if lines:
        lines[0] = "0:00" + lines[0][lines[0].index(" "):]
    return "\n".join(lines) + "\n\n" + credits_text
