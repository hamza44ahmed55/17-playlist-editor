import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from playlist.cli import main
from playlist.m3u import parse_m3u

SAMPLE = """#EXTM3U
#EXTINF:214,Fairuz - Li Beirut
music/a.mp3
#EXTINF:187,Oum Kulthum - Enta Omri
music/b.mp3
#EXTINF:243,Abdel Halim Hafez - Ahwak
music/c.mp3
"""


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = main(list(argv))
    return code, out.getvalue(), err.getvalue()


class Base(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.dir = Path(self.folder.name)
        self.playlist = self.dir / "list.m3u"
        self.playlist.write_text(SAMPLE, encoding="utf-8")


class ShowTest(Base):
    def test_it_prints_every_track_with_a_number(self):
        code, out, _ = run("show", str(self.playlist))
        self.assertEqual(code, 0)
        self.assertIn("1. Fairuz - Li Beirut", out)
        self.assertIn("3. Abdel Halim Hafez - Ahwak", out)

    def test_it_prints_the_total(self):
        _, out, _ = run("show", str(self.playlist))
        self.assertIn("3 tracks, 10:44 in total", out)

    def test_limit_shows_only_the_first_few(self):
        _, out, _ = run("show", str(self.playlist), "--limit", "1")
        self.assertIn("Fairuz", out)
        self.assertNotIn("Ahwak", out)
        self.assertIn("... and 2 more", out)

    def test_a_missing_file_is_an_error_not_a_crash(self):
        code, _, err = run("show", str(self.dir / "nope.m3u"))
        self.assertEqual(code, 1)
        self.assertIn("does not exist", err)

    def test_a_folder_is_not_a_playlist(self):
        code, _, err = run("show", str(self.dir))
        self.assertEqual(code, 1)
        self.assertIn("folder", err)


class EditTest(Base):
    def test_removing_by_position(self):
        out_file = self.dir / "out.m3u"
        code, out, _ = run("edit", str(self.playlist), "--remove", "2", "--out", str(out_file))
        self.assertEqual(code, 0)
        self.assertIn("removed music/b.mp3", out)
        self.assertEqual([t.path for t in parse_m3u(out_file.read_bytes())], ["music/a.mp3", "music/c.mp3"])

    def test_removing_by_id(self):
        out_file = self.dir / "out.m3u"
        code, _, _ = run("edit", str(self.playlist), "--remove", "music/a.mp3", "--out", str(out_file))
        self.assertEqual(code, 0)
        self.assertNotIn("music/a.mp3", out_file.read_text(encoding="utf-8"))

    def test_moving_a_track_to_the_top(self):
        out_file = self.dir / "out.m3u"
        code, out, _ = run("edit", str(self.playlist), "--move", "3:1", "--out", str(out_file))
        self.assertEqual(code, 0)
        self.assertIn("moved music/c.mp3 to 1", out)
        self.assertEqual(parse_m3u(out_file.read_bytes())[0].path, "music/c.mp3")

    def test_moving_where_it_already_is_says_so(self):
        out_file = self.dir / "out.m3u"
        _, out, _ = run("edit", str(self.playlist), "--move", "1:1", "--out", str(out_file))
        self.assertIn("was already at 1", out)

    def test_shuffling_with_a_seed_is_repeatable(self):
        first, second = self.dir / "one.m3u", self.dir / "two.m3u"
        run("edit", str(self.playlist), "--shuffle", "5", "--out", str(first))
        run("edit", str(self.playlist), "--shuffle", "5", "--out", str(second))
        self.assertEqual(first.read_text(encoding="utf-8"), second.read_text(encoding="utf-8"))

    def test_the_lengths_survive_the_edit(self):
        out_file = self.dir / "out.m3u"
        run("edit", str(self.playlist), "--remove", "1", "--out", str(out_file))
        seconds = [t.seconds for t in parse_m3u(out_file.read_bytes())]
        self.assertEqual(seconds, [187, 243])

    def test_a_dry_run_writes_nothing(self):
        out_file = self.dir / "out.m3u"
        code, out, _ = run("edit", str(self.playlist), "--remove", "1", "--out", str(out_file), "--dry-run")
        self.assertEqual(code, 0)
        self.assertFalse(out_file.exists())
        self.assertIn("nothing written", out)

    def test_a_bad_move_is_an_error(self):
        code, _, err = run("edit", str(self.playlist), "--move", "nonsense", "--out", str(self.dir / "o.m3u"))
        self.assertEqual(code, 1)
        self.assertIn("ID:POSITION", err)

    def test_a_position_that_is_not_there_is_an_error(self):
        code, _, err = run("edit", str(self.playlist), "--remove", "9", "--out", str(self.dir / "o.m3u"))
        self.assertEqual(code, 1)
        self.assertIn("no track at position 9", err)

    def test_removing_an_unknown_id_is_an_error(self):
        code, _, err = run("edit", str(self.playlist), "--remove", "music/zzz.mp3", "--out", str(self.dir / "o.m3u"))
        self.assertEqual(code, 1)
        self.assertIn("no track called", err)

    def test_out_is_required(self):
        with self.assertRaises(SystemExit) as caught:
            run("edit", str(self.playlist), "--remove", "1")
        self.assertEqual(caught.exception.code, 2)


class BenchTest(unittest.TestCase):
    def test_bench_prints_both_tables(self):
        code, out, _ = run("bench", "--size", "2000", "--repeats", "20")
        self.assertEqual(code, 0)
        self.assertIn("list us", out)
        self.assertIn("dict us", out)


class UsageTest(unittest.TestCase):
    def test_no_command_is_a_usage_mistake(self):
        with self.assertRaises(SystemExit) as caught:
            run()
        self.assertEqual(caught.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
