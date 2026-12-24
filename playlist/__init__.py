"""A playlist editor built on a linked list.

One operation is the reason the structure exists: taking a track out of the
middle. On a Python list that shifts everything after it; on a linked list it is
two pointers, and the track is gone. The rest of the package exists to make that
usable: stable ids, an undo history, a real benchmark, and reading and writing
the .m3u files music players already use.
"""

from .track import Track, TrackError, format_duration
from .linked import LinkedList, Node
from .editor import (
    PlaylistEditor,
    Op,
    PlaylistError,
    UnknownTrack,
    DuplicateTrack,
    PositionOutOfRange,
    NothingToUndo,
    NothingToRedo,
)
from .m3u import parse_m3u, render_m3u, M3UError

__all__ = [
    "Track",
    "TrackError",
    "format_duration",
    "LinkedList",
    "Node",
    "PlaylistEditor",
    "Op",
    "PlaylistError",
    "UnknownTrack",
    "DuplicateTrack",
    "PositionOutOfRange",
    "NothingToUndo",
    "NothingToRedo",
    "parse_m3u",
    "render_m3u",
    "M3UError",
]
