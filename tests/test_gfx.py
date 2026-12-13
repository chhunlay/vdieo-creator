from types import SimpleNamespace

import pytest

from ytvc import gfx


def label(type_, text, sub=""):
    return SimpleNamespace(type=type_, text=text, sub=sub, kicker="", items=[], reveal="", reveal_sub="")


@pytest.fixture(scope="module")
def fonts():
    return gfx.ensure_fonts()


def test_date_pill_frame_size_alpha_and_position(fonts):
    lb = label("date", "SARAJEVO · 28 JUNE 1914")
    mid = gfx.render_frame(lb, 60, 120, fonts)
    assert mid.size == (1920, 1080) and mid.mode == "RGBA"
    assert mid.getpixel((1900, 1070))[3] == 0
    assert mid.getpixel((82, 93))[:3] == gfx.GOLD and mid.getpixel((82, 93))[3] == 255
    assert 0 < mid.getpixel((88, 124))[3] < 200          # soft shadow under the bar


def test_fades_in_and_out(fonts):
    lb = label("name", "Gavrilo Princip", "A 19-year-old student")
    first, mid, last = (gfx.render_frame(lb, f, 120, fonts) for f in (0, 60, 119))
    a = lambda im: im.getpixel((113, 900))[3]
    assert a(first) < a(mid) and a(last) < a(mid)


def test_stat_card_is_centred(fonts):
    mid = gfx.render_frame(label("stat", "≈ 9,000,000", "SOLDIERS KILLED"), 60, 120, fonts)
    assert mid.getpixel((5, 5)) == (0, 0, 0, gfx.DIM_ALPHA)               # the picture is darkened
    white = [x for x in range(0, 1920, 2) if mid.getpixel((x, 470))[:3] == gfx.WHITE]
    assert abs((white[0] + white[-1]) / 2 - 960) < 40


def test_file_name_has_no_ampersand():
    assert gfx.file_name(label("name", "Salt & Pepper"), 3) == "GFX N03 - Salt and Pepper.mov"


def special(type_, text, **kw):
    base = dict(type=type_, text=text, sub="", kicker="", items=[], reveal="", reveal_sub="")
    base.update(kw)
    return SimpleNamespace(**base)


def test_list_rows_appear_one_by_one(fonts):
    lb = special("list", "DECLARATIONS OF WAR", items=[{"date": "28 JUL", "text": "Austria-Hungary → Serbia"},
                                                       {"date": "1 AUG", "text": "Germany → Russia"}])
    top = 540 - (120 + 92 * 2 + 30) // 2 + 117                  # the first row's line
    gold = lambda im: sum(im.getpixel((x, y))[:3] == gfx.GOLD for x in range(1236, 1400, 2) for y in range(top, top + 40, 2))
    before = gfx.render_frame(lb, 20, 300, fonts, reveals=[60, 120])
    after = gfx.render_frame(lb, 80, 300, fonts, reveals=[60, 120])
    assert gold(before) == 0 and gold(after) > 20
    assert gfx.frame_state(3, 80, 300, [60, 120]) == ((1.0, 1.0), (1.0, 1.0), (0.0, 0.0))


def test_plate_reveal_and_end_screen(fonts):
    plate = special("plate", "A III 118", reveal="ARMISTICE · 11 · 11 · 18", reveal_sub="THE DAY THE WAR WOULD END")
    early = gfx.render_frame(plate, 30, 300, fonts, reveals=[150])
    late = gfx.render_frame(plate, 200, 300, fonts, reveals=[150])
    reveal_row = lambda im: max(im.getpixel((x, 730))[3] for x in range(500, 1420, 3))
    assert early.getpixel((960, 450))[3] == 255 and reveal_row(early) == 0
    assert reveal_row(late) == 255
    end = gfx.render_frame(special("end", "THANKS FOR WATCHING"), 100, 360, fonts)
    assert end.getpixel((5, 5))[3] == 150 and end.getpixel((1310, 840))[:3] == gfx.RED
    assert gfx.file_name(special("end", "THANKS FOR WATCHING"), 1) == "GFX 99 - End Screen.mov"


def test_list_with_a_long_title_keeps_a_margin(fonts):
    lb = special("list", "Make your money work for you", items=[{"text": "Pay your card bill in full"}])
    im = gfx.render_frame(lb, 100, 300, fonts, reveals=[10])
    gold_x = [x for x in range(1000, 1920) for y in range(470, 520, 4) if im.getpixel((x, y))[:3] == gfx.GOLD]
    assert gold_x and max(gold_x) <= 1920 - 60    # the title keeps a margin from the right edge
