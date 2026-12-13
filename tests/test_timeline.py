import json

import pytest

from ytvc import story as story_mod
from ytvc import timeline
from ytvc.errors import PackError
from ytvc.transcript import Word


def words(text, step=0.5):
    return [Word(t, i * step, i * step + step) for i, t in enumerate(text.split())]


CH1 = words("the car turned left and the car stopped dead don’t move")


def make_story(tmp_path, **over):
    data = {"title": "Test", "chapters": [{"n": 1, "title": "One"}, {"n": 2, "title": "Two"}],
            "scenes": [{"scene": 1, "chapter": 1, "from": "start"}], "music": []}
    data.update(over)
    p = tmp_path / "story.json"
    p.write_text(json.dumps(data))
    return story_mod.load(p)


def test_find_phrase_after_previous_scene():
    first = timeline.find_phrase(CH1, "the car", after=0)
    second = timeline.find_phrase(CH1, "the car", after=first + 1)
    assert (first, second) == (0, 5)


def test_find_phrase_curly_apostrophe_and_case():
    assert timeline.find_phrase(CH1, "Don't Move", after=0) == 9


def test_find_phrase_missing_names_phrase():
    with pytest.raises(PackError, match="flying saucer"):
        timeline.find_phrase(CH1, "flying saucer", after=0)


def test_cut_snaps_to_middle_of_pause_before_word():
    w = [Word("a", 0.0, 1.0), Word("b", 1.6, 2.0)]
    assert timeline.cut_time(w, 1, [(1.1, 1.5)]) == pytest.approx(1.3)


def test_cut_without_pause_goes_on_word_start():
    w = [Word("a", 0.0, 1.0), Word("b", 1.6, 2.0)]
    assert timeline.cut_time(w, 1, [(5.0, 6.0)]) == 1.6


def test_layout_scenes_are_contiguous_and_end_after_hold(tmp_path):
    st = make_story(tmp_path, end_hold=2, chapter_gap=1, scenes=[
        {"scene": 1, "chapter": 1, "from": "start"},
        {"scene": 2, "chapter": 1, "from": "the car stopped"},
        {"scene": 3, "chapter": 2, "from": "start"},
        {"scene": 4, "chapter": 2, "from": "hello"}])
    tr = {1: (CH1, []), 2: (words("well hello there"), [])}
    lay = timeline.layout(st, tr, {1: 180, 2: 60})
    assert lay.chapter_start == {1: 0, 2: 210}
    starts = [p.start for p in lay.scenes]
    assert starts == [0, 75, 210, 225]
    assert [p.end for p in lay.scenes] == [75, 210, 225, 210 + 60 + 60]
    assert lay.total == 330
    assert [p.motion for p in lay.scenes] == ["zoom_in", "pan_right", "zoom_out", "pan_left"]


def test_label_with_repeated_phrase_needs_nth(tmp_path):
    st = make_story(tmp_path, labels=[{"type": "date", "text": "X", "chapter": 1, "at": "the car"}])
    with pytest.raises(PackError, match="2 times"):
        timeline.layout(st, {1: (CH1, []), 2: ([], [])}, {1: 180, 2: 30})
    st = make_story(tmp_path, labels=[{"type": "date", "text": "X", "chapter": 1, "at": "the car", "nth": 2,
                                      "dur": 2}])
    ev = timeline.layout(st, {1: (CH1, []), 2: ([], [])}, {1: 180, 2: 30}).labels[0]
    assert (ev.start, ev.end) == (75, 135)


def test_story_rejects_unknown_label_type(tmp_path):
    with pytest.raises(PackError, match="label type"):
        make_story(tmp_path, labels=[{"type": "banner", "text": "X", "chapter": 1, "at": "x"}])


def test_list_rows_appear_on_their_phrases_and_end_screen_sits_at_the_end(tmp_path):
    st = make_story(tmp_path, end_hold=12, labels=[
        {"type": "list", "text": "DECLARATIONS", "chapter": 1, "at": "turned left", "dur": 4,
         "items": [{"date": "1", "text": "A", "at": "stopped dead"}, {"date": "2", "text": "B", "delay": 3}]},
        {"type": "plate", "text": "A 118", "chapter": 1, "at": "dead", "dur": 3, "reveal": "END",
         "reveal_at": "move"},
        {"type": "end", "dur": 10}])
    lay = timeline.layout(st, {1: (CH1, []), 2: ([], [])}, {1: 180, 2: 30})
    lst, plate, end = lay.labels
    assert (lst.start, lst.reveals) == (30, [105 - 30, 90])
    assert plate.reveals == [150 - 120]
    assert (end.start, end.end) == (lay.total - 300, lay.total)


def test_list_row_outside_the_graphic_is_an_error(tmp_path):
    st = make_story(tmp_path, labels=[{"type": "list", "text": "L", "chapter": 1, "at": "turned left", "dur": 1,
                                       "items": [{"text": "late", "at": "move"}]}])
    with pytest.raises(PackError, match="outside"):
        timeline.layout(st, {1: (CH1, []), 2: ([], [])}, {1: 180, 2: 30})
