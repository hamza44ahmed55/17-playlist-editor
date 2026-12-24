"""A doubly linked list, and nothing else.

Nodes carry the track and two pointers. The list owns its nodes through a token
it hands each one, so a node from another list (or one already taken out) is
refused instead of quietly corrupting two lists at once.
"""

from typing import Iterator, Optional

from .track import Track


class Node:
    """A node holds one track and knows the node before and after it."""

    __slots__ = ("track", "prev", "next", "_owner")

    def __init__(self, track: Track, owner: object) -> None:
        self.track = track
        self.prev: Optional["Node"] = None
        self.next: Optional["Node"] = None
        self._owner = owner

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"<Node {self.track.track_id}>"


class LinkedList:
    """Append, insert next to a node, and take a node out: all O(1).

    There is deliberately no index access that is cheap: reaching the n-th node
    means walking, which is the price of the structure and the reason a playlist
    keeps a dict of ids beside it.
    """

    def __init__(self) -> None:
        self._head: Optional[Node] = None
        self._tail: Optional[Node] = None
        self._len = 0
        self._token = object()

    # -- reading -----------------------------------------------------------
    @property
    def head(self) -> Optional[Node]:
        return self._head

    @property
    def tail(self) -> Optional[Node]:
        return self._tail

    def __len__(self) -> int:
        return self._len

    def __iter__(self) -> Iterator[Track]:
        node = self._head
        while node is not None:
            yield node.track
            node = node.next

    def nodes(self) -> Iterator[Node]:
        node = self._head
        while node is not None:
            following = node.next
            yield node
            node = following

    def node_at(self, position: int) -> Node:
        if position < 0 or position >= self._len:
            raise IndexError(f"there is no node at {position}")
        node = self._head
        for _ in range(position):
            node = node.next
        return node

    def position_of(self, node: Node) -> int:
        self._check(node)
        position = 0
        walk = self._head
        while walk is not None and walk is not node:
            position += 1
            walk = walk.next
        return position

    def _check(self, node: Node) -> None:
        if not isinstance(node, Node) or node._owner is not self._token:
            raise ValueError("that node is not in this list")

    # -- writing -----------------------------------------------------------
    def append(self, track: Track) -> Node:
        node = Node(track, self._token)
        node.prev = self._tail
        if self._tail is None:
            self._head = node
        else:
            self._tail.next = node
        self._tail = node
        self._len += 1
        return node

    def insert_before(self, node: Node, track: Track) -> Node:
        self._check(node)
        fresh = Node(track, self._token)
        fresh.prev = node.prev
        fresh.next = node
        if node.prev is None:
            self._head = fresh
        else:
            node.prev.next = fresh
        node.prev = fresh
        self._len += 1
        return fresh

    def insert_after(self, node: Node, track: Track) -> Node:
        self._check(node)
        fresh = Node(track, self._token)
        fresh.next = node.next
        fresh.prev = node
        if node.next is None:
            self._tail = fresh
        else:
            node.next.prev = fresh
        node.next = fresh
        self._len += 1
        return fresh

    def unlink(self, node: Node) -> Track:
        """Take the node out. Two pointers move; nothing else does."""
        self._check(node)
        if node.prev is None:
            self._head = node.next
        else:
            node.prev.next = node.next
        if node.next is None:
            self._tail = node.prev
        else:
            node.next.prev = node.prev
        node.prev = None
        node.next = None
        node._owner = None
        self._len -= 1
        return node.track
