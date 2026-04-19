"""babel-if CLI — Treaty of Babel metadata extractor."""
from __future__ import annotations
import argparse
import sys
from pathlib import Path

from babel_if import BabelStory
from babel_if.ifiction import validate_ifiction


def _story_from_args(path: str) -> BabelStory:
    p = Path(path)
    if not p.exists():
        print(f"Error: file not found: {path}", file=sys.stderr)
        sys.exit(1)
    return BabelStory(p)


def cmd_ifid(args: argparse.Namespace) -> None:
    story = _story_from_args(args.file)
    ifid = story.ifid
    if ifid:
        print(ifid)
    else:
        print("(unknown)", file=sys.stderr)
        sys.exit(1)


def cmd_format(args: argparse.Namespace) -> None:
    story = _story_from_args(args.file)
    fmt = story.format
    if fmt:
        print(fmt)
    else:
        print("(unknown)", file=sys.stderr)
        sys.exit(1)


def cmd_meta(args: argparse.Namespace) -> None:
    story = _story_from_args(args.file)
    meta = story.metadata
    if meta:
        print(meta)
    else:
        print("(no metadata)", file=sys.stderr)
        sys.exit(1)


def cmd_cover(args: argparse.Namespace) -> None:
    story = _story_from_args(args.file)
    cover = story.cover
    if cover is None:
        print("(no cover art)", file=sys.stderr)
        sys.exit(1)

    # Determine output filename
    ifid = story.ifid or "cover"
    # Detect format from magic bytes
    if cover[:4] == b"\x89PNG":
        ext = ".png"
    else:
        ext = ".jpg"
    outpath = Path(f"{ifid}{ext}")
    outpath.write_bytes(cover)
    print(f"Cover written to {outpath}")


def cmd_identify(args: argparse.Namespace) -> None:
    story = _story_from_args(args.file)
    fmt = story.format or "(unknown)"
    ifid = story.ifid or "(unknown)"
    print(f"Format: {fmt}")
    print(f"IFID:   {ifid}")


def cmd_verify(args: argparse.Namespace) -> None:
    story = _story_from_args(args.file)
    meta = story.metadata
    if not meta:
        print("No metadata to verify.", file=sys.stderr)
        sys.exit(1)
    errors = validate_ifiction(meta)
    if errors:
        for e in errors:
            print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    else:
        print("iFiction metadata is valid.")


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="babel-if",
        description="Treaty of Babel metadata extractor for interactive fiction files.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    for cmd, fn, help_text in [
        ("ifid",     cmd_ifid,     "Print the IFID"),
        ("format",   cmd_format,   "Print the format name"),
        ("meta",     cmd_meta,     "Print the iFiction metadata XML"),
        ("cover",    cmd_cover,    "Extract cover art to a file"),
        ("identify", cmd_identify, "Print format and IFID"),
        ("verify",   cmd_verify,   "Validate the iFiction metadata"),
    ]:
        p = sub.add_parser(cmd, help=help_text)
        p.add_argument("file", help="Story file path")
        p.set_defaults(func=fn)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
