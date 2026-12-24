# محرر قائمة التشغيل · The playlist editor

You have a playlist of nine hundred tracks, built over years. One of them you now
skip every time, so you take it out. In a plain list that means everything after
it shuffles up one place: invisible at nine tracks, and a real amount of work at
nine hundred. The same edit in an `.m3u` file means finding the right `#EXTINF`
line by hand and hoping you did not break the file your player reads.

**The idea:** a playlist is a linked list plus a table from id to node. Taking a
track out of the middle moves two pointers instead of shifting everything after
it, moving a track is the same two operations in the other order, and undo is the
inverse of each change run against the list. That is the same shape as a music
player's queue, an editor's undo history, and the free-list inside a database page.

Live page: https://hamza44ahmed55.github.io/17-playlist-editor/

## What it does

```bash
python3 run_playlist.py show playlist.m3u
python3 run_playlist.py edit playlist.m3u --remove 4 --out shorter.m3u
python3 run_playlist.py edit playlist.m3u --move 12:1 --out first.m3u
python3 run_playlist.py edit playlist.m3u --shuffle 7 --out mixed.m3u
python3 run_playlist.py bench --size 100000
```

`show` prints the tracks numbered from one with their lengths and the total.
`edit` applies the changes in the order you give them and writes the result;
`--remove` and the first half of `--move` take either a position or a track id.
`--shuffle` takes a seed, so the same seed gives the same order twice — a shuffle
you can reproduce is a shuffle you can undo. `bench` measures the claim instead of
asserting it.

## What it does with a real playlist file

- **The format people actually have.** `#EXTM3U`, `#EXTINF:<seconds>,<Artist - Title>`,
  a byte order mark at the start, Windows line endings, comments, blank lines, and
  `-1` for a length nobody knows. All of it is read.
- **A line that cannot be read is named.** A length that is not a number, an
  `#EXTINF` with no file after it, a header that is not the first line: each is an
  error with its line number, not a silently skipped track.
- **The same file listed twice is kept twice.** People do that on purpose. The
  second copy gets its own id (`music/a.mp3#2`) so removing one does not remove both.
- **What is written can be read back.** Every length, artist, title and path
  survives a round trip, and an unknown length is written back as `-1`.
- **Two cases are lossy, and both are the format's fault.** A title that itself
  contains ` - ` comes back as an artist and a title, because `#EXTINF` has no way
  to say otherwise. And a file whose name starts with `#` cannot be written at
  all: every player reads a line starting with `#` as a comment, so writing it
  would produce a playlist that quietly loses the track. That one is refused with
  a message instead of written. Both are tested.

## Why a linked list, and when it is actually faster

The claim is easy to make and easy to get wrong, so the repository measures it.
`python3 run_playlist.py bench` on the machine this was written on, and the run
quoted here is saved in `.reviews/tests-2026-12-24.txt` beside the tests:

```
remove one item from the middle, then put it back:
      items    list us   linked us  list/linked
       1000      0.400       1.201        0.33x
      10000      3.760       1.223        3.08x
     100000     35.083       1.190       29.48x
    1000000    395.162       1.104      357.93x
```

Two things are worth reading off that table. The linked list is **slower** at a
thousand tracks: the shift is a `memmove` inside C, and moving two pointers costs
more than that. The crossover is somewhere around a few thousand. And the linked
number does not move at all as the list grows, because the work does not depend on
where the track is.

The half people forget is finding the track in the first place:

```
find one id, which is what you need before you can remove it:
      items    scan us    dict us   scan/dict
     100000    374.149      0.328     1140.4x
```

Every figure moves between runs, sometimes by half again, because the machine is
doing other things. The shape does not: the plain list wins at a thousand, the
linked list wins from a few thousand on, and its number does not change with the
length of the playlist.

A scan of a list is the expensive part, which is why the editor keeps a dict from
id to node. With the dict, finding is one step and removing is one step; without
it, every removal starts with a walk. A linked list on its own is not faster at
anything except the removal itself.

## Undo is the inverse, not a snapshot

Every change is recorded as one operation with the numbers needed to reverse it:
a removal keeps the track and where it was, a move keeps both positions, a
shuffle keeps the order before and after. Undo runs that inverse against the list,
so undoing a removal puts one node back where it was instead of rebuilding the
whole playlist. Redo is the same record applied forward. A new change drops the
redo history, which is what every editor does.

Moving a track to where it already is changes nothing and records nothing, so it
does not fill the undo history with steps that do nothing.

## Tests

```bash
python3 -m unittest discover -s tests -t .     # 104 tests
node tests/test_editor_js.js                    # the page's copy, 23 checks
```

The Python tests cover the list itself (every pointer, a node taken out twice, a
node from another list), the editor (every operation and its undo, redo, the
dropped redo history, the invariants after a mix of edits), the file format
(encodings, line endings, the errors and their line numbers, round trips) and the
CLI (exit codes, dry runs, bad arguments). The node test holds the page's editor to
the same rules as the Python one, because a page that disagrees with the code it
demonstrates is a lie with a nice font.

## Errors and exit codes

`0` when the command did what it said, `1` when a file could not be read or an
edit was refused (with the reason on stderr), `2` for a usage mistake. A missing
file, a folder given as a playlist, a position that is not there, an id that is
not there: each is a message, not a traceback.

## What this is not

It does not play audio and it does not touch the files themselves: it edits the
list of paths, which is what a playlist is. It does not import from a streaming
service. The page runs on eight invented tracks; nothing is uploaded and nothing
leaves the tab.

## Layout

```
playlist/track.py      one track, and how a length is written
playlist/linked.py     the doubly linked list, and nothing else
playlist/editor.py     operations, undo, redo, invariants
playlist/m3u.py        reading and writing .m3u / .m3u8
playlist/benchmark.py  the measurement, and the lookup beside it
playlist/report.py     the terminal output
playlist/cli.py        show, edit, bench
docs/                  the page: the same editor in JavaScript
tests/                 the Python tests and the node test
```

## License

MIT.
