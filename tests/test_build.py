import json
import subprocess
import xml.etree.ElementTree as ET
from types import SimpleNamespace
from urllib.parse import unquote

import pytest
from PIL import Image

from ytvc import build, feedback, outputs, transcript
from ytvc.errors import PackError
from ytvc.timeline import Layout
from ytvc.transcript import Word


def tone(path, secs):
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"sine=d={secs}", "-ar", "48000", "-ac", "2",
                    str(path)], check=True)


@pytest.fixture
def story_folder(tmp_path):
    folder, lib = tmp_path / "Story", tmp_path / "Library"
    pack = folder / "Pack Media"
    (pack / "Transcript").mkdir(parents=True)
    (lib / "Music").mkdir(parents=True)
    (lib / "SFX").mkdir()
    tone(pack / "Chapter 1.wav", 4)
    tone(lib / "Music" / "Calm.mp3", 2)
    tone(lib / "SFX" / "Splash.wav", 1)
    for n in (1, 2):
        Image.new("RGB", (1376, 768), "gray").save(pack / f"Scene {n:03d}.jpg")
    words = [Word(t, i * 0.5, i * 0.5 + 0.4) for i, t in enumerate("A man fell into the river.".split())]
    transcript.save(pack / "Transcript" / "Chapter 1.json", words, [(0.9, 1.0)])
    story = {"title": "Test Story", "chapters": [{"n": 1, "title": "The Fall"}], "end_hold": 1,
             "scenes": [{"scene": 1, "chapter": 1, "from": "start"}, {"scene": 2, "chapter": 1, "from": "fell"}],
             "labels": [{"type": "name", "text": "The Man", "chapter": 1, "at": "a man", "dur": 1}],
             "sfx": [{"name": "Splash", "chapter": 1, "at": "river"}],
             "music": [{"track": "Calm", "chapters": [1]}], "changes": ["First cut"]}
    (folder / "story.json").write_text(json.dumps(story))
    return folder, lib


def test_build_writes_v1_then_v2_without_touching_v1(story_folder):
    folder, lib = story_folder
    xml1, _ = build.build(folder, lib, log=lambda *a: None)
    before = xml1.read_bytes()
    xml2, _ = build.build(folder, lib, log=lambda *a: None)
    assert (xml1.name, xml2.name) == ("Test Story v1.xml", "Test Story v2.xml")
    assert xml1.read_bytes() == before
    root = ET.parse(xml2).getroot()
    for url in (p.text for p in root.iter("pathurl")):
        assert url.startswith("file://localhost/")
    names = [c.find("name").text for c in root.iter("clipitem")]
    assert names[:2] == ["Scene 001", "Scene 002"] and "GFX N01 - The Man" in names and "Splash" in names
    assert (folder / "GFX v2" / "GFX N01 - The Man.mov").exists()
    assert (folder / "Pack Media" / "Music" / "Calm.mp3").exists()
    assert (folder / "Test Story v2.changes.txt").read_text() == "- First cut\n"
    assert (folder / "Test Story v2 description.txt").read_text().startswith("0:00 The Fall")
    assert "\"Calm\"" in (folder / outputs.CREDITS_FILE).read_text()


def test_missing_scene_file_names_the_scene(story_folder):
    folder, lib = story_folder
    (folder / "Pack Media" / "Scene 002.jpg").unlink()
    with pytest.raises(PackError, match="Scene 2"):
        build.build(folder, lib, log=lambda *a: None)


def test_next_version_counts_xml_and_gfx_folders(tmp_path):
    (tmp_path / "My Story v1.xml").write_text("")
    (tmp_path / "My Story v2.xml").write_text("")
    (tmp_path / "GFX v3").mkdir()
    assert outputs.next_version(tmp_path, "My Story") == 4


def test_srt_chunks_and_timeline_offset():
    words = [Word(t, i * 0.5, i * 0.5 + 0.4) for i, t in enumerate("On a sunny Sunday morning in 1914,".split())]
    text = outputs.srt({1: (words, []), 2: ([Word("Hello.", 0.0, 0.5)], [])}, {1: 0, 2: 300})
    cues = text.strip().split("\n\n")
    assert cues[0] == "1\n00:00:00,000 --> 00:00:01,900\nOn a sunny Sunday"
    assert cues[1].endswith("morning in 1914,")
    assert cues[2].split("\n")[1].startswith("00:00:10,000")


def test_description_starts_at_zero():
    st = SimpleNamespace(chapters=[SimpleNamespace(n=1, title="Intro"), SimpleNamespace(n=2, title="War")])
    lay = Layout({1: 0, 2: 1830}, {1: 1800, 2: 3000}, 3000, 3300, [], [], [])
    assert outputs.description(st, lay, "credits").startswith("0:00 Intro\n1:01 War\n\ncredits")


def test_feedback_markers_summary(tmp_path):
    (tmp_path / "Feedback").mkdir()
    data = {"sequence": "Test v1", "markers": [{"time": 37.2, "end": 37.2, "name": "", "comment": "Too long",
                                                "clips": [{"track": "V1", "name": "Scene 012"}]}]}
    (tmp_path / "Feedback" / "Test v1 markers 2026-12-13 10-00-00.json").write_text(json.dumps(data))
    assert "[0:37] Too long  (under: V1 Scene 012)" in feedback.summary(tmp_path)


def test_artist_comes_from_library_catalog(story_folder):
    folder, lib = story_folder
    (lib / "catalog.json").write_text(json.dumps({"music": {"Calm": {"file": "Calm.mp3", "artist": "Asher Fulero"}}}))
    xml, warnings = build.build(folder, lib, log=lambda *a: None)
    credit = (folder / outputs.CREDITS_FILE).read_text()
    assert "\"Calm\" Asher Fulero" in credit and "Kevin MacLeod" not in credit
    assert "Calm - Asher Fulero" in xml.read_text()


def test_unknown_artist_is_a_warning(story_folder):
    folder, lib = story_folder
    _, warnings = build.build(folder, lib, log=lambda *a: None)
    assert any("Calm" in w and "artist" in w for w in warnings)


def test_missing_scene_stops_the_build_unless_placeholders(story_folder):
    folder, lib = story_folder
    (folder / "Pack Media" / "Scene 002.jpg").unlink()
    with pytest.raises(PackError, match="Scene 2"):
        build.build(folder, lib, log=lambda *a: None)
    xml, warnings = build.build(folder, lib, log=lambda *a: None, placeholders=True)
    card = folder / "Pack Media" / "Placeholders" / "Scene 002.jpg"
    assert card.exists() and Image.open(card).size == (1920, 1080)
    assert "Scene 2: no picture yet, using a placeholder card." in warnings
    assert any(unquote(p.text or "").endswith("Placeholders/Scene 002.jpg") for p in ET.parse(xml).getroot().iter("pathurl"))
    assert build.spoken(transcript.load(folder / "Pack Media" / "Transcript" / "Chapter 1.json")[0], 0, 30, 999) \
        == "fell into the river."
