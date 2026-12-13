"""`ytvc feedback`: the newest notes the Claude Updater panel saved, as a short readable list."""
import json
from pathlib import Path

from .errors import PackError


def _clock(sec):
    sec = int(sec)
    return f"{sec // 60}:{sec % 60:02d}"


def _newest(folder, kind):
    files = sorted(Path(folder, "Feedback").glob(f"* {kind} *.json"), key=lambda p: p.stat().st_mtime)
    return files[-1] if files else None


def markers_text(data):
    lines = [f"Markers from \"{data.get('sequence', '?')}\" ({len(data.get('markers', []))}):"]
    for m in data.get("markers", []):
        under = ", ".join(f"{c['track']} {c['name']}" for c in m.get("clips", []))
        note = " / ".join(x for x in (m.get("name"), m.get("comment")) if x) or "(no comment)"
        lines.append(f"[{_clock(m['time'])}] {note}" + (f"  (under: {under})" if under else ""))
    return "\n".join(lines)


def edits_text(data):
    clips = data.get("clips", [])
    lines = [f"Hand edits in \"{data.get('sequence', '?')}\" ({len(clips)} clips):"]
    for c in sorted(clips, key=lambda c: (c["track"], c["start"])):
        lines.append(f"{c['track']} {_clock(c['start'])}-{_clock(c['end'])} {c['name']} (in {c.get('in', 0):.2f}s)")
    return "\n".join(lines)


def summary(folder):
    """
    Reads the newest markers and "my edits" files from <story folder>/Feedback.

    Parameters:
    folder (Path): The story folder (the panel's edits folder).

    Returns:
    str: Plain text, markers first.
    """
    parts = []
    for kind, fmt in (("markers", markers_text), ("my edits", edits_text)):
        f = _newest(folder, kind)
        if f:
            parts.append(f"{f.name}\n" + fmt(json.loads(f.read_text())))
    if not parts:
        raise PackError("No feedback yet: in Premiere, add markers and click \"Send feedback\" in Claude Updater.")
    return "\n\n".join(parts)
