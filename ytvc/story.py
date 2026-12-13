"""story.json: the edit decisions Claude writes for one video (scenes per sentence, labels, sounds, music)."""
import json
from dataclasses import dataclass, field
from pathlib import Path

from .errors import PackError

LABEL_TYPES = ("date", "name", "stat")
MOTIONS = ("zoom_in", "pan_right", "zoom_out", "pan_left", "still")


@dataclass
class Chapter:
    n: int
    title: str = ""


@dataclass
class SceneRef:
    scene: int
    chapter: int
    phrase: str
    motion: str | None = None


@dataclass
class Label:
    type: str
    text: str
    chapter: int
    at: str
    sub: str = ""
    dur: float = 4.0
    offset: float = 0.0
    nth: int | None = None


@dataclass
class Sfx:
    name: str
    chapter: int
    at: str
    level: float = 0.5
    offset: float = 0.0
    dur: float | None = None
    nth: int | None = None


@dataclass
class Music:
    track: str
    chapters: list[int]
    level: float = 0.08
    artist: str | None = None   # None: taken from the library catalog or the file's tags


@dataclass
class Story:
    title: str
    chapters: list[Chapter]
    scenes: list[SceneRef]
    labels: list[Label] = field(default_factory=list)
    sfx: list[Sfx] = field(default_factory=list)
    music: list[Music] = field(default_factory=list)
    chapter_gap: float = 0.0
    end_hold: float = 14.0
    changes: list[str] = field(default_factory=list)


def _make(cls, raw, where):
    try:
        return cls(**raw)
    except TypeError as e:
        raise PackError(f"story.json {where}: {e}") from None


def load(path):
    """
    Reads and checks story.json.

    Parameters:
    path (Path): The story.json file.

    Returns:
    Story: The parsed story.

    Raises:
    PackError: When the file is missing or a value is wrong (the message names the entry).
    """
    path = Path(path)
    if not path.exists():
        raise PackError(f"No story.json in {path.parent.name}: Claude writes it after `ytvc listen`.")
    try:
        raw = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        raise PackError(f"story.json is not valid JSON (line {e.lineno}): {e.msg}") from None
    for key in ("title", "chapters", "scenes"):
        if key not in raw:
            raise PackError(f"story.json needs \"{key}\"")
    scenes = []
    for i, s in enumerate(raw["scenes"], 1):
        s = dict(s)
        s["phrase"] = s.pop("from", "start")
        scenes.append(_make(SceneRef, s, f"scene entry {i}"))
    st = Story(
        title=raw["title"],
        chapters=[_make(Chapter, c, "chapter") for c in raw["chapters"]],
        scenes=scenes,
        labels=[_make(Label, x, f"label {i}") for i, x in enumerate(raw.get("labels", []), 1)],
        sfx=[_make(Sfx, x, f"sfx {i}") for i, x in enumerate(raw.get("sfx", []), 1)],
        music=[_make(Music, x, f"music {i}") for i, x in enumerate(raw.get("music", []), 1)],
        chapter_gap=float(raw.get("chapter_gap", 0)),
        end_hold=float(raw.get("end_hold", 14)),
        changes=list(raw.get("changes", [])),
    )
    if "&" in st.title:
        raise PackError("The title can't contain \"&\" (Premiere import breaks): write \"and\".")
    for lb in st.labels:
        if lb.type not in LABEL_TYPES:
            raise PackError(f"Unknown label type \"{lb.type}\" for \"{lb.text}\" (use {', '.join(LABEL_TYPES)}).")
    for sc in st.scenes:
        if sc.motion and sc.motion not in MOTIONS:
            raise PackError(f"Scene {sc.scene}: unknown motion \"{sc.motion}\" (use {', '.join(MOTIONS)}).")
    return st
