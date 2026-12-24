import unittest

from playlist.m3u import M3UError, parse_m3u, render_m3u


class PlainListTest(unittest.TestCase):
    def test_a_file_with_no_directives_is_still_a_playlist(self):
        tracks = parse_m3u("music/a.mp3\nmusic/b.mp3\n")
        self.assertEqual([t.path for t in tracks], ["music/a.mp3", "music/b.mp3"])

    def test_the_title_of_a_plain_path_is_its_file_name(self):
        self.assertEqual(parse_m3u("music/a.mp3\n")[0].title, "a.mp3")

    def test_a_plain_track_has_no_length(self):
        track = parse_m3u("music/a.mp3\n")[0]
        self.assertEqual(track.seconds, 0)
        self.assertFalse(track.unknown_duration)

    def test_an_empty_file_is_an_empty_playlist(self):
        self.assertEqual(parse_m3u(""), [])

    def test_blank_lines_and_comments_are_ignored(self):
        tracks = parse_m3u("# a comment\n\nmusic/a.mp3\n\n#EXT-X-SOMETHING:1\nmusic/b.mp3\n")
        self.assertEqual([t.path for t in tracks], ["music/a.mp3", "music/b.mp3"])


class ExtinfTest(unittest.TestCase):
    def test_the_length_and_the_artist_are_read(self):
        track = parse_m3u("#EXTM3U\n#EXTINF:214,Fairuz - Li Beirut\nmusic/a.mp3\n")[0]
        self.assertEqual(track.seconds, 214)
        self.assertEqual(track.artist, "Fairuz")
        self.assertEqual(track.title, "Li Beirut")

    def test_a_title_with_no_artist_is_all_title(self):
        track = parse_m3u("#EXTINF:200,Untitled take\nmusic/a.mp3\n")[0]
        self.assertEqual(track.artist, "")
        self.assertEqual(track.title, "Untitled take")

    def test_minus_one_means_the_length_is_unknown(self):
        track = parse_m3u("#EXTINF:-1,Someone - Something\nmusic/a.mp3\n")[0]
        self.assertTrue(track.unknown_duration)
        self.assertEqual(track.seconds, 0)
        self.assertEqual(track.length, "--:--")

    def test_an_empty_title_falls_back_to_the_file_name(self):
        self.assertEqual(parse_m3u("#EXTINF:10,\nmusic/a.mp3\n")[0].title, "a.mp3")

    def test_a_length_that_is_not_a_number_is_reported_with_its_line(self):
        with self.assertRaises(M3UError) as caught:
            parse_m3u("#EXTM3U\n#EXTINF:abc,Someone - Something\nmusic/a.mp3\n")
        self.assertEqual(caught.exception.line, 2)

    def test_an_extinf_without_a_comma_is_reported(self):
        with self.assertRaises(M3UError):
            parse_m3u("#EXTINF:214\nmusic/a.mp3\n")

    def test_an_extinf_at_the_end_of_the_file_is_reported(self):
        with self.assertRaises(M3UError) as caught:
            parse_m3u("#EXTINF:214,Fairuz - Li Beirut\n")
        self.assertEqual(caught.exception.line, 1)

    def test_two_extinf_lines_in_a_row_are_reported(self):
        with self.assertRaises(M3UError):
            parse_m3u("#EXTINF:1,A - B\n#EXTINF:2,C - D\nmusic/a.mp3\n")

    def test_a_header_after_a_track_is_reported(self):
        with self.assertRaises(M3UError):
            parse_m3u("music/a.mp3\n#EXTM3U\n")

    def test_a_header_after_a_blank_line_is_still_the_header(self):
        tracks = parse_m3u("\n\n#EXTM3U\n#EXTINF:12,Someone - Something\nmusic/a.mp3\n")
        self.assertEqual(len(tracks), 1)
        self.assertEqual(tracks[0].title, "Something")


