import json
import subprocess
import xml.etree.ElementTree as ET

import pytest
from PIL import Image

from ytvc import gfx, media, short, story, transcript
from ytvc.errors import PackError
from ytvc.transcript import Word


def tone(path, secs):
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"sine=d={secs}", "-ar", "48000", "-ac", "2",
                    str(path)], check=True)


@pytest.fixture
def short_folder(tmp_path):
    folder, lib = tmp_path / "Story", tmp_path / "Library"
    pack = folder / "Pack Media"
    (pack / "Transcript").mkdir(parents=True)
    (lib / "Music").mkdir(parents=True)
    (lib / "SFX").mkdir()
    tone(pack / "Chapter 1.wav", 8)
    tone(lib / "Music" / "Calm.mp3", 20)
    tone(lib / "SFX" / "Pop.wav", 1)
    for n in (1, 2, 3):
        Image.new("RGB", (1920, 1080), (40 * n, 90, 160)).save(pack / f"Scene {n:03d}.jpg")
    words = [Word(t, i * 0.5, i * 0.5 + 0.4) for i, t in
             enumerate("Banks keep a little. They lend the rest, and earn the gap.".split())]
    transcript.save(pack / "Transcript" / "Chapter 1.json", words, [(1.9, 2.1)])
    raw = {"title": "Bank Test", "chapters": [{"n": 1}], "end_hold": 0,
           "scenes": [{"scene": 1, "chapter": 1, "from": "start"}, {"scene": 2, "chapter": 1, "from": "they lend"},
                      {"scene": 3, "chapter": 1, "from": "and earn"}],
           "sfx": [{"name": "Pop", "chapter": 1, "at": "gap"}],
           "music": [{"track": "Calm", "chapters": [1], "artist": "Kevin MacLeod"}],
           "shorts": [{"title": "Banks lend your money", "chapter": 1, "from": "they lend", "to": "the gap"}]}
    (folder / "story.json").write_text(json.dumps(raw))
    return folder, lib


def test_phrase_span_and_missing_phrase():
    words = [Word(t, i, i + 0.5) for i, t in enumerate("one two three, four two three".split())]
    assert short.phrase_span(words, "two three") == (1, 2)
    assert short.phrase_span(words, "two three", after=3) == (4, 5)
    with pytest.raises(PackError, match="Phrase not found in the voiceover: \"five\""):
        short.phrase_span(words, "five")


def test_caption_chunks_break_after_punctuation():
    words = [Word(t, 0, 0) for t in "Banks keep a little. They lend the rest".split()]
    assert short.chunks(words) == [[0, 1, 2], [3], [4, 5, 6], [7]]


def test_overlay_frame_marks_the_spoken_word_in_gold():
    words = [Word(t, 0, 0) for t in "they lend".split()]
    im = short.overlay_frame("Title", words, [0, 1], 1, gfx.ensure_fonts())
    assert im.size == (1080, 1920) and im.mode == "RGBA"
    band = im.crop((0, short.CAPTION_Y - 60, 1080, short.CAPTION_Y + 60))
    golds = [px for px in band.get_flattened_data() if px[3] == 255 and px[0] > 200 and px[2] < 120]
    assert golds, "the spoken word is drawn in gold"


def test_build_short_cuts_the_long_video_into_a_vertical_timeline(short_folder):
    folder, lib = short_folder
    xml, warnings = short.build_short(folder, 1, lib, log=lambda *a: None)
    assert xml.name == "Bank Test Short 1 v1.xml" and warnings == []
    root = ET.parse(xml).getroot()
    fmt = root.find(".//format/samplecharacteristics")
    assert (fmt.find("width").text, fmt.find("height").text) == ("1080", "1920")
    assert root.find("sequence/name").text == "Bank Test Short 1 v1"
    items = {c.find("name").text: c for c in root.iter("clipitem")}
    assert {"Scene 002", "Scene 003", "BG Scene 002", "BG Scene 003", "Title and captions", "Chapter 1",
            "Calm - Kevin MacLeod", "Pop"} <= set(items)
    assert "Scene 001" not in items
    voice = items["Chapter 1"]
    assert int(voice.find("in").text) == 60                     # cut in the pause 1.9-2.1 s before "They"
    total = int(root.find("sequence/duration").text)
    assert total == round((5.5 + 0.4 + short.END_PAD) * 30) - 60    # "gap." ends at 5.9 s
    fx = folder / "Shorts" / "Bank Test Short 1 v1"
    assert (fx / "BG Scene 002.jpg").exists()
    assert media.probe(fx / "Bank Test Short 1 v1 - Title and captions.mov")["frames"] == total
    assert (folder / "Bank Test Short 1 v1.changes.txt").read_text().startswith("- First cut:")
    assert "#Shorts" in (folder / "Bank Test Short 1 v1 description.txt").read_text()
    before = xml.read_bytes()
    xml2, _ = short.build_short(folder, 1, lib, log=lambda *a: None)
    assert xml2.name == "Bank Test Short 1 v2.xml" and xml.read_bytes() == before


def test_build_short_names_bad_entries(short_folder):
    folder, lib = short_folder
    with pytest.raises(PackError, match="there is no short 2"):
        short.build_short(folder, 2, lib)
    raw = json.loads((folder / "story.json").read_text())
    raw["shorts"][0]["to"] = "banks keep"                        # spoken before "they lend"
    (folder / "story.json").write_text(json.dumps(raw))
    with pytest.raises(PackError, match="Short 1: Phrase not found"):
        short.build_short(folder, 1, lib)
    del raw["shorts"][0]["to"]
    (folder / "story.json").write_text(json.dumps(raw))
    with pytest.raises(PackError, match="short 1 needs \"to\""):
        story.load(folder / "story.json")
    raw["shorts"][0].update({"to": "the gap", "chapter": 4})
    (folder / "story.json").write_text(json.dumps(raw))
    with pytest.raises(PackError, match="Short 1: chapter 4 is not in story.json"):
        story.load(folder / "story.json")
