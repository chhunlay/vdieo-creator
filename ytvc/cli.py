"""The `ytvc` command: check, listen, voice, draft, animate, imagine, build, short, thumbnail, feedback."""
import argparse
import sys
from pathlib import Path

from . import __version__, build, draft, feedback, imagine, pack, short, story, transcript, voice
from .errors import PackError


def cmd_check(args):
    warnings = pack.check(args.folder)
    print(f"Pack ready in \"{args.folder / pack.PACK}\" (contact sheet: Contact sheet.jpg)")
    for w in warnings:
        print(f"  ! {w}")


def cmd_listen(args):
    pack_dir = args.folder / pack.PACK
    chapters = sorted((f for f in pack_dir.glob("Chapter *.*") if pack.chapter_number(f.name)),
                      key=lambda f: pack.chapter_number(f.name))
    if not chapters:
        raise PackError("No chapter voiceovers in Pack Media: run `ytvc check` first.")
    out_dir = pack_dir / "Transcript"
    out_dir.mkdir(exist_ok=True)
    for f in chapters:
        n = pack.chapter_number(f.name)
        out = out_dir / f"Chapter {n}.json"
        if out.exists() and not args.force:
            print(f"Chapter {n}: already transcribed")
            continue
        print(f"Chapter {n}: transcribing...", flush=True)
        words, silences = transcript.transcribe(f, out, args.model)
        (out_dir / f"Chapter {n}.txt").write_text(transcript.readable(words))
        print(f"Chapter {n}: {len(words)} words, {len(silences)} pauses")


def cmd_voice(args):
    made = voice.make(args.folder, force=args.force)
    print(f"Voiceover ready ({len(made)} chapter(s) made). Next: ytvc draft" if made else "Nothing to do.")


def cmd_draft(args):
    draft.draft(args.folder)
    print("Next: edit story.json (labels, sounds, music), then ytvc build --placeholders")


def cmd_animate(args):
    try:
        from .anim import render
    except ImportError:
        raise PackError("Animation needs pycairo: run  .venv/bin/pip install -e \".[anim]\"") from None
    written, skipped = render.animate(args.folder, preview=args.preview, only=set(args.only) or None)
    if args.preview:
        print(f"{len(written)} preview(s) in \"{pack.PACK}/{render.PREVIEWS}\"")
        return
    print(f"{len(written)} scene(s) animated." + (" Next: ytvc check, then ytvc build" if written else ""))
    if skipped:
        print(f"  Skipped (already have a file; give the scene a new number to redo it): "
              f"{', '.join(map(str, skipped))}")


def cmd_imagine(args):
    written, skipped = imagine.imagine(args.folder, only=set(args.only) or None)
    print(f"{len(written)} AI picture(s) made." + (" Next: ytvc check, then ytvc build" if written else ""))
    if skipped:
        print(f"  Skipped (already have a file; give the scene a new number to redo it): "
              f"{', '.join(map(str, skipped))}")


def cmd_build(args):
    xml, warnings = build.build(args.folder, args.library, placeholders=args.placeholders)
    print(f"Done: {xml.name}")
    print("In Premiere: Claude Updater -> tick the new version -> Load latest.")
    for w in warnings:
        print(f"  ! {w}")


def cmd_short(args):
    st = story.load(args.folder / "story.json")
    if not st.shorts:
        raise PackError("story.json has no \"shorts\" yet: add {\"title\", \"chapter\", \"from\", \"to\"} entries.")
    for k in args.only or range(1, len(st.shorts) + 1):
        xml, warnings = short.build_short(args.folder, k, args.library)
        print(f"Done: {xml.name}")
        for w in warnings:
            print(f"  ! {w}")
    print("In Premiere: Claude Updater -> tick the new Short -> Load latest.")


def cmd_thumbnail(args):
    try:
        from .anim import thumb
    except ImportError:
        raise PackError("Thumbnails need pycairo: run  .venv/bin/pip install -e \".[anim]\"") from None
    for f in thumb.make(args.folder):
        print(f"Thumbnail: Thumbnails/{f.name}")


def cmd_feedback(args):
    print(feedback.summary(args.folder))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ytvc", description="Story pack -> Premiere Pro timeline.")
    ap.add_argument("--version", action="version", version=f"ytvc {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn, help_ in (("check", cmd_check, "copy and fix the pack, make a contact sheet"),
                            ("listen", cmd_listen, "transcribe the chapter voiceovers"),
                            ("voice", cmd_voice, "speak script.md with the free voice and transcribe it"),
                            ("draft", cmd_draft, "write a first story.json and shot list"),
                            ("animate", cmd_animate, "draw the scenes that have an \"anim\" entry"),
                            ("imagine", cmd_imagine, "make free AI pictures for scenes with \"ai\""),
                            ("build", cmd_build, "build the next <title> vN.xml from story.json"),
                            ("short", cmd_short, "build vertical Shorts from story.json \"shorts\""),
                            ("thumbnail", cmd_thumbnail, "make three thumbnail designs"),
                            ("feedback", cmd_feedback, "show the newest Premiere markers / edits")):
        p = sub.add_parser(name, help=help_)
        p.add_argument("folder", type=Path, help="the story folder")
        p.set_defaults(fn=fn)
        if name == "listen":
            p.add_argument("--model", type=Path, default=transcript.DEFAULT_MODEL)
            p.add_argument("--force", action="store_true", help="transcribe again")
        if name == "voice":
            p.add_argument("--force", action="store_true", help="speak every chapter again")
        if name == "imagine":
            p.add_argument("--only", type=int, nargs="*", default=[], help="scene numbers to do")
        if name == "animate":
            p.add_argument("--preview", action="store_true", help="still previews instead of videos")
            p.add_argument("--only", type=int, nargs="*", default=[], help="scene numbers to do")
        if name == "short":
            p.add_argument("--library", type=Path, default=build.DEFAULT_LIBRARY)
            p.add_argument("--only", type=int, nargs="*", default=[], help="short numbers to build")
        if name == "build":
            p.add_argument("--library", type=Path, default=build.DEFAULT_LIBRARY)
            p.add_argument("--placeholders", action="store_true", help="placeholder cards for missing scenes")
    args = ap.parse_args(argv)
    args.folder = args.folder.expanduser().resolve()
    if not args.folder.is_dir():
        print(f"Problem: folder not found: {args.folder}", file=sys.stderr)
        return 1
    try:
        args.fn(args)
    except PackError as e:
        print(f"Problem: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
