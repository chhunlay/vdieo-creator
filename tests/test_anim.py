import json
import subprocess

import pytest

cairo = pytest.importorskip("cairo")

from PIL import Image  # noqa: E402

from ytvc import media, story, transcript  # noqa: E402
from ytvc.anim import render, spec  # noqa: E402
from ytvc.anim.draw import FPS, H, W  # noqa: E402
from ytvc.anim.icons import ICONS, icon  # noqa: E402
from ytvc.anim.scenes import SCENES  # noqa: E402
from ytvc.errors import PackError  # noqa: E402
from ytvc.transcript import Word  # noqa: E402

SAMPLES = {
    "title": {"type": "title", "text": "How Banks Make Money", "sub": "In 5 minutes"},
    "icons": {"type": "icons", "title": "Where it goes", "items": [{"icon": "house", "label": "Rent"},
                                                                   {"icon": "cart", "label": "Food"}]},
    "flow": {"type": "flow", "items": [{"icon": "person", "label": "You"}, {"icon": "bank", "label": "Bank"},
                                       {"icon": "house", "label": "Borrower"}]},
    "compare": {"type": "compare", "left": {"icon": "piggy", "label": "Savings", "value": "1%"},
                "right": {"icon": "card", "label": "Loans", "value": "7%"}},
    "bars": {"type": "bars", "prefix": "$", "items": [{"label": "2000", "value": 120}, {"label": "2024", "value": 340.5}]},
    "counter": {"type": "counter", "value": 1000000, "prefix": "$", "label": "created from nothing", "icon": "coin"},
    "person": {"type": "person", "say": "Wait, where did my money go?", "mood": "surprised", "icon": "cash"},
    "pie": {"type": "pie", "items": [{"label": "Loans", "value": 90}, {"label": "Cash", "value": 10, "color": "red"}]},
    "timeline": {"type": "timeline", "items": [{"date": "1694", "label": "Bank of England"},
                                               {"date": "1971", "label": "End of gold standard", "icon": "gold"}]},
    "place": {"type": "place", "icon": "bank", "title": "The bank", "bg": "night"},
}


def frame_image(spec_, t, dur=6.0):
    rev = [0.3 + i * 0.8 for i in range(len(spec.parts(spec_)))]
    data = render.draw_frame((spec_, dur, rev, t))
    return Image.frombuffer("RGBA", (W, H), data, "raw", "BGRA", 0, 1).convert("RGB")


def test_every_scene_type_has_a_sample_and_draws():
    assert set(SAMPLES) == set(SCENES) == set(spec.TYPES)
    for name, s in SAMPLES.items():
        spec.validate(s, name)
        first, late = frame_image(s, 0.0), frame_image(s, 5.5)
        assert late.size == (W, H)
        colours = late.resize((96, 54)).getcolors(10000)
        assert colours is None or len(colours) > 20, name          # a real picture, not a flat fill
        assert first.tobytes() != late.tobytes(), name             # it moves


def test_every_icon_draws_inside_its_box():
    assert set(ICONS) == set(spec.ICON_NAMES)
    for name in ICONS:
        surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 300, 300)
        icon(cairo.Context(surf), name, 150, 150, 200)
        surf.flush()
        im = Image.frombuffer("RGBA", (300, 300), bytes(surf.get_data()), "raw", "BGRA", 0, 1)
        box = im.getbbox()
        assert box, name
        assert box[0] >= 20 and box[1] >= 20 and box[2] <= 280 and box[3] <= 280, (name, box)


@pytest.mark.parametrize("bad, msg", [
    ({"items": []}, "needs a \"type\""),
    ({"type": "wiggle"}, "unknown animation type \"wiggle\""),
    ({"type": "title"}, "needs \"text\""),
    ({"type": "title", "text": "x", "colour": "red"}, "doesn't use colour"),
    ({"type": "icons", "items": [{"icon": "unicorn"}]}, "unknown icon \"unicorn\""),
    ({"type": "icons", "items": [{"icon": "coin"}] * 6}, "takes 1-5 items, not 6"),
    ({"type": "bars", "items": [{"label": "a", "value": "lots"}]}, "\"value\" must be a number"),
    ({"type": "pie", "items": [{"label": "a", "value": 1, "color": "pink"}, {"label": "b", "value": 2}]},
     "unknown color \"pink\""),
    ({"type": "person", "mood": "bored"}, "unknown mood \"bored\""),
    ({"type": "title", "text": "x", "bg": "space"}, "unknown bg \"space\""),
])
def test_validate_names_the_problem(bad, msg):
    with pytest.raises(PackError, match="Scene 3") as e:
        spec.validate(bad, "Scene 3")
    assert msg in str(e.value)


def test_story_json_checks_anim(tmp_path):
    raw = {"title": "T", "chapters": [{"n": 1}],
           "scenes": [{"scene": 1, "chapter": 1, "from": "start", "anim": {"type": "title", "text": "Hi"}},
                      {"scene": 2, "chapter": 1, "from": "go", "anim": {"type": "nope"}}]}
    (tmp_path / "story.json").write_text(json.dumps(raw))
    with pytest.raises(PackError, match="Scene 2: unknown animation type"):
        story.load(tmp_path / "story.json")
    raw["scenes"].pop()
    (tmp_path / "story.json").write_text(json.dumps(raw))
    assert story.load(tmp_path / "story.json").scenes[0].anim["text"] == "Hi"


