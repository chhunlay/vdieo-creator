"""Writes the FCP7 xmeml v4 timeline in the layout Premiere Pro 2024 imports (copied from the WWI v2 XML)."""
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape

from . import media

W, H = 1920, 1080
RATE = "<rate><timebase>30</timebase><ntsc>FALSE</ntsc></rate>"


@dataclass
class Clip:
    name: str
    path: Path
    start: int
    end: int
    in_: int = 0
    level: float | None = None                       # audio level (1.0 = 0 dB)
    level_keys: list[tuple[int, float]] = field(default_factory=list)  # (frames from clip start, level)
    motion: dict | None = None                       # {"scale": (a, b), "center": ((x, y), (x, y))}

    @property
    def out(self):
        return self.in_ + self.end - self.start


def clamp(clip, media_frames):
    """Cut a clip's end so it never asks for frames past the end of its file (Premiere drops such clips)."""
    if media_frames is not None and clip.out > media_frames:
        clip.end = clip.start + max(1, media_frames - clip.in_)
    return clip


def pathurl(path):
    return "file://localhost" + quote(str(Path(path).resolve()))


def _file(fid, path, info, duration, described):
    if fid in described:
        return f'<file id="{fid}"/>'
    described.add(fid)
    parts = []
    if info["has_video"]:
        parts.append(f"<video><samplecharacteristics><width>{info['width']}</width><height>{info['height']}</height>"
                     "</samplecharacteristics></video>")
    if info["has_audio"]:
        parts.append(f"<audio><samplecharacteristics><depth>16</depth><samplerate>{info['samplerate']}</samplerate>"
                     f"</samplecharacteristics><channelcount>{info['channels']}</channelcount></audio>")
    return (f'<file id="{fid}"><name>{escape(Path(path).name)}</name><pathurl>{pathurl(path)}</pathurl>{RATE}'
            f"<duration>{duration}</duration><media>{''.join(parts)}</media></file>")


def _motion(clip):
    m = clip.motion
    (s0, s1), ((x0, y0), (x1, y1)) = m["scale"], m["center"]
    a, b = clip.in_, clip.out
    return ('<filter><effect><name>Basic Motion</name><effectid>basic</effectid><effectcategory>motion'
            '</effectcategory><effecttype>motion</effecttype><mediatype>video</mediatype>'
            '<parameter authoringApp="PremierePro"><parameterid>scale</parameterid><name>Scale</name>'
            f'<valuemin>0</valuemin><valuemax>1000</valuemax><value>{s0:.3f}</value>'
            f'<keyframe><when>{a}</when><value>{s0:.3f}</value></keyframe>'
            f'<keyframe><when>{b}</when><value>{s1:.3f}</value></keyframe></parameter>'
            '<parameter authoringApp="PremierePro"><parameterid>center</parameterid><name>Center</name>'
            f'<value><horiz>{x0:.4f}</horiz><vert>{y0:.4f}</vert></value>'
            f'<keyframe><when>{a}</when><value><horiz>{x0:.4f}</horiz><vert>{y0:.4f}</vert></value></keyframe>'
            f'<keyframe><when>{b}</when><value><horiz>{x1:.4f}</horiz><vert>{y1:.4f}</vert></value></keyframe>'
            '</parameter></effect></filter>')


def _levels(clip):
    if clip.level is None:
        return ""
    keys = "".join(f"<keyframe><when>{clip.in_ + t}</when><value>{v:.5f}</value></keyframe>"
                   for t, v in clip.level_keys)
    return ('<filter><effect><name>Audio Levels</name><effectid>audiolevels</effectid><effectcategory>audiolevels'
            '</effectcategory><effecttype>audiolevels</effecttype><mediatype>audio</mediatype>'
            '<parameter authoringApp="PremierePro"><parameterid>level</parameterid><name>Level</name>'
            f'<valuemin>0</valuemin><valuemax>3.98109</valuemax><value>{clip.level:.5f}</value>{keys}'
            '</parameter></effect></filter>')


def write(path, seq_name, total, video_tracks, audio_tracks, width=W, height=H):
    """
    Writes the timeline XML; every file is fully described at its first use and referenced by id afterwards.

    Stills get a file duration as long as their longest use, so a picture reused as a stand-in still fits.

    Parameters:
    path (Path): The .xml to write.
    seq_name (str): Sequence name (equals the file name without .xml).
    total (int): Sequence length in frames.
    video_tracks (list[list[Clip]]): V1 first.
    audio_tracks (list[list[Clip]]): A1 first.
    width (int): Sequence frame width (1080 for a vertical Short).
    height (int): Sequence frame height.

    Returns:
    Path: The written file.
    """
    ids, longest = {}, {}
    for clip in (c for tr in video_tracks + audio_tracks for c in tr):
        key = str(Path(clip.path).resolve())
        ids.setdefault(key, f"f-{len(ids) + 1}")
        longest[key] = max(longest.get(key, 0), clip.out)
    described, n = set(), 0

    def clipitem(clip, kind):
        nonlocal n
        n += 1
        key = str(Path(clip.path).resolve())
        info = media.probe(clip.path)
        clamp(clip, info["frames"])
        duration = info["frames"] if info["frames"] is not None else longest[key]
        body = (f'<clipitem id="c-{n}"><name>{escape(clip.name)}</name><enabled>TRUE</enabled>{RATE}'
                f"<start>{clip.start}</start><end>{clip.end}</end><in>{clip.in_}</in><out>{clip.out}</out>"
                + _file(ids[key], clip.path, info, duration, described))
        if kind == "audio":
            body += "<sourcetrack><mediatype>audio</mediatype><trackindex>1</trackindex></sourcetrack>" + _levels(clip)
        elif clip.motion:
            body += _motion(clip)
        return body + "</clipitem>"

    def tracks(trs, kind):
        return "".join("<track>" + "".join(clipitem(c, kind) for c in sorted(tr, key=lambda c: c.start))
                       + "</track>" for tr in trs)

    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n<xmeml version="4"><sequence id="seq-1">'
           f"<name>{escape(seq_name)}</name><duration>{total}</duration>{RATE}<media><video><format>"
           f"<samplecharacteristics>{RATE}<width>{width}</width><height>{height}</height>"
           "<pixelaspectratio>square</pixelaspectratio></samplecharacteristics></format>"
           + tracks(video_tracks, "video") + "</video><audio><numOutputChannels>2</numOutputChannels>"
           + tracks(audio_tracks, "audio") + "</audio></media></sequence></xmeml>\n")
    Path(path).write_text(xml, encoding="utf-8")
    return Path(path)
