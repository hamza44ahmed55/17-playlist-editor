import unittest

from playlist.linked import LinkedList
from playlist.track import Track


def track(name):
    return Track(track_id=name, title=name.upper(), path=f"music/{name}.mp3", seconds=180)


def chain(*names):
    linked = LinkedList()
    for name in names:
        linked.append(track(name))
    return linked


class AppendTest(unittest.TestCase):
    def test_items_come_back_in_the_order_they_went_in(self):
        self.assertEqual([t.track_id for t in chain("a", "b", "c")], ["a", "b", "c"])

    def test_an_empty_list_has_no_ends(self):
        linked = LinkedList()
        self.assertIsNone(linked.head)
        self.assertIsNone(linked.tail)
        self.assertEqual(len(linked), 0)
        self.assertEqual(list(linked), [])

    def test_the_ends_point_at_the_right_nodes(self):
        linked = chain("a", "b", "c")
        self.assertEqual(linked.head.track.track_id, "a")
        self.assertEqual(linked.tail.track.track_id, "c")
        self.assertIsNone(linked.head.prev)
        self.assertIsNone(linked.tail.next)


class InsertTest(unittest.TestCase):
    def test_insert_before_the_head_becomes_the_head(self):
        linked = chain("b", "c")
        linked.insert_before(linked.head, track("a"))
        self.assertEqual([t.track_id for t in linked], ["a", "b", "c"])
        self.assertEqual(linked.head.track.track_id, "a")

    def test_insert_after_the_tail_becomes_the_tail(self):
        linked = chain("a", "b")
        linked.insert_after(linked.tail, track("c"))
        self.assertEqual([t.track_id for t in linked], ["a", "b", "c"])
        self.assertEqual(linked.tail.track.track_id, "c")

    def test_insert_in_the_middle_keeps_both_pointers_right(self):
        linked = chain("a", "c")
        middle = linked.insert_before(linked.tail, track("b"))
        self.assertIs(middle.prev, linked.head)
        self.assertIs(middle.next, linked.tail)
        self.assertIs(linked.head.next, middle)
        self.assertEqual(len(linked), 3)


class UnlinkTest(unittest.TestCase):
    def test_unlink_the_head_moves_the_head_on(self):
        linked = chain("a", "b", "c")
        taken = linked.unlink(linked.head)
        self.assertEqual(taken.track_id, "a")
        self.assertEqual([t.track_id for t in linked], ["b", "c"])
        self.assertIsNone(linked.head.prev)

    def test_unlink_the_middle_leaves_the_ends_alone(self):
        linked = chain("a", "b", "c")
        linked.unlink(linked.node_at(1))
        self.assertEqual([t.track_id for t in linked], ["a", "c"])
        self.assertIs(linked.head.next, linked.tail)
        self.assertIs(linked.tail.prev, linked.head)

    def test_unlink_the_tail_moves_the_tail_back(self):
        linked = chain("a", "b", "c")
        linked.unlink(linked.tail)
        self.assertEqual([t.track_id for t in linked], ["a", "b"])
        self.assertIsNone(linked.tail.next)

    def test_unlink_the_only_node_empties_the_list(self):
        linked = chain("a")
        linked.unlink(linked.head)
        self.assertIsNone(linked.head)
        self.assertIsNone(linked.tail)
        self.assertEqual(len(linked), 0)

    def test_the_same_node_cannot_be_taken_out_twice(self):
        linked = chain("a", "b")
        node = linked.head
        linked.unlink(node)
        with self.assertRaises(ValueError):
            linked.unlink(node)

    def test_a_node_from_another_list_is_refused(self):
        first = chain("a")
        second = chain("b")
        with self.assertRaises(ValueError):
            first.unlink(second.head)
        self.assertEqual([t.track_id for t in first], ["a"])
        self.assertEqual([t.track_id for t in second], ["b"])

    def test_taking_one_out_does_not_break_a_walk_over_the_rest(self):
        linked = chain("a", "b", "c", "d")
        seen = []
        for node in linked.nodes():
            seen.append(node.track.track_id)
            if node.track.track_id == "b":
                linked.unlink(node)
        self.assertEqual(seen, ["a", "b", "c", "d"])
        self.assertEqual([t.track_id for t in linked], ["a", "c", "d"])


class PositionTest(unittest.TestCase):
    def test_node_at_counts_from_zero(self):
        linked = chain("a", "b", "c")
        self.assertEqual(linked.node_at(0).track.track_id, "a")
        self.assertEqual(linked.node_at(2).track.track_id, "c")

    def test_node_at_past_the_end_is_an_index_error(self):
        linked = chain("a")
        with self.assertRaises(IndexError):
            linked.node_at(1)
        with self.assertRaises(IndexError):
            linked.node_at(-1)

    def test_position_of_says_where_a_node_sits(self):
        linked = chain("a", "b", "c")
        self.assertEqual(linked.position_of(linked.tail), 2)

    def test_position_of_a_foreign_node_is_refused(self):
        with self.assertRaises(ValueError):
            chain("a").position_of(chain("b").head)


if __name__ == "__main__":
    unittest.main()
