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
    assert mid.getpixel((5, 5))[3] == 0
    assert mid.getpixel((72, 97))[:3] == gfx.RED and mid.getpixel((72, 97))[3] > 200
    assert mid.getpixel((90, 72))[3] > 200


def test_fades_in_and_out(fonts):
    lb = label("name", "Gavrilo Princip", "A 19-year-old student")
    first, mid, last = (gfx.render_frame(lb, f, 120, fonts) for f in (0, 60, 119))
    a = lambda im: im.getpixel((72, 990))[3]
    assert a(first) < a(mid) and a(last) < a(mid)


def test_stat_card_is_centred(fonts):
    mid = gfx.render_frame(label("stat", "≈ 9,000,000", "SOLDIERS KILLED"), 60, 120, fonts)
    assert mid.getpixel((960, 320))[3] > 200 and mid.getpixel((200, 540))[3] == 0


def test_file_name_has_no_ampersand():
    assert gfx.file_name(label("name", "Salt & Pepper"), 3) == "GFX N03 - Salt and Pepper.mov"


def special(type_, text, **kw):
    base = dict(type=type_, text=text, sub="", kicker="", items=[], reveal="", reveal_sub="")
    base.update(kw)
    return SimpleNamespace(**base)


def test_list_rows_appear_one_by_one(fonts):
    lb = special("list", "DECLARATIONS OF WAR", items=[{"date": "28 JUL", "text": "Austria-Hungary → Serbia"},
                                                       {"date": "1 AUG", "text": "Germany → Russia"}])
    row1 = (1250, 540 - (120 + 92 * 2 + 30) // 2 + 135)   # inside the first row's red date
    before = gfx.render_frame(lb, 20, 300, fonts, reveals=[60, 120])
    after = gfx.render_frame(lb, 80, 300, fonts, reveals=[60, 120])
    assert before.getpixel(row1)[:3] != after.getpixel(row1)[:3]
    assert gfx.frame_state(3, 80, 300, [60, 120]) == ((1.0, 1.0), (1.0, 1.0), (0.0, 0.0))


def test_plate_reveal_and_end_screen(fonts):
    plate = special("plate", "A III 118", reveal="ARMISTICE · 11 · 11 · 18", reveal_sub="THE DAY THE WAR WOULD END")
    early = gfx.render_frame(plate, 30, 300, fonts, reveals=[150])
    late = gfx.render_frame(plate, 200, 300, fonts, reveals=[150])
    assert early.getpixel((960, 450))[3] == 255 and early.getpixel((700, 737))[3] == 0
    assert late.getpixel((700, 737))[3] > 200
    end = gfx.render_frame(special("end", "THANKS FOR WATCHING"), 100, 360, fonts)
    assert end.getpixel((5, 5))[3] == 150 and end.getpixel((1310, 840))[:3] == gfx.RED
    assert gfx.file_name(special("end", "THANKS FOR WATCHING"), 1) == "GFX 99 - End Screen.mov"
