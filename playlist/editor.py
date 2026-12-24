"""The editor: a linked list, a dict of ids, and an undo history.

Every change is recorded as an Op, and undo runs the inverse of that Op against
the list directly. Undo is not "rebuild the list from a saved order": an undo of
a removal puts one node back where it was, which is the same O(1) operation the
removal was.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Iterator, Optional, Sequence

from .linked import LinkedList, Node
from .track import Track, format_duration


class PlaylistError(ValueError):
    """Something the caller asked for that a playlist cannot do."""


class UnknownTrack(PlaylistError):
    pass


class DuplicateTrack(PlaylistError):
    pass


class PositionOutOfRange(PlaylistError):
    pass


class NothingToUndo(PlaylistError):
    pass


class NothingToRedo(PlaylistError):
    pass


@dataclass
class Op:
    """One change, with everything needed to reverse it."""

    kind: str                       # add | remove | move | shuffle | clear
    track_id: str = ""
    track: Optional[Track] = None
    from_pos: int = -1
    to_pos: int = -1
    before: list[str] = field(default_factory=list)
    after: list[str] = field(default_factory=list)
    tracks: list[Track] = field(default_factory=list)

    def describe(self, lang: str = "en") -> str:
        """One line for the history panel, in the page's two languages."""
        ar = lang == "ar"
        if self.kind == "add":
            return f"أضفت {self.track_id} في {self.to_pos + 1}" if ar else f"added {self.track_id} at {self.to_pos + 1}"
        if self.kind == "remove":
            return f"شلت {self.track_id} من {self.from_pos + 1}" if ar else f"removed {self.track_id} from {self.from_pos + 1}"
        if self.kind == "move":
            if ar:
                return f"نقلت {self.track_id} من {self.from_pos + 1} لـ {self.to_pos + 1}"
            return f"moved {self.track_id} from {self.from_pos + 1} to {self.to_pos + 1}"
        if self.kind == "shuffle":
            return f"خلطت {len(self.before)} مقطع" if ar else f"shuffled {len(self.before)} tracks"
        if self.kind == "clear":
            return f"فضّيت القائمة ({len(self.tracks)} مقطع)" if ar else f"cleared the playlist ({len(self.tracks)} tracks)"
        return self.kind