def test_reveals_follow_spoken_phrases_or_spread_out():
    words = [Word(w, i * 0.5, i * 0.5 + 0.4) for i, w in enumerate("first we save then the bank lends it".split())]
    s = {"type": "flow", "items": [{"icon": "person"}, {"icon": "bank", "at": "the bank"}, {"icon": "house"}]}
    # scene runs from 1.0 s to 4.0 s of a chapter starting at frame 30
    rev = render.reveals(s, 30 + 30, 30 + 120, words, 30, "Scene 1")
    assert rev[1] == pytest.approx(1.0)                     # "the" starts at 2.0 s -> 1.0 s into the scene
    assert rev[0] == pytest.approx(0.3) and rev[2] == pytest.approx(3.0 * 0.55)
    s["items"][1]["at"] = "first we"                          # spoken before the scene starts
    with pytest.raises(PackError, match="Scene 1: \"first we\" is not spoken during this scene"):
        render.reveals(s, 60, 150, words, 30, "Scene 1")


@pytest.fixture
def anim_folder(tmp_path):
    folder = tmp_path / "Story"
    pack = folder / "Pack Media"
    (pack / "Transcript").mkdir(parents=True)
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=d=3", "-ar", "48000", "-ac", "2",
                    str(pack / "Chapter 1.wav")], check=True)
    words = [Word(t, i * 0.5, i * 0.5 + 0.4) for i, t in enumerate("Banks lend your money out.".split())]
    transcript.save(pack / "Transcript" / "Chapter 1.json", words, [])
    raw = {"title": "Anim Test", "chapters": [{"n": 1}], "end_hold": 0,
           "scenes": [{"scene": 1, "chapter": 1, "from": "start"},
                      {"scene": 2, "chapter": 1, "from": "your money",
                       "anim": {"type": "icons", "items": [{"icon": "cash", "label": "Money", "at": "out"}]}}]}
    (folder / "story.json").write_text(json.dumps(raw))
    return folder


def test_animate_writes_timed_scene_video_and_never_replaces_it(anim_folder):
    written, skipped = render.animate(anim_folder, log=lambda *a: None)
    out = anim_folder / "Scene 2.mp4"
    assert written == [out] and skipped == []
    info = media.probe(out)
    assert (info["width"], info["height"]) == (W, H)
    assert info["frames"] == pytest.approx((3.0 - 1.0 + render.TAIL) * FPS, abs=2)   # 1.0 s -> end of voice
    before = out.read_bytes()
    written, skipped = render.animate(anim_folder, log=lambda *a: None)
    assert written == [] and skipped == [2] and out.read_bytes() == before


def test_animate_preview_writes_stills_only(anim_folder):
    written, _ = render.animate(anim_folder, preview=True, log=lambda *a: None)
    assert [f.name for f in written] == ["Scene 002.jpg"]
    assert Image.open(written[0]).size == (W * 3 // 2, H // 2)
    assert not (anim_folder / "Scene 2.mp4").exists()


def test_animate_without_anim_scenes_says_so(anim_folder):
    with pytest.raises(PackError, match="No scene has an \"anim\" entry among \\[1\\]"):
        render.animate(anim_folder, only={1}, log=lambda *a: None)


def test_untimed_parts_keep_their_order_around_timed_ones():
    words = [Word(w, i * 0.5, i * 0.5 + 0.4) for i, w in enumerate("one two three four five six seven eight".split())]
    s = {"type": "bars", "items": [{"label": "a", "value": 1}, {"label": "b", "value": 2},
                                   {"label": "c", "value": 3, "at": "seven"}, {"label": "d", "value": 4}]}
    rev = render.reveals(s, 0, 150, words, 0, "Scene 1")       # 5 s scene, "seven" at 3.0 s
    assert rev[2] == pytest.approx(3.0)
    assert rev == sorted(rev) and rev[0] == pytest.approx(0.3) and rev[0] < rev[1] < 3.0 < rev[3] < 5.0


def test_thumbnails_make_three_designs_and_keep_old_sets(anim_folder):
    from ytvc.anim import thumb
    first = thumb.make(anim_folder)
    assert [f.name for f in first] == [f"Anim Test thumbnail v1 {x}.jpg" for x in "ABC"]
    for f in first:
        im = Image.open(f)
        assert im.size == (1280, 720) and f.stat().st_size < 2_000_000
    assert [f.name for f in thumb.make(anim_folder)][0] == "Anim Test thumbnail v2 A.jpg"
    assert all(f.exists() for f in first)


def test_thumbnail_settings_default_to_title_and_first_icon(anim_folder):
    from ytvc.anim import thumb
    st = story.load(anim_folder / "story.json")
    assert thumb.settings(st) == {"text": "Anim Test", "highlight": "Test", "icon": "cash", "mood": "surprised"}


@pytest.mark.parametrize("bad, msg", [({"icon": "unicorn"}, "unknown icon"), ({"mood": "bored"}, "unknown mood"),
                                      ({"font": "x"}, "doesn't use font"), ("big", "must be an object")])
def test_validate_thumbnail(bad, msg):
    with pytest.raises(PackError, match=msg):
        spec.validate_thumbnail(bad)


def test_labels_shrink_to_fit_instead_of_dropping_words():
    from ytvc.anim.scenes import fit_lines
    size, lines = fit_lines("Keeps the economy moving", 46, 380, 2)
    assert " ".join(lines) == "Keeps the economy moving" and len(lines) <= 2 and size < 46
    assert fit_lines("Short", 46, 380, 2) == (46, ["Short"])


def test_portrait_frame_fills_the_tall_frame():
    from ytvc.anim import render
    data = render.draw_portrait_frame(({"type": "title", "text": "Hi"}, 3.0, [0.3], 1.0))
    assert len(data) == 1080 * 1920 * 4
