"""Command line: read a playlist, edit it, write it back, measure the difference.

Exit codes: 0 when the command did what it said, 1 when a file could not be read
or an edit was refused, 2 for a usage mistake.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import benchmark, report
from .editor import PlaylistEditor, PlaylistError
from .m3u import M3UError, parse_m3u, render_m3u
from .track import TrackError, format_duration


def _read(path: str) -> list:
    file = Path(path)
    if not file.exists():
        raise M3UError(f"{path} does not exist")
    if file.is_dir():
        raise M3UError(f"{path} is a folder, not a playlist")
    try:
        data = file.read_bytes()
    except OSError as error:
        raise M3UError(f"{path} cannot be read: {error.strerror or error}") from None
    return parse_m3u(data)


def _target(editor: PlaylistEditor, value: str) -> str:
    """--remove and --move take either a 1-based number or a track id."""
    if value.isdigit():
        position = int(value) - 1
        if position < 0 or position >= len(editor):
            raise PlaylistError(f"there is no track at position {value} in a playlist of {len(editor)}")
        return editor.ids()[position]
    return value


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="run_playlist.py",
        description="Edit an .m3u playlist in place, and measure why the structure matters.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    show = sub.add_parser("show", help="print a playlist with numbers and the total length")
    show.add_argument("file")
    show.add_argument("--limit", type=int, default=None, help="show only the first N tracks")

    edit = sub.add_parser("edit", help="remove, move or shuffle tracks and write the result")
    edit.add_argument("file")
    edit.add_argument("--remove", action="append", default=[], metavar="ID|POSITION")
    edit.add_argument(
        "--move",
        action="append",
        default=[],
        metavar="FROM:TO",
        help="move a track: --move 3:1 moves the third track to the top, positions count from 1",
    )
    edit.add_argument("--shuffle", type=int, default=None, metavar="SEED")
    edit.add_argument("--out", required=True)
    edit.add_argument("--dry-run", action="store_true", help="say what would change and write nothing")

    bench = sub.add_parser("bench", help="time a middle removal on a list and on a linked list")
    bench.add_argument("--size", type=int, default=100000)
    bench.add_argument("--repeats", type=int, default=200)

    return parser


def _do_show(args: argparse.Namespace) -> int:
    editor = PlaylistEditor(_read(args.file))
    for line in report.playlist_lines(editor, args.limit):
        print(line)
    print(report.total_line(editor))
    return 0


def _do_edit(args: argparse.Namespace) -> int:
    editor = PlaylistEditor(_read(args.file))
    before = len(editor)
    changes = []

    for value in args.remove:
        track = editor.remove(_target(editor, value))
        changes.append(f"removed {track.track_id}")
    for value in args.move:
        if ":" not in value:
            raise PlaylistError(f"--move wants ID:POSITION, not {value!r}")
        track_id, _, position = value.rpartition(":")
        if not position.lstrip("-").isdigit():
            raise PlaylistError(f"--move wants a number after the colon, not {position!r}")
        target = int(position) - 1
        resolved = _target(editor, track_id)
        if editor.move(resolved, target):
            changes.append(f"moved {resolved} to {target + 1}")
        else:
            changes.append(f"{resolved} was already at {target + 1}")
    if args.shuffle is not None:
        changes.append("shuffled" if editor.shuffle(args.shuffle) else "the shuffle changed nothing")

    for line in changes:
        print(line)
    print(report.total_line(editor))

    if args.dry_run:
        print(f"dry run: nothing written (the playlist had {before} tracks)")
        return 0

    Path(args.out).write_text(render_m3u(editor.tracks()), encoding="utf-8")
    print(f"wrote {args.out} ({len(editor)} tracks, {format_duration(editor.total_seconds())})")
    return 0


def _do_bench(args: argparse.Namespace) -> int:
    removal = benchmark.measure_removal(args.size, args.repeats)
    lookup = benchmark.measure_lookup(args.size)
    for line in report.bench_lines([removal], [lookup]):
        print(line)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "show":
            return _do_show(args)
        if args.command == "edit":
            return _do_edit(args)
        return _do_bench(args)
    except (M3UError, TrackError, PlaylistError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    except OSError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
