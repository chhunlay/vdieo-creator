from types import SimpleNamespace

import pytest

from ytvc import gfx


def label(type_, text, sub=""):
    return SimpleNamespace(type=type_, text=text, sub=sub)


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
