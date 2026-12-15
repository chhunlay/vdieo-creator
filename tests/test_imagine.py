import json

import pytest
from PIL import Image

from ytvc import imagine, story
from ytvc.errors import PackError


class FakeEngine:
    def __init__(self):
        self.calls = []

    def draw(self, prompt, seed, width=imagine.GEN_W, height=imagine.GEN_H):
        self.calls.append((prompt, seed))
        return Image.new("RGB", (width, height), (seed * 10 % 255, 80, 120))


@pytest.fixture
def ai_folder(tmp_path):
    raw = {"title": "AI Test", "chapters": [{"n": 1}], "ai_style": "oil painting",
           "scenes": [{"scene": 1, "chapter": 1, "from": "start", "ai": "A goldsmith's shop."},
                      {"scene": 2, "chapter": 1, "from": "then", "ai": {"prompt": "A busy market", "seed": 42}},
                      {"scene": 3, "chapter": 1, "from": "later"}]}
    (tmp_path / "story.json").write_text(json.dumps(raw))
    return tmp_path


def test_imagine_makes_full_hd_pictures_with_style_and_seed(ai_folder):
    eng = FakeEngine()
    written, skipped = imagine.imagine(ai_folder, eng, log=lambda *a: None)
    assert [f.name for f in written] == ["Scene 1.jpg", "Scene 2.jpg"] and skipped == []
    assert eng.calls == [("A goldsmith's shop. oil painting", 1), ("A busy market. oil painting", 42)]
    assert Image.open(written[0]).size == (1920, 1080)
    log = (ai_folder / "Pack Media" / "AI pictures.txt").read_text()
    assert "Scene 2  seed 42" in log and "A busy market. oil painting" in log


def test_imagine_never_replaces_a_scene_file(ai_folder):
    Image.new("RGB", (10, 10)).save(ai_folder / "Scene 1.jpg")
    eng = FakeEngine()
    written, skipped = imagine.imagine(ai_folder, eng, log=lambda *a: None)
    assert [f.name for f in written] == ["Scene 2.jpg"] and skipped == [1]
    assert Image.open(ai_folder / "Scene 1.jpg").size == (10, 10)


def test_imagine_only_and_nothing_to_do(ai_folder):
    eng = FakeEngine()
    written, _ = imagine.imagine(ai_folder, eng, only={2}, log=lambda *a: None)
    assert [f.name for f in written] == ["Scene 2.jpg"]
    with pytest.raises(PackError, match="No scene has an \"ai\" entry among \\[3\\]"):
        imagine.imagine(ai_folder, eng, only={3})


def test_default_style_and_finish_crop():
    assert imagine.prompt_for("A ship", None) == f"A ship. {imagine.DEFAULT_STYLE}"
    im = imagine.finish(Image.new("RGB", (1000, 1000)))
    assert im.size == (1920, 1080)


@pytest.mark.parametrize("ai, msg", [
    ("", "needs a prompt"), ({"seed": 3}, "needs a prompt"), ({"prompt": "x", "steps": 9}, "doesn't use steps"),
    ({"prompt": "x", "seed": "big"}, "seed must be a whole number")])
def test_story_checks_ai(tmp_path, ai, msg):
    raw = {"title": "T", "chapters": [{"n": 1}], "scenes": [{"scene": 4, "chapter": 1, "from": "start", "ai": ai}]}
    (tmp_path / "story.json").write_text(json.dumps(raw))
    with pytest.raises(PackError, match=f"Scene 4: .*{msg}"):
        story.load(tmp_path / "story.json")


def test_story_refuses_anim_and_ai_together(tmp_path):
    raw = {"title": "T", "chapters": [{"n": 1}], "scenes": [
        {"scene": 1, "chapter": 1, "from": "start", "ai": "x", "anim": {"type": "title", "text": "Hi"}}]}
    (tmp_path / "story.json").write_text(json.dumps(raw))
    with pytest.raises(PackError, match="Scene 1: give it \"anim\" or \"ai\", not both"):
        story.load(tmp_path / "story.json")
