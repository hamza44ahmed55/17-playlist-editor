import unittest

from playlist.editor import (
    DuplicateTrack,
    PlaylistError,
    NothingToRedo,
    NothingToUndo,
    PlaylistEditor,
    PositionOutOfRange,
    UnknownTrack,
)
from playlist.track import Track


def track(name, seconds=180):
    return Track(track_id=name, title=name.upper(), path=f"music/{name}.mp3", seconds=seconds)


def editor(*names):
    return PlaylistEditor([track(name) for name in names])


class AddTest(unittest.TestCase):
    def test_adding_puts_the_track_at_the_end(self):
        list_ = editor("a", "b")
        list_.add(track("c"))
        self.assertEqual(list_.ids(), ["a", "b", "c"])

    def test_adding_at_a_position_puts_it_there(self):
        list_ = editor("a", "c")
        list_.add(track("b"), position=1)
        self.assertEqual(list_.ids(), ["a", "b", "c"])

    def test_the_same_id_twice_is_refused(self):
        list_ = editor("a")
        with self.assertRaises(DuplicateTrack):
            list_.add(track("a"))
        self.assertEqual(len(list_), 1)

    def test_a_position_past_the_end_is_refused(self):
        list_ = editor("a")
        with self.assertRaises(PositionOutOfRange):
            list_.add(track("b"), position=5)

    def test_an_unrecorded_add_is_refused_once_there_is_history(self):
        # Otherwise the next undo would silently drop the unrecorded track.
        list_ = editor("a", "b")
        list_.remove("a")
        with self.assertRaises(PlaylistError):
            list_.add(track("c"), record=False)
        self.assertEqual(list_.ids(), ["b"])

    def test_loading_a_playlist_is_not_an_edit_to_undo(self):
        list_ = editor("a", "b", "c")
        self.assertFalse(list_.can_undo)


class RemoveTest(unittest.TestCase):
    def test_removing_from_the_middle_keeps_the_order(self):
        list_ = editor("a", "b", "c")
        removed = list_.remove("b")
        self.assertEqual(removed.track_id, "b")
        self.assertEqual(list_.ids(), ["a", "c"])

    def test_removing_the_first_and_the_last(self):
        list_ = editor("a", "b", "c")
        list_.remove("a")
        list_.remove("c")
        self.assertEqual(list_.ids(), ["b"])

    def test_removing_something_that_is_not_there_says_so(self):
        with self.assertRaises(UnknownTrack):
            editor("a").remove("zzz")

    def test_the_total_length_drops_by_the_track_length(self):
        list_ = editor("a", "b")
        list_.remove("a")
        self.assertEqual(list_.total_seconds(), 180)


class MoveTest(unittest.TestCase):
    def test_moving_to_the_top(self):
        list_ = editor("a", "b", "c")
        self.assertTrue(list_.move("c", 0))
        self.assertEqual(list_.ids(), ["c", "a", "b"])

    def test_moving_to_the_bottom(self):
        list_ = editor("a", "b", "c")
        list_.move("a", 2)
        self.assertEqual(list_.ids(), ["b", "c", "a"])

    def test_moving_where_it_already_is_changes_nothing_and_records_nothing(self):
        list_ = editor("a", "b", "c")
        self.assertFalse(list_.move("b", 1))
        self.assertFalse(list_.can_undo)

    def test_moving_past_the_end_is_refused(self):
        list_ = editor("a", "b")
        with self.assertRaises(PositionOutOfRange):
            list_.move("a", 5)

    def test_position_says_where_a_track_sits(self):
        self.assertEqual(editor("a", "b", "c").position("c"), 2)


class UndoTest(unittest.TestCase):
    def test_undo_puts_a_removed_track_back_where_it_was(self):
        list_ = editor("a", "b", "c")
        list_.remove("b")
        list_.undo()
        self.assertEqual(list_.ids(), ["a", "b", "c"])

    def test_undo_of_an_add_takes_it_out_again(self):
        list_ = editor("a")
        list_.add(track("b"))
        list_.undo()
        self.assertEqual(list_.ids(), ["a"])

    def test_undo_of_a_move_puts_it_back(self):
        list_ = editor("a", "b", "c")
        list_.move("c", 0)
        list_.undo()
        self.assertEqual(list_.ids(), ["a", "b", "c"])

    def test_undo_of_a_clear_brings_everything_back(self):
        list_ = editor("a", "b", "c")
        list_.clear()
        self.assertEqual(list_.ids(), [])
        list_.undo()
        self.assertEqual(list_.ids(), ["a", "b", "c"])

    def test_undo_of_a_shuffle_restores_the_order(self):
        list_ = editor("a", "b", "c", "d", "e")
        before = list_.ids()
        list_.shuffle(7)
        list_.undo()
        self.assertEqual(list_.ids(), before)

    def test_undo_with_nothing_to_undo_says_so(self):
        with self.assertRaises(NothingToUndo):
            editor("a").undo()

    def test_redo_runs_it_again(self):
        list_ = editor("a", "b", "c")
        list_.remove("b")
        list_.undo()
        list_.redo()
        self.assertEqual(list_.ids(), ["a", "c"])

    def test_redo_with_nothing_to_redo_says_so(self):
        with self.assertRaises(NothingToRedo):
            editor("a").redo()

    def test_a_new_change_drops_the_redo_history(self):
        list_ = editor("a", "b", "c")
        list_.remove("b")
        list_.undo()
        list_.remove("a")
        self.assertFalse(list_.can_redo)

    def test_undo_twice_walks_back_two_changes(self):
        list_ = editor("a", "b", "c")
        list_.remove("a")
        list_.remove("c")
        list_.undo()
        list_.undo()
        self.assertEqual(list_.ids(), ["a", "b", "c"])

    def test_undo_after_a_redo_of_a_clear_empties_it_again(self):
        list_ = editor("a", "b")
        list_.clear()
        list_.undo()
        list_.redo()
        self.assertEqual(list_.ids(), [])


class ShuffleTest(unittest.TestCase):
    def test_the_same_seed_gives_the_same_order(self):
        one = editor("a", "b", "c", "d", "e", "f")
        two = editor("a", "b", "c", "d", "e", "f")
        one.shuffle(42)
        two.shuffle(42)
        self.assertEqual(one.ids(), two.ids())

    def test_a_shuffle_keeps_every_track(self):
        list_ = editor("a", "b", "c", "d")
        list_.shuffle(3)
        self.assertEqual(sorted(list_.ids()), ["a", "b", "c", "d"])

    def test_shuffling_one_track_does_nothing(self):
        self.assertFalse(editor("a").shuffle(1))


class InvariantTest(unittest.TestCase):
    def test_the_pointers_hold_after_a_mix_of_edits(self):
        list_ = editor("a", "b", "c", "d", "e")
        list_.remove("c")
        list_.move("e", 0)
        list_.add(track("f"), position=2)
        list_.shuffle(11)
        list_.undo()
        list_.redo()
        list_.check_invariants()
        self.assertEqual(sorted(list_.ids()), ["a", "b", "d", "e", "f"])

    def test_the_pointers_hold_after_undoing_everything(self):
        list_ = editor("a", "b", "c")
        list_.remove("a")
        list_.move("c", 0)
        list_.add(track("d"))
        while list_.can_undo:
            list_.undo()
        list_.check_invariants()
        self.assertEqual(list_.ids(), ["a", "b", "c"])


if __name__ == "__main__":
    unittest.main()
