import subprocess
import xml.etree.ElementTree as ET
from types import SimpleNamespace

import pytest
from PIL import Image

from ytvc import audio, xmeml
from ytvc.timeline import Layout, Placed
from ytvc.xmeml import Clip


@pytest.fixture
def files(tmp_path):
    pic = tmp_path / "Scene 001.jpg"
    Image.new("RGB", (1376, 768), "gray").save(pic)
    wav = tmp_path / "Splash.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=d=2", "-ar", "48000", "-ac", "2", str(wav)],
                   check=True)
    return pic, wav


def test_overlapping_sounds_get_two_lanes():
    a, b, c = Clip("a", "x", 0, 50), Clip("b", "x", 30, 60), Clip("c", "x", 55, 90)
    assert [[x.name for x in lane] for lane in audio.lanes([a, b, c])] == [["a", "c"], ["b"]]


def test_motion_covers_frame_and_zooms():
    m = audio.motion("zoom_in", 1376, 768)
    assert m["scale"][0] == pytest.approx(1080 / 768 * 110, rel=1e-3)
    assert m["scale"][1] > m["scale"][0]


def test_music_repeats_and_fades():
    story = SimpleNamespace(music=[SimpleNamespace(track="T", artist="Kevin MacLeod", chapters=[1], level=0.1)])
    lay = Layout({1: 0}, {1: 250}, 250, 300, [], [], [])
    lanes = audio.music_clips(story, lay, lambda name: ("t.mp3", 200))
    pieces = lanes[0]
    assert [(p.start, p.end) for p in pieces] == [(0, 200), (200, 300)]
    assert pieces[0].level_keys[:2] == [(0, 0.0), (45, 0.1)]
    assert pieces[-1].level_keys[-1] == (100, 0.0)


def test_xml_parses_describes_each_file_once_and_clamps(tmp_path, files):
    pic, wav = files
    v = [Clip("Scene 001", pic, 0, 90, motion=audio.motion("pan_left", 1376, 768)),
         Clip("Scene 001", pic, 90, 150)]
    a = [Clip("Splash", wav, 10, 500, level=0.5, level_keys=[(0, 0.5)])]
    out = xmeml.write(tmp_path / "Test v1.xml", "Test v1", 150, [v], [a])
    root = ET.parse(out).getroot()
    assert root.find("sequence/name").text == "Test v1"
    files_full = [f for f in root.iter("file") if f.find("name") is not None]
    assert sorted(f.get("id") for f in files_full) == ["f-1", "f-2"]
    still = next(f for f in files_full if f.find("name").text == "Scene 001.jpg")
    assert still.find("duration").text == "90"            # longest use
    assert still.find("media/video/samplecharacteristics/width").text == "1376"
    sound = next(c for c in root.iter("clipitem") if c.find("name").text == "Splash")
    assert sound.find("end").text == "70" and sound.find("out").text == "60"   # 2 s file clamps the clip
    assert "file://localhost/" in still.find("pathurl").text and " " not in still.find("pathurl").text
    keys = [k.find("when").text for k in root.find(".//clipitem").iter("keyframe")]
    assert keys[:2] == ["0", "90"]