class EncodingTest(unittest.TestCase):
    def test_bytes_with_a_byte_order_mark_are_read(self):
        data = "\ufeff#EXTM3U\n#EXTINF:12,Someone - Something\nmusic/a.mp3\n".encode("utf-8")
        self.assertEqual(parse_m3u(data)[0].title, "Something")

    def test_windows_line_endings_are_read(self):
        tracks = parse_m3u("#EXTM3U\r\n#EXTINF:12,Someone - Something\r\nmusic/a.mp3\r\n")
        self.assertEqual(len(tracks), 1)
        self.assertEqual(tracks[0].path, "music/a.mp3")

    def test_bytes_that_are_not_utf8_are_reported(self):
        with self.assertRaises(M3UError):
            parse_m3u(b"\xff\xfe\x00bad")

    def test_arabic_text_survives(self):
        track = parse_m3u("#EXTINF:120,فيروز - لي بيروت\nموسيقى/a.mp3\n")[0]
        self.assertEqual(track.artist, "فيروز")
        self.assertEqual(track.path, "موسيقى/a.mp3")


class IdentityTest(unittest.TestCase):
    def test_the_same_file_listed_twice_gets_two_ids(self):
        tracks = parse_m3u("music/a.mp3\nmusic/a.mp3\n")
        self.assertEqual([t.track_id for t in tracks], ["music/a.mp3", "music/a.mp3#2"])

    def test_the_same_file_three_times_gets_three_ids(self):
        tracks = parse_m3u("music/a.mp3\nmusic/a.mp3\nmusic/a.mp3\n")
        self.assertEqual(tracks[2].track_id, "music/a.mp3#3")

    def test_a_path_that_looks_like_a_numbered_copy_does_not_collide(self):
        # "music/a.mp3#2" is a file somebody could really have, and it must not
        # take the id the second copy of "music/a.mp3" needs.
        tracks = parse_m3u("music/a.mp3\nmusic/a.mp3\nmusic/a.mp3#2\n")
        ids = [t.track_id for t in tracks]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(ids[2], "music/a.mp3#2")
        self.assertEqual(ids[1], "music/a.mp3#3")

    def test_two_different_files_keep_their_own_ids(self):
        tracks = parse_m3u("music/a.mp3\nmusic/b.mp3\n")
        self.assertNotEqual(tracks[0].track_id, tracks[1].track_id)


class RenderTest(unittest.TestCase):
    def test_what_is_written_can_be_read_back(self):
        source = "#EXTM3U\n#EXTINF:214,Fairuz - Li Beirut\nmusic/a.mp3\n#EXTINF:0,b.mp3\nmusic/b.mp3\n"
        tracks = parse_m3u(source)
        again = parse_m3u(render_m3u(tracks))
        self.assertEqual([(t.path, t.title, t.artist, t.seconds) for t in again],
                         [(t.path, t.title, t.artist, t.seconds) for t in tracks])

    def test_an_unknown_length_is_written_back_as_minus_one(self):
        tracks = parse_m3u("#EXTINF:-1,Someone - Something\nmusic/a.mp3\n")
        self.assertIn("#EXTINF:-1,Someone - Something", render_m3u(tracks))

    def test_the_header_is_written_once(self):
        text = render_m3u(parse_m3u("music/a.mp3\n"))
        self.assertTrue(text.startswith("#EXTM3U\n"))
        self.assertEqual(text.count("#EXTM3U"), 1)

    def test_a_plain_export_has_no_directives(self):
        text = render_m3u(parse_m3u("music/a.mp3\nmusic/b.mp3\n"), extended=False)
        self.assertEqual(text, "music/a.mp3\nmusic/b.mp3\n")

    def test_a_path_starting_with_a_hash_is_refused_rather_than_lost(self):
        # "#intro.mp3" would be written as a comment and read back as nothing,
        # so writing it is an error instead of a playlist that quietly loses it.
        tracks = parse_m3u("#EXTINF:100,Someone - Something\nmusic/a.mp3\n")
        tracks[0] = type(tracks[0])(track_id="#intro.mp3", title="intro", path="#intro.mp3", seconds=1)
        with self.assertRaises(M3UError):
            render_m3u(tracks)

    def test_a_title_holding_a_dash_is_read_back_as_artist_and_title(self):
        # The format has no way to say "this dash is part of the title", so this
        # is the one lossy case, and it is written down here on purpose.
        tracks = parse_m3u("#EXTINF:100,Love - Live at home\nmusic/a.mp3\n")
        self.assertEqual((tracks[0].artist, tracks[0].title), ("Love", "Live at home"))


if __name__ == "__main__":
    unittest.main()
