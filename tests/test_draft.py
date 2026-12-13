import json
import subprocess

import pytest

from ytvc import draft, story, timeline, transcript
from ytvc.errors import PackError
from ytvc.transcript import Word


def words_of(text, step=0.5):
    return [Word(w, i * step, i * step + 0.4) for i, w in enumerate(text.split())]


def make_folder(tmp_path, chapters):
    (tmp_path / "script.md").write_text("---\ntitle: Test Story\n---\n" + "".join(
        f"# Chapter {n}: Title {n}\n{text}\n\n" for n, text in chapters.items()))
    pack = tmp_path / "Pack Media"
    (pack / "Transcript").mkdir(parents=True)
    for n, text in chapters.items():
        transcript.save(pack / "Transcript" / f"Chapter {n}.json", words_of(text), [])
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "20",
                        str(pack / f"Chapter {n}.wav")], check=True)
    return tmp_path


def test_one_scene_per_sentence_and_shot_list(tmp_path):
    folder = make_folder(tmp_path, {1: "The gods grew weak and tired. They needed the nectar of life.",
                                    2: "So they made a deal with demons. It was dangerous."})
    out = draft.draft(folder, log=lambda *a: None)
    d = json.loads(out.read_text())
    assert d["title"] == "Test Story"
    assert d["chapters"] == [{"n": 1, "title": "Title 1"}, {"n": 2, "title": "Title 2"}]
    assert [(s["scene"], s["chapter"], s["from"]) for s in d["scenes"]] == [
        (1, 1, "start"), (2, 1, "They needed the nectar"), (3, 2, "start"), (4, 2, "It was dangerous.")]
    assert d["labels"] == [] and d["end_hold"] == draft.END_HOLD          # no end screen by default
    shots = (folder / "Shot list.txt").read_text().splitlines()
    assert shots[2] == "Scene 001  (ch.1, 0:00)  The gods grew weak and tired."
    assert shots[5] == "Scene 004  (ch.2, 0:24)  It was dangerous."       # 20 s chapter + 1 s gap + 3.5 s


def test_repeated_opening_is_fine_because_the_build_searches_after_the_previous_scene(tmp_path):
    folder = make_folder(tmp_path, {1: "It was night. And then the sea moved. And then the sea moved again. Done."})
    d = json.loads(draft.draft(folder, log=lambda *a: None).read_text())
    assert [s["from"] for s in d["scenes"]][1:3] == ["And then the sea", "And then the sea"]
    assert placed(folder) == [0, timeline.frames(1.5), timeline.frames(4.0), timeline.frames(7.0)]


def test_phrase_grows_when_it_also_occurs_inside_the_previous_sentence(tmp_path):
    folder = make_folder(tmp_path, {1: "Look at the sea and the wind and the sea and the wind. The sea and the wind rose."})
    d = json.loads(draft.draft(folder, log=lambda *a: None).read_text())
    assert d["scenes"][1]["from"] == "The sea and the wind rose."
    assert placed(folder) == [0, timeline.frames(6.5)]


def placed(folder):
    """Scene starts in frames, as the build would place them."""
    st = story.load(folder / "story.json")
    ws = transcript.load(folder / "Pack Media" / "Transcript" / "Chapter 1.json")
    return [p.start for p in timeline.layout(st, {1: ws}, {1: 600}).scenes]


def test_refuses_to_overwrite_story_json(tmp_path):
    folder = make_folder(tmp_path, {1: "One. Two."})
    (folder / "story.json").write_text("{}")
    with pytest.raises(PackError, match="already exists"):
        draft.draft(folder, log=lambda *a: None)


def test_align_without_punctuation_and_with_numbers_written_differently():
    sents = ["You hand over one thousand dollars.", "The bank lends it out.", "It earns seven percent."]
    ws = words_of("you hand over $1,000 the bank lends it out it earns 7%")
    assert draft.align(sents, ws) == [(0, 0), (1, 4), (2, 9)]


def test_draft_uses_script_sentences_when_the_transcript_has_no_punctuation(tmp_path):
    folder = make_folder(tmp_path, {1: "first part of it second part here third part now"})
    (folder / "script.md").write_text("# Chapter 1: A\nFirst part of it. Second part here. Third part now.\n")
    d = json.loads(draft.draft(folder, log=lambda *a: None).read_text())
    assert [s["from"] for s in d["scenes"]] == ["start", "second part here third", "third part now"]
    shots = (folder / "Shot list.txt").read_text().splitlines()
    assert shots[3] == "Scene 002  (ch.1, 0:02)  Second part here."
