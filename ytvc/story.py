"""story.json: the edit decisions Claude writes for one video (scenes per sentence, labels, sounds, music)."""
import json
from dataclasses import dataclass, field
from pathlib import Path

from .anim import spec as anim_spec
from .errors import PackError

LABEL_TYPES = ("date", "name", "stat", "list", "plate", "end")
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
    anim: dict | None = None         # drawn by `ytvc animate` (see ytvc/anim/spec.py)
    ai: dict | str | None = None     # AI picture prompt for `ytvc imagine`: "text" or {"prompt", "seed"}


@dataclass
class Label:
    type: str
    text: str = ""
    chapter: int | None = None       # not used by "end" (it sits at the very end)
    at: str | None = None
    sub: str = ""
    dur: float = 4.0
    offset: float = 0.0
    nth: int | None = None
    kicker: str = ""                 # stat: small line above the big text
    items: list = field(default_factory=list)   # list: [{"date", "text", "at" | "delay"}]
    reveal: str = ""                 # plate: second line that appears later
    reveal_sub: str = ""
    reveal_at: str | None = None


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
class Short:
    title: str                       # shown at the top of the Short and used in its file name
    chapter: int
    start: str                       # story.json "from": first words of the Short
    end: str                         # story.json "to": last words of the Short
    music: bool = True               # use the chapter's music bed
    changes: list = field(default_factory=list)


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
    shorts: list[Short] = field(default_factory=list)
    thumbnail: dict | None = None    # {"text", "highlight", "icon", "mood"} for `ytvc thumbnail`
    ai_style: str | None = None      # style words added to every AI picture prompt


def _make(cls, raw, where):
    try:
        return cls(**raw)
    except TypeError as e:
        raise PackError(f"story.json {where}: {e}") from None


def _check_ai(sc):
    where = f"Scene {sc.scene}"
    if sc.anim is not None:
        raise PackError(f"{where}: give it \"anim\" or \"ai\", not both.")
    ai = sc.ai
    if isinstance(ai, dict):
        extra = set(ai) - {"prompt", "seed"}
        if extra:
            raise PackError(f"{where}: \"ai\" doesn't use {', '.join(sorted(extra))} (use prompt, seed).")
        if not isinstance(ai.get("seed", 0), int):
            raise PackError(f"{where}: \"ai\" seed must be a whole number.")
        ai = ai.get("prompt")
    if not isinstance(ai, str) or not ai.strip():
        raise PackError(f"{where}: \"ai\" needs a prompt (what the picture shows).")


def _short(raw, i):
    raw = dict(raw)
    for key in ("from", "to"):
        if key not in raw:
            raise PackError(f"story.json short {i} needs \"{key}\" (its first and last spoken words).")
    raw["start"], raw["end"] = raw.pop("from"), raw.pop("to")
    sh = _make(Short, raw, f"short {i}")
    if "&" in sh.title:
        raise PackError(f"Short {i} title can't contain \"&\" (Premiere import breaks): write \"and\".")
    return sh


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
        shorts=[_short(x, i) for i, x in enumerate(raw.get("shorts", []), 1)],
        thumbnail=raw.get("thumbnail"),
        ai_style=raw.get("ai_style"),
    )
    if "&" in st.title:
        raise PackError("The title can't contain \"&\" (Premiere import breaks): write \"and\".")
    for lb in st.labels:
        if lb.type not in LABEL_TYPES:
            raise PackError(f"Unknown label type \"{lb.type}\" for \"{lb.text}\" (use {', '.join(LABEL_TYPES)}).")
        if lb.type == "end":
            lb.text = lb.text or "THANKS FOR WATCHING"
            lb.dur = lb.dur if lb.dur != 4.0 else 12.0
            if not 5 <= lb.dur <= 20:
                raise PackError("End screen \"dur\" must be 5-20 s (YouTube's end screen limits).")
            continue
        if lb.chapter is None or not lb.at:
            raise PackError(f"Label \"{lb.text}\" needs \"chapter\" and \"at\".")
        if lb.type == "list" and not lb.items:
            raise PackError(f"List \"{lb.text}\" needs \"items\".")
        for it in lb.items:
            if not isinstance(it, dict) or "text" not in it:
                raise PackError(f"List \"{lb.text}\": every item needs \"text\" (and \"date\", \"at\" or \"delay\").")
    for sc in st.scenes:
        if sc.motion and sc.motion not in MOTIONS:
            raise PackError(f"Scene {sc.scene}: unknown motion \"{sc.motion}\" (use {', '.join(MOTIONS)}).")
        if sc.anim is not None:
            anim_spec.validate(sc.anim, f"Scene {sc.scene}")
        if sc.ai is not None:
            _check_ai(sc)
    if st.thumbnail is not None:
        anim_spec.validate_thumbnail(st.thumbnail)
    chapters = {c.n for c in st.chapters}
    for i, sh in enumerate(st.shorts, 1):
        if sh.chapter not in chapters:
            raise PackError(f"Short {i}: chapter {sh.chapter} is not in story.json \"chapters\".")
    return st
