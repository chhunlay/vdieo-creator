"""`ytvc build`: story.json + the checked pack -> a new `<title> vN.xml` and its text files."""
import json
import shutil
from collections import defaultdict
from pathlib import Path

from . import audio, gfx, media, outputs, story as story_mod, transcript, xmeml
from .errors import PackError
from .pack import PACK, safe_name
from .timeline import layout as make_layout

AUDIO_EXT = (".mp3", ".wav", ".m4a", ".aif", ".aiff")
DEFAULT_LIBRARY = Path.home() / "Documents/Youtube/Library"
# graphics that share a track (and a K01, K02 ... number): V2 dates, V3 names, V4 specials, V5 end screen
GFX_GROUP = {"date": "date", "name": "name", "stat": "special", "list": "special", "plate": "special", "end": "end"}


def find_asset(pack_dir, library, kind, name):
    """
    Finds a music track or sound effect by name, copying it from the shared library into the pack.

    Parameters:
    pack_dir (Path): The story's "Pack Media" folder.
    library (Path): Shared library with Music/ and SFX/.
    kind (str): "Music" or "SFX".
    name (str): File name without extension, as written in story.json.

    Returns:
    tuple[Path, int]: The file inside the pack and its length in frames.
    """
    local = pack_dir / kind
    for folder in (local, Path(library) / kind):
        for ext in AUDIO_EXT:
            f = folder / f"{name}{ext}"
            if f.exists():
                if folder != local:
                    local.mkdir(exist_ok=True)
                    dst = local / safe_name(f.name)
                    if not dst.exists():
                        shutil.copy2(f, dst)
                    f = dst
                return f, media.probe(f)["frames"]
    raise PackError(f"{'Music track' if kind == 'Music' else 'Sound effect'} \"{name}\" not found in "
                    f"{local} or {Path(library) / kind}")



def load_catalog(library):
    """The library's catalog.json ({"music": {name: {"artist": ...}}}), or an empty one."""
    f = Path(library) / "catalog.json"
    try:
        return json.loads(f.read_text()) if f.exists() else {}
    except json.JSONDecodeError as e:
        raise PackError(f"{f} is not valid JSON (line {e.lineno}): {e.msg}") from None


def fill_artists(st, pack_dir, library, warnings):
    """Give every music entry an artist for the credits: story.json, then the catalog, then the file's tags."""
    catalog = load_catalog(library).get("music", {})
    for m in st.music:
        if not m.artist:
            m.artist = catalog.get(m.track, {}).get("artist")
        if not m.artist:
            m.artist = media.tag(find_asset(pack_dir, library, "Music", m.track)[0], "artist")
        if not m.artist:
            m.artist = "Unknown artist"
            warnings.append(f"Music \"{m.track}\": artist unknown; add it to the library catalog.json or story.json, "
                            "and fix the credits file.")


def scene_file(pack_dir, n):
    for ext in (".jpg", ".png", ".mp4"):
        f = pack_dir / f"Scene {n:03d}{ext}"
        if f.exists():
            return f
    raise PackError(f"Scene {n}: no file \"Scene {n:03d}.jpg\" in {PACK} (run `ytvc check`, or fix story.json).")


def load_chapters(folder, numbers):
    """Voiceover file, length and transcript for each chapter in story.json."""
    pack_dir = folder / PACK
    files, frames, transcripts = {}, {}, {}
    for n in numbers:
        f = next((pack_dir / f"Chapter {n}{e}" for e in AUDIO_EXT if (pack_dir / f"Chapter {n}{e}").exists()), None)
        if not f:
            raise PackError(f"Chapter {n}: no voiceover in {PACK} (run `ytvc check`).")
        tj = pack_dir / "Transcript" / f"Chapter {n}.json"
        if not tj.exists():
            raise PackError(f"Chapter {n}: no transcript yet (run `ytvc listen`).")
        files[n], frames[n], transcripts[n] = f, media.probe(f)["frames"], transcript.load(tj)
    return files, frames, transcripts


def spoken(words, chapter_start, start, end):
    """The words whose start falls inside [start, end) frames of the timeline."""
    return " ".join(w.text for w in words if start <= chapter_start + round(w.start * media.FPS) < end)


