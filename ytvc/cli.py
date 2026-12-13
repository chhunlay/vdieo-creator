"""The `ytvc` command: check, listen, build, feedback."""
import argparse
import sys
from pathlib import Path

from . import __version__, build, feedback, pack, transcript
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
        (out_dir / f"Chapter {n}.txt").write_text(readable(words))
        print(f"Chapter {n}: {len(words)} words, {len(silences)} pauses")


def readable(words):
    """One sentence per line with its start time, for writing story.json."""
    lines, cur = [], []
    for w in words:
        cur.append(w)
        if w.text[-1:] in ".?!":
            lines.append(f"[{cur[0].start:7.2f}] " + " ".join(x.text for x in cur))
            cur = []
    if cur:
        lines.append(f"[{cur[0].start:7.2f}] " + " ".join(x.text for x in cur))
    return "\n".join(lines) + "\n"


def cmd_build(args):
    xml, warnings = build.build(args.folder, args.library)
    print(f"Done: {xml.name}")
    print("In Premiere: Claude Updater -> tick the new version -> Load latest.")
    for w in warnings:
        print(f"  ! {w}")


def cmd_feedback(args):
    print(feedback.summary(args.folder))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ytvc", description="Story pack -> Premiere Pro timeline.")
    ap.add_argument("--version", action="version", version=f"ytvc {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn, help_ in (("check", cmd_check, "copy and fix the pack, make a contact sheet"),
                            ("listen", cmd_listen, "transcribe the chapter voiceovers"),
                            ("build", cmd_build, "build the next <title> vN.xml from story.json"),
                            ("feedback", cmd_feedback, "show the newest Premiere markers / edits")):
        p = sub.add_parser(name, help=help_)
        p.add_argument("folder", type=Path, help="the story folder")
        p.set_defaults(fn=fn)
        if name == "listen":
            p.add_argument("--model", type=Path, default=transcript.DEFAULT_MODEL)
            p.add_argument("--force", action="store_true", help="transcribe again")
        if name == "build":
            p.add_argument("--library", type=Path, default=build.DEFAULT_LIBRARY)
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
