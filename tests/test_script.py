import pytest

from ytvc import script
from ytvc.errors import PackError

TEXT = """---
title: The Churning of the Ocean of Milk
voice: bm_fable
speed: 1.0
---
# Chapter 1: The Gods Grow Weak
Long ago, the gods had grown weak.
They needed amrita.

So they made a deal.

# Chapter 2: A Dangerous Deal
The demons agreed.
"""


def test_front_matter_chapters_and_paragraphs(tmp_path):
    p = tmp_path / "script.md"
    p.write_text(TEXT)
    s = script.parse(p)
    assert (s.title, s.voice, s.speed) == ("The Churning of the Ocean of Milk", "bm_fable", 1.0)
    assert [(c.n, c.title) for c in s.chapters] == [(1, "The Gods Grow Weak"), (2, "A Dangerous Deal")]
    assert s.chapters[0].paragraphs == ["Long ago, the gods had grown weak. They needed amrita.",
                                        "So they made a deal."]


def test_defaults_without_front_matter(tmp_path):
    folder = tmp_path / "05. Icarus"
    folder.mkdir()
    (folder / "script.md").write_text("# Chapter 1: Wings\nHe flew.\n")
    s = script.parse(folder / "script.md")
    assert (s.title, s.voice, s.speed) == ("Icarus", "bm_george", 0.95)


def test_script_without_chapters_is_an_error(tmp_path):
    (tmp_path / "script.md").write_text("Just some text.\n")
    with pytest.raises(PackError, match="Chapter"):
        script.parse(tmp_path / "script.md")


def test_ampersand_in_title_is_an_error(tmp_path):
    (tmp_path / "script.md").write_text("---\ntitle: Gods & Demons\n---\n# Chapter 1: A\nB.\n")
    with pytest.raises(PackError, match="&"):
        script.parse(tmp_path / "script.md")