def make_placeholder(pack_dir, p, text, fonts, warnings):
    """Pack Media/Placeholders/Scene NNN.jpg; an existing one is reused (Premiere may have imported it)."""
    out_dir = pack_dir / "Placeholders"
    out_dir.mkdir(exist_ok=True)
    f = out_dir / f"Scene {p.item.scene:03d}.jpg"
    if not f.exists():
        gfx.placeholder(p.item.scene, text, f, fonts)
    warnings.append(f"Scene {p.item.scene}: no picture yet, using a placeholder card.")
    return f


def build(folder, library=DEFAULT_LIBRARY, log=print, placeholders=False):
    """
    Builds the next version of the timeline and its files; never overwrites an earlier version.

    Parameters:
    folder (Path): The story folder (holds story.json and "Pack Media").
    library (Path): Shared Music/SFX library.
    log (callable): Progress output.
    placeholders (bool): Use a numbered placeholder card for a scene that has no picture yet.

    Returns:
    tuple[Path, list[str]]: The new XML and warnings for the editor.
    """
    folder = Path(folder)
    pack_dir = folder / PACK
    if not pack_dir.exists():
        raise PackError(f"No \"{PACK}\" folder yet: run `ytvc check` first.")
    st = story_mod.load(folder / "story.json")
    files, ch_frames, transcripts = load_chapters(folder, [c.n for c in st.chapters])
    lay = make_layout(st, transcripts, ch_frames)
    warnings = []
    fill_artists(st, pack_dir, library, warnings)

    n = outputs.next_version(folder, st.title)
    seq = f"{st.title} v{n}"
    log(f"Building {seq} ({lay.total / media.FPS / 60:.1f} min)")

    scenes = []
    for p in lay.scenes:
        try:
            f = scene_file(pack_dir, p.item.scene)
        except PackError:
            if not placeholders:
                raise
            words = transcripts[p.item.chapter][0]
            text = spoken(words, lay.chapter_start[p.item.chapter], p.start, p.end)
            f = make_placeholder(pack_dir, p, text, gfx.ensure_fonts(), warnings)
        info = media.probe(f)
        clip = xmeml.Clip(f"Scene {p.item.scene:03d}", f, p.start, p.end)
        if info["frames"] is None:
            clip.motion = audio.motion(p.motion, info["width"], info["height"])
        else:
            clip.motion = audio.motion("still", info["width"], info["height"], cover=1.0)
            if info["frames"] < p.end - p.start:
                warnings.append(f"Scene {p.item.scene} video is {info['frames'] / 30:.1f} s but its slot is "
                                f"{(p.end - p.start) / 30:.1f} s: a gap will show (add a picture after it).")
        scenes.append(clip)

    gfx_dir = folder / f"GFX v{n}"
    by_type = defaultdict(list)
    if lay.labels:
        gfx_dir.mkdir()
        fonts = gfx.ensure_fonts()
        count = defaultdict(int)
        for p in lay.labels:
            group = GFX_GROUP[p.item.type]
            count[group] += 1
            out = gfx_dir / gfx.file_name(p.item, count[group])
            gfx.render(p.item, out, p.end - p.start, fonts, p.reveals)
            by_type[group].append(xmeml.Clip(out.stem, out, p.start, p.end))
        log(f"Rendered {len(lay.labels)} graphics into {gfx_dir.name}")

    voice = [xmeml.Clip(f"Chapter {c}", files[c], lay.chapter_start[c], lay.chapter_end[c]) for c in sorted(files)]
    music = audio.music_clips(st, lay, lambda name: find_asset(pack_dir, library, "Music", name))
    sfx = audio.sfx_clips(lay, lambda name: find_asset(pack_dir, library, "SFX", name))

    video_tracks = [scenes] + [lane for g in ("date", "name", "special", "end") for lane in audio.lanes(by_type[g])]
    audio_tracks = [voice] + [lane for lane in music if lane] + audio.lanes(sfx)
    xml = xmeml.write(folder / f"{seq}.xml", seq, lay.total, video_tracks, audio_tracks)

    (folder / f"{seq}.changes.txt").write_text(outputs.changes_txt(st.changes))
    used = list(dict.fromkeys((m.track, m.artist) for m in st.music))
    credit = outputs.credits(used, bool(st.sfx))
    (folder / outputs.CREDITS_FILE).write_text(credit)
    (folder / f"{seq} description.txt").write_text(outputs.description(st, lay, credit))
    caps = folder / "Captions"
    caps.mkdir(exist_ok=True)
    (caps / f"{seq}.srt").write_text(outputs.srt(transcripts, lay.chapter_start))
    return xml, warnings