class PlaylistEditor:
    """A playlist you can edit in place, undo, and write back to an .m3u file."""

    def __init__(self, tracks: Sequence[Track] = ()) -> None:
        self._list = LinkedList()
        self._nodes: dict[str, Node] = {}
        self._undo: list[Op] = []
        self._redo: list[Op] = []
        for track in tracks:
            self.add(track, record=False)

    # -- reading -----------------------------------------------------------
    def __len__(self) -> int:
        return len(self._list)

    def __iter__(self) -> Iterator[Track]:
        return iter(self._list)

    def __contains__(self, track_id: object) -> bool:
        return track_id in self._nodes

    def tracks(self) -> list[Track]:
        return list(self._list)

    def ids(self) -> list[str]:
        return [track.track_id for track in self._list]

    def get(self, track_id: str) -> Track:
        return self._node(track_id).track

    def position(self, track_id: str) -> int:
        """0-based position. Finding it means walking, which is the honest cost."""
        return self._list.position_of(self._node(track_id))

    def total_seconds(self) -> int:
        return sum(track.seconds for track in self._list)

    def total_length(self) -> str:
        return format_duration(self.total_seconds())

    @property
    def can_undo(self) -> bool:
        return bool(self._undo)

    @property
    def can_redo(self) -> bool:
        return bool(self._redo)

    def history(self) -> list[Op]:
        return list(self._undo)

    def future(self) -> list[Op]:
        return list(self._redo)

    def check_invariants(self) -> None:
        """What the tests lean on: the list and the id table never disagree."""
        seen: list[str] = []
        node = self._list.head
        previous = None
        while node is not None:
            if node.prev is not previous:
                raise AssertionError("a node's prev pointer is wrong")
            seen.append(node.track.track_id)
            previous = node
            node = node.next
        if previous is not self._list.tail:
            raise AssertionError("the tail is not the last node")
        if len(seen) != len(self._list):
            raise AssertionError("the length disagrees with the chain")
        if sorted(seen) != sorted(self._nodes):
            raise AssertionError("the id table and the chain hold different tracks")
        if len(set(seen)) != len(seen):
            raise AssertionError("a track id appears twice")

    # -- primitives --------------------------------------------------------
    def _node(self, track_id: str) -> Node:
        try:
            return self._nodes[track_id]
        except KeyError:
            raise UnknownTrack(f"there is no track called {track_id!r}") from None

    def _insert(self, track: Track, position: int) -> Node:
        position = max(0, min(position, len(self._list)))
        if position == len(self._list):
            node = self._list.append(track)
        else:
            node = self._list.insert_before(self._list.node_at(position), track)
        self._nodes[track.track_id] = node
        return node

    def _take(self, track_id: str) -> tuple[Track, int]:
        node = self._node(track_id)
        position = self._list.position_of(node)
        track = self._list.unlink(node)
        del self._nodes[track_id]
        return track, position

    def _move_raw(self, track_id: str, position: int) -> None:
        track, _ = self._take(track_id)
        self._insert(track, position)

    def _restore_ids(self, order: Sequence[str]) -> None:
        by_id = {track.track_id: track for track in self._list}
        if sorted(order) != sorted(by_id):
            raise AssertionError("a restore asked for tracks this playlist does not hold")
        self._list = LinkedList()
        self._nodes = {}
        for track_id in order:
            self._insert(by_id[track_id], len(self._list))

    def _restore_tracks(self, tracks: Sequence[Track]) -> None:
        self._list = LinkedList()
        self._nodes = {}
        for track in tracks:
            self._insert(track, len(self._list))

    def _record(self, op: Op) -> None:
        self._undo.append(op)
        self._redo.clear()

    # -- operations --------------------------------------------------------
    def add(self, track: Track, position: Optional[int] = None, record: bool = True) -> int:
        if not record and (self._undo or self._redo):
            # record=False is for building a playlist, not for editing one: an
            # unrecorded change under an existing history would be dropped by the
            # next undo without a word.
            raise PlaylistError("an unrecorded add is for building a playlist, not for editing one")
        if track.track_id in self._nodes:
            raise DuplicateTrack(f"{track.track_id!r} is already in the playlist")
        where = len(self._list) if position is None else position
        if where < 0 or where > len(self._list):
            raise PositionOutOfRange(f"{where} is not a place in a playlist of {len(self._list)}")
        self._insert(track, where)
        if record:
            self._record(Op(kind="add", track_id=track.track_id, track=track, to_pos=where))
        return where

    def remove(self, track_id: str) -> Track:
        track, position = self._take(track_id)
        self._record(Op(kind="remove", track_id=track_id, track=track, from_pos=position))
        return track

    def move(self, track_id: str, position: int) -> bool:
        """Move a track to a new 0-based position. False when it was already there."""
        current = self.position(track_id)
        if position < 0 or position >= len(self._list):
            raise PositionOutOfRange(f"{position} is not a place in a playlist of {len(self._list)}")
        if position == current:
            return False
        self._move_raw(track_id, position)
        self._record(Op(kind="move", track_id=track_id, from_pos=current, to_pos=position))
        return True

    def shuffle(self, seed: int) -> bool:
        """A shuffle you can reproduce: same seed, same order. False when nothing moved."""
        tracks = self.tracks()
        if len(tracks) < 2:
            return False
        mixed = tracks[:]
        random.Random(seed).shuffle(mixed)
        before = [track.track_id for track in tracks]
        after = [track.track_id for track in mixed]
        if after == before:
            return False
        self._restore_tracks(mixed)
        self._record(Op(kind="shuffle", before=before, after=after, tracks=tracks))
        return True

    def clear(self) -> int:
        tracks = self.tracks()
        if not tracks:
            return 0
        self._list = LinkedList()
        self._nodes = {}
        self._record(Op(kind="clear", tracks=tracks, before=[track.track_id for track in tracks]))
        return len(tracks)

    # -- history -----------------------------------------------------------
    def undo(self) -> Op:
        if not self._undo:
            raise NothingToUndo("there is nothing to undo")
        op = self._undo.pop()
        if op.kind == "add":
            self._take(op.track_id)
        elif op.kind == "remove":
            self._insert(op.track, op.from_pos)
        elif op.kind == "move":
            self._move_raw(op.track_id, op.from_pos)
        elif op.kind == "shuffle":
            self._restore_ids(op.before)
        elif op.kind == "clear":
            self._restore_tracks(op.tracks)
        else:  # pragma: no cover - a kind nobody records
            raise AssertionError(f"cannot undo {op.kind}")
        self._redo.append(op)
        return op

    def redo(self) -> Op:
        if not self._redo:
            raise NothingToRedo("there is nothing to redo")
        op = self._redo.pop()
        if op.kind == "add":
            self._insert(op.track, op.to_pos)
        elif op.kind == "remove":
            self._take(op.track_id)
        elif op.kind == "move":
            self._move_raw(op.track_id, op.to_pos)
        elif op.kind == "shuffle":
            self._restore_ids(op.after)
        elif op.kind == "clear":
            for track_id in list(self._nodes):
                self._take(track_id)
        else:  # pragma: no cover
            raise AssertionError(f"cannot redo {op.kind}")
        self._undo.append(op)
        return op
