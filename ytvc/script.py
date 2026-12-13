"""script.md: the narration Claude writes, split into chapters and paragraphs."""
import re
from dataclasses import dataclass, field
from pathlib import Path

from .errors import PackError

DEFAULT_VOICE = "bm_george"
DEFAULT_SPEED = 0.95


@dataclass
class Chapter:
    n: int
    title: str
    paragraphs: list[str] = field(default_factory=list)

    @property
    def text(self):
        return "\n\n".join(self.paragraphs)


@dataclass
class Script:
    title: str
    voice: str
    speed: float
    chapters: list[Chapter]


def parse(path):
    """
    Reads script.md: optional `---` front matter (title, voice, speed), then `# Chapter N: Title` sections.

    Parameters:
    path (Path): The script.md file.

    Returns:
    Script: Title, voice settings and chapters with their paragraphs.

    Raises:
    PackError: Missing file, no chapters, an empty chapter or "&" in the title.
    """
    path = Path(path)
    if not path.exists():
        raise PackError(f"No script.md in {path.parent.name}.")
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    meta = {}
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip().lower()] = v.strip()
        text = text[m.end():]
    title = meta.get("title") or re.sub(r"^\d+\.\s*", "", path.parent.name)
    if "&" in title:
        raise PackError("The title can't contain \"&\" (Premiere import breaks): write \"and\".")
    try:
        speed = float(meta.get("speed", DEFAULT_SPEED))
    except ValueError:
        raise PackError(f"script.md: speed must be a number, not \"{meta['speed']}\".") from None

    chapters = []
    for head, body in re.findall(r"^#\s*Chapter\s*(\d+[^\n]*)\n(.*?)(?=^#\s*Chapter|\Z)", text, re.S | re.M | re.I):
        hm = re.match(r"(\d+)\s*[:.\-–]?\s*(.*)", head.strip())
        paragraphs = [" ".join(p.split()) for p in re.split(r"\n\s*\n", body.strip()) if p.strip()]
        if not paragraphs:
            raise PackError(f"script.md: Chapter {hm.group(1)} has no text.")
        chapters.append(Chapter(int(hm.group(1)), hm.group(2).strip(), paragraphs))
    if not chapters:
        raise PackError("script.md has no chapters: start each one with a line like \"# Chapter 1: Title\".")
    return Script(title, meta.get("voice", DEFAULT_VOICE), speed, chapters)
