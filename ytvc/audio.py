"""Music beds per chapter, sound effects on key words, and motion for the scene pictures."""
from .xmeml import Clip

FADE = 45            # 1.5 s music fade in/out
SFX_TAIL = 9         # fade a trimmed sound over its last 0.3 s
COVER = 1.10         # pictures overscan so pans never show an edge
ZOOM = 1.08
PAN = 0.025


def lanes(clips):
    """Stack clips onto as few tracks as possible with no overlap inside a track (greedy, by start)."""
    out = []
    for c in sorted(clips, key=lambda c: (c.start, c.end)):
        for lane in out:
            if lane[-1].end <= c.start:
                lane.append(c)
                break
        else:
            out.append([c])
    return out


def music_clips(story, layout, find):
    """
    One faded music bed per story.json music entry, covering its chapters; repeats the track if it is short.

    The entry that covers the last chapter also covers the end hold. Entries alternate between two lanes.

    Parameters:
    story (Story): Parsed story.json.
    layout (Layout): Placed timeline.
    find (callable): track name -> (Path, frames).

    Returns:
    list[list[Clip]]: Two music lanes.
    """
    last_chapter = max(layout.chapter_start)
    lanes_ = [[], []]
    for k, m in enumerate(story.music):
        s = layout.chapter_start[min(m.chapters)]
        e = layout.total if last_chapter in m.chapters else layout.chapter_end[max(m.chapters)]
        path, length = find(m.track)
        t, pieces = s, []
        while t < e:
            piece = Clip(f"{m.track} - {m.artist}", path, t, min(e, t + length), level=m.level)
            pieces.append(piece)
            t = piece.end
        for p in pieces:
            p.level_keys = [(0, m.level), (p.end - p.start, m.level)]
        first, last = pieces[0], pieces[-1]
        first.level_keys[0] = (0, 0.0)
        first.level_keys.insert(1, (min(FADE, first.end - first.start), m.level))
        last.level_keys[-1] = (last.end - last.start, 0.0)
        last.level_keys.insert(-1, (max(0, last.end - last.start - FADE), m.level))
        for p in pieces:
            p.level_keys = sorted(set(p.level_keys))
        lanes_[k % 2].extend(pieces)
    return lanes_


def sfx_clips(layout, find):
    """Sound effects on their words; `dur` trims a long sound with a short fade at the cut."""
    clips = []
    for p in layout.sfx:
        path, length = find(p.item.name)
        end = min(p.end, p.start + length) if p.end else p.start + length
        c = Clip(p.item.name, path, p.start, end, level=p.item.level)
        if end - p.start < length:
            c.level_keys = [(0, p.item.level), (max(0, end - p.start - SFX_TAIL), p.item.level),
                            (end - p.start, 0.0)]
        clips.append(c)
    return clips


def motion(kind, width, height, cover=COVER):
    """Basic Motion values (Premiere scale %, centre offset) for one picture so it covers 1920x1080 and moves."""
    base = max(1920 / width, 1080 / height) * 100 * cover
    if kind == "zoom_in":
        return {"scale": (base, base * ZOOM), "center": ((0, 0), (0, 0))}
    if kind == "zoom_out":
        return {"scale": (base * ZOOM, base), "center": ((0, 0), (0, 0))}
    if kind == "pan_right":
        return {"scale": (base, base), "center": ((PAN, 0), (-PAN, 0))}
    if kind == "pan_left":
        return {"scale": (base, base), "center": ((-PAN, 0), (PAN, 0))}
    return {"scale": (base, base), "center": ((0, 0), (0, 0))}

