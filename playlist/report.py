"""Plain text for a terminal: the playlist, and the measurement table."""

from __future__ import annotations

from typing import Sequence

from .editor import PlaylistEditor
from .track import format_duration


def playlist_lines(editor: PlaylistEditor, limit: int | None = None) -> list[str]:
    """Numbered from 1, the way a person counts a list."""
    lines: list[str] = []
    tracks = editor.tracks()
    shown = tracks if limit is None else tracks[:limit]
    width = len(str(len(tracks))) if tracks else 1
    for number, track in enumerate(shown, 1):
        lines.append(f"{number:>{width}}. {track.label}  {track.length:>7}  {track.path}")
    if limit is not None and len(tracks) > limit:
        lines.append(f"... and {len(tracks) - limit} more")
    return lines


def total_line(editor: PlaylistEditor) -> str:
    count = len(editor)
    plural = "track" if count == 1 else "tracks"
    return f"{count} {plural}, {format_duration(editor.total_seconds())} in total"


def change_lines(ops: Sequence, lang: str = "en") -> list[str]:
    return [op.describe(lang) for op in ops]


def bench_lines(removal: Sequence[dict], lookup: Sequence[dict]) -> list[str]:
    lines = ["remove one item from the middle, then put it back:"]
    lines.append(f"  {'items':>9}  {'list us':>9}  {'linked us':>10}  {'list/linked':>11}")
    for row in removal:
        lines.append(
            f"  {row['size']:>9}  {row['list_us']:>9.3f}  {row['linked_us']:>10.3f}  {row['ratio']:>10.2f}x"
        )
    lines.append("")
    lines.append("find one id, which is what you need before you can remove it:")
    lines.append(f"  {'items':>9}  {'scan us':>9}  {'dict us':>9}  {'scan/dict':>10}")
    for row in lookup:
        lines.append(
            f"  {row['size']:>9}  {row['list_us']:>9.3f}  {row['dict_us']:>9.3f}  {row['ratio']:>9.1f}x"
        )
    return lines
