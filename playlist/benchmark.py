"""Measure the claim instead of asserting it.

Both structures do the same two things at the middle of the list: take one item
out and put it back. On a Python list that is a shift of everything after the
position; on the linked list it is two pointers. The lookup measurement beside
it is the other half of the truth: a linked list is only faster once you already
hold the node, and holding it is what the id table is for.
"""

from __future__ import annotations

from time import perf_counter
from typing import Sequence

from .linked import LinkedList
from .track import Track


def _track(index: int) -> Track:
    return Track(track_id=f"t{index}", title=f"Track {index}", path=f"t{index}.mp3", seconds=180)


def measure_removal(size: int, repeats: int = 200) -> dict:
    """Microseconds to remove one item from the middle and put it back."""
    if size < 3:
        raise ValueError("a middle needs at least three items")
    if repeats < 1:
        raise ValueError("a measurement needs at least one repeat")

    array = [f"t{index}" for index in range(size)]
    middle = size // 2
    started = perf_counter()
    for _ in range(repeats):
        item = array.pop(middle)
        array.insert(middle, item)
    list_us = (perf_counter() - started) / repeats * 1e6

    chain = LinkedList()
    nodes = [chain.append(_track(index)) for index in range(size)]
    node = nodes[middle]
    following = node.next
    track = node.track
    started = perf_counter()
    for _ in range(repeats):
        chain.unlink(node)
        node = chain.append(track) if following is None else chain.insert_before(following, track)
    linked_us = (perf_counter() - started) / repeats * 1e6

    return {
        "size": size,
        "list_us": list_us,
        "linked_us": linked_us,
        "ratio": (list_us / linked_us) if linked_us else 0.0,
    }


def measure_lookup(size: int, probes: int = 100) -> dict:
    """Microseconds to find one id: a scan of a list against one dict lookup."""
    if size < 3 or probes < 1:
        raise ValueError("a lookup measurement needs a list and at least one probe")
    ids = [f"t{index}" for index in range(size)]
    table = {key: index for index, key in enumerate(ids)}
    targets = [ids[(index * 7919) % size] for index in range(probes)]

    started = perf_counter()
    for target in targets:
        ids.index(target)
    list_us = (perf_counter() - started) / probes * 1e6

    started = perf_counter()
    for target in targets:
        table[target]
    dict_us = (perf_counter() - started) / probes * 1e6

    return {
        "size": size,
        "list_us": list_us,
        "dict_us": dict_us,
        "ratio": (list_us / dict_us) if dict_us else 0.0,
    }


def run(sizes: Sequence[int] = (1000, 10000, 100000), repeats: int = 200) -> dict:
    return {
        "removal": [measure_removal(size, repeats) for size in sizes],
        "lookup": [measure_lookup(size) for size in sizes],
    }
