"""Turns story.json phrases into frame times: cuts snapped to pauses in the voice."""
from dataclasses import dataclass, field

from .errors import PackError
from .media import FPS
from .story import MOTIONS
from .transcript import normalize

MOTION_CYCLE = MOTIONS[:4]
PAUSE_BEFORE, PAUSE_AFTER = 0.8, 0.3


@dataclass
class Placed:
    item: object
    start: int
    end: int
    motion: str | None = None
    reveals: list[int] = field(default_factory=list)   # frames after start where later parts appear


@dataclass
class Layout:
    chapter_start: dict[int, int]
    chapter_end: dict[int, int]
    voice_end: int
    total: int
    scenes: list[Placed]
    labels: list[Placed]
    sfx: list[Placed]


def _tokens(words):
    """Flat list of (token, word index) so phrases can span punctuation like 'wrong—turn'."""
    return [(tok, i) for i, w in enumerate(words) for tok in normalize(w.text).split()]


def _matches(words, phrase):
    toks = _tokens(words)
    want = normalize(phrase).split()
    if not want:
        raise PackError(f"Empty phrase in story.json: \"{phrase}\"")
    n = len(want)
    return [toks[k][1] for k in range(len(toks) - n + 1) if [t for t, _ in toks[k:k + n]] == want]


def find_phrase(words, phrase, after=0):
    """Index of the first word of `phrase` at or after word `after`; PackError names the phrase if missing."""
    hits = [i for i in _matches(words, phrase) if i >= after]
    if not hits:
        raise PackError(f"Phrase not found in the voiceover: \"{phrase}\"")
    return hits[0]


def find_unique(words, phrase, nth=None, what=""):
    hits = _matches(words, phrase)
    if not hits:
        raise PackError(f"{what}: phrase not found in the voiceover: \"{phrase}\"")
    if nth:
        if nth > len(hits):
            raise PackError(f"{what}: \"{phrase}\" appears only {len(hits)} time(s), nth={nth}")
        return hits[nth - 1]
    if len(hits) > 1:
        raise PackError(f"{what}: \"{phrase}\" appears {len(hits)} times; use a longer phrase or add \"nth\".")
    return hits[0]


def cut_time(words, idx, silences):
    """Seconds where a cut before word `idx` goes: the middle of the nearby pause, else the word's start."""
    t = words[idx].start
    near = [s for s in silences if t - PAUSE_BEFORE <= s[1] <= t + PAUSE_AFTER]
    if not near:
        return t
    a, b = min(near, key=lambda s: abs(s[1] - t))
    return (a + b) / 2


def frames(sec):
    return int(round(sec * FPS))


def layout(story, transcripts, chapter_frames):
    """
    Places every scene, label and sound effect on the timeline, in frames.

    Chapters play back to back with `chapter_gap` between them. Scenes search their phrase after the previous
    scene's phrase in the same chapter; labels and sounds must name a phrase that is unique in their chapter
    (or give "nth").

    Parameters:
    story (Story): The parsed story.json.
    transcripts (dict[int, tuple[list[Word], list]]): Words and silences per chapter number.
    chapter_frames (dict[int, int]): Voiceover length per chapter, in frames.

    Returns:
    Layout: Chapter starts, total length and the placed scenes/labels/sounds.
    """
    numbers = sorted(chapter_frames)
    start, t = {}, 0
    for n in numbers:
        start[n] = t
        t += chapter_frames[n] + frames(story.chapter_gap)
    voice_end = start[numbers[-1]] + chapter_frames[numbers[-1]]
    total = voice_end + frames(story.end_hold)
    end = {n: start[n] + chapter_frames[n] for n in numbers}

    def at(ch, idx, snap):
        words, silences = transcripts[ch]
        sec = cut_time(words, idx, silences) if snap else words[idx].start
        return start[ch] + frames(sec)

    def chapter(ch, what):
        if ch not in transcripts:
            raise PackError(f"{what}: chapter {ch} has no voiceover/transcript (run `ytvc listen`).")
        return transcripts[ch][0]

    scenes, last = [], {}
    for k, sc in enumerate(story.scenes):
        words = chapter(sc.chapter, f"Scene {sc.scene}")
        if sc.phrase == "start":
            s = start[sc.chapter]
        else:
            try:
                idx = find_phrase(words, sc.phrase, last.get(sc.chapter, 0))
            except PackError as e:
                raise PackError(f"Scene {sc.scene}: {e}") from None
            last[sc.chapter] = idx + 1
            s = at(sc.chapter, idx, snap=True)
        if scenes and s <= scenes[-1].start:
            raise PackError(f"Scene {sc.scene} starts before or with the scene above it: check the order.")
        scenes.append(Placed(sc, s, 0, sc.motion or MOTION_CYCLE[k % len(MOTION_CYCLE)]))
    if not scenes:
        raise PackError("story.json has no scenes.")
    scenes[0].start = 0
    for a, b in zip(scenes, scenes[1:]):
        a.end = b.start
    scenes[-1].end = total

    labels = []
    for lb in story.labels:
        what = f"Label \"{lb.text}\""
        if lb.type == "end":
            labels.append(Placed(lb, max(0, total - frames(lb.dur)), total))
            continue
        words = chapter(lb.chapter, lb.text)
        s = at(lb.chapter, find_unique(words, lb.at, lb.nth, what), snap=False) + frames(lb.offset)
        p = Placed(lb, s, s + frames(lb.dur))
        later = [(it.get("at"), it.get("delay"), it.get("text")) for it in lb.items]
        if lb.reveal:
            later.append((lb.reveal_at, None, lb.reveal))
        for phrase, delay, text in later:
            if phrase:
                r = at(lb.chapter, find_unique(words, phrase, None, f"{what} part \"{text}\""), snap=False) - s
            else:
                r = frames(delay or 0)
            if not 0 <= r < p.end - s:
                raise PackError(f"{what}: \"{text}\" would appear outside the graphic's {lb.dur:g} s; "
                                "make \"dur\" longer or check its phrase.")
            p.reveals.append(r)
        labels.append(p)

    sfx = []
    for fx in story.sfx:
        idx = find_unique(chapter(fx.chapter, fx.name), fx.at, fx.nth, f"Sound \"{fx.name}\"")
        s = max(0, at(fx.chapter, idx, snap=False) + frames(fx.offset))
        sfx.append(Placed(fx, s, s + frames(fx.dur) if fx.dur else 0))

    return Layout(start, end, voice_end, total, scenes, labels, sfx)
