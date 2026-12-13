"""`ytvc draft`: a first story.json (one scene per sentence) and a shot list, from the script and transcripts."""
import json
import re
from difflib import SequenceMatcher
from pathlib import Path

from . import media, script as script_mod, transcript
from .errors import PackError
from .pack import PACK, voice_file
from .timeline import find_phrase

START_WORDS = 4
CHAPTER_GAP = 1.0
END_HOLD = 4                  # seconds after the voice; no end screen unless story.json adds one


def script_sentences(chapter):
    """The chapter's sentences as written in script.md."""
    return [x for p in chapter.paragraphs for x in re.split(r"(?<=[.?!])\s+", p) if x.strip()]


def align(sentence_texts, words):
    """
    Word index where each script sentence starts in the voiceover, found without relying on punctuation.

    The script and the transcript are matched word by word (difflib), so words the transcriber writes differently
    ("one thousand dollars" heard as "$1,000") or a transcript without any punctuation still line up. Sentences
    that can't be placed after the previous one are merged into it (left out of the result).

    Parameters:
    sentence_texts (list[str]): The script sentences, in order.
    words (list[Word]): The chapter's transcript.

    Returns:
    list[tuple[int, int]]: (sentence number, first word index) for each placed sentence; the first is (0, 0).
    """
    a, starts = [], []
    for text in sentence_texts:
        starts.append(len(a))
        a += transcript.normalize(text).split()
    b, owner = [], []
    for i, w in enumerate(words):
        for tok in transcript.normalize(w.text).split():
            b.append(tok)
            owner.append(i)
    blocks = [m for m in SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks() if m.size]
    out, last = [(0, 0)], 0
    for k, s in enumerate(starts[1:], 1):
        hit = next((m for m in blocks if m.a <= s < m.a + m.size), None)
        if hit:
            idx = owner[hit.b + s - hit.a]
        else:
            nxt = next((m for m in blocks if m.a > s), None)
            if not nxt:
                continue
            idx = owner[max(0, nxt.b - (nxt.a - s))]
        if idx > last:
            out.append((k, idx))
            last = idx
    return out


def scene_phrase(words, first, after):
    """
    The shortest opening of a sentence (from 4 words) that the build finds at the sentence itself.

    The build searches each scene's phrase after the previous scene's, so a phrase that also occurs earlier is
    fine; one that occurs between `after` and the sentence is not, and gets longer until it no longer does.

    Parameters:
    words (list[Word]): The chapter's words.
    first (int): Index of the sentence's first word.
    after (int): Where the build starts searching (the word after the previous scene's start).

    Returns:
    str: The phrase for "from".
    """
    left = len(words) - first
    for n in range(min(START_WORDS, left), left + 1):     # may grow into the next sentence if needed
        phrase = " ".join(w.text for w in words[first:first + n])
        try:
            if find_phrase(words, phrase, after) == first:
                return phrase
        except PackError:
            pass
    raise PackError(f"Could not find a unique phrase for the sentence at {words[first].start:.1f}s.")


def _clock(sec):
    return f"{int(sec // 60)}:{int(sec % 60):02d}"


def draft(folder, log=print):
    """
    Writes story.json (one scene per sentence and the chapter titles, no end screen) and "Shot list.txt".

    Parameters:
    folder (Path): The story folder with script.md and transcribed chapter voiceovers.
    log (callable): Progress output.

    Returns:
    Path: The new story.json.

    Raises:
    PackError: story.json already exists, or a chapter has no voiceover or transcript yet.
    """
    folder = Path(folder)
    out = folder / "story.json"
    if out.exists():
        raise PackError("story.json already exists: delete or rename it first if you want a fresh draft.")
    sc = script_mod.parse(folder / "script.md")
    pack_dir = folder / PACK
    scenes, shots, n, t0 = [], [], 0, 0.0
    for ch in sc.chapters:
        tj = pack_dir / "Transcript" / f"Chapter {ch.n}.json"
        audio = voice_file(pack_dir, ch.n)
        if not audio or not tj.exists():
            raise PackError(f"Chapter {ch.n}: no voiceover or transcript yet (run `ytvc voice`).")
        words, _ = transcript.load(tj)
        texts = script_sentences(ch)
        placed = align(texts, words)
        after = 0
        for j, (k, first) in enumerate(placed):
            n += 1
            if j == 0:
                phrase = "start"
            else:
                phrase = scene_phrase(words, first, after)
                after = first + 1
            scenes.append({"scene": n, "chapter": ch.n, "from": phrase})
            upto = placed[j + 1][0] if j + 1 < len(placed) else len(texts)
            text = " ".join(texts[k:upto])
            shots.append(f"Scene {n:03d}  (ch.{ch.n}, {_clock(t0 + words[first].start)})  {text}")
        t0 += media.probe(audio)["frames"] / media.FPS + CHAPTER_GAP
    story = {
        "title": sc.title,
        "chapters": [{"n": ch.n, "title": ch.title} for ch in sc.chapters],
        "chapter_gap": CHAPTER_GAP,
        "end_hold": END_HOLD,
        "scenes": scenes,
        "labels": [],
        "sfx": [],
        "music": [],
        "changes": [f"First cut: {n} scenes, one per sentence"],
    }
    out.write_text(json.dumps(story, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (folder / "Shot list.txt").write_text(
        f"{sc.title}: what each scene must show (pictures or animations named Scene 001.jpg/.mp4 ...)\n\n"
        + "\n".join(shots) + "\n", encoding="utf-8")
    log(f"Draft: {n} scenes in story.json, shot list in \"Shot list.txt\"")
    return out
