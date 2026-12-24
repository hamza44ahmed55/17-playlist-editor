"""Reading and writing .m3u / .m3u8, the format music players already use.

The rules here come from files people actually have: a byte order mark at the
start, Windows line endings, `-1` as an unknown length, `Artist - Title` inside
the EXTINF line, comments, and the same file listed twice on purpose. A line
that cannot be read is reported with its line number instead of being skipped
silently.
"""

from __future__ import annotations

from typing import Sequence, Union

from .track import Track, TrackError


class M3UError(ValueError):
    """A playlist file that cannot be read, with the line it went wrong on."""

    def __init__(self, message: str, line: int | None = None) -> None:
        self.message = message
        self.line = line
        super().__init__(f"line {line}: {message}" if line else message)


def _split_label(label: str) -> tuple[str, str]:
    """'Artist - Title' -> ('Artist', 'Title'); anything else is all title."""
    if " - " in label:
        artist, title = label.split(" - ", 1)
        if artist.strip() and title.strip():
            return artist.strip(), title.strip()
    return "", label.strip()


def parse_m3u(data: Union[str, bytes]) -> list[Track]:
    if isinstance(data, bytes):
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise M3UError("the file is not UTF-8 text") from None
    else:
        text = data.lstrip("\ufeff")

    entries: list[tuple[str, str, str, int, bool, int]] = []
    pending: tuple[int, str, int, bool] | None = None

    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            upper = line.upper()
            if upper.startswith("#EXTM3U"):
                # Real files sometimes open with a blank line, so "first" means
                # "before any track" rather than "line one".
                if entries:
                    raise M3UError("#EXTM3U has to come before the tracks", number)
                continue
            if upper.startswith("#EXTINF:"):
                if pending is not None:
                    raise M3UError("an #EXTINF line with no file after it", pending[2])
                body = line[len("#EXTINF:"):]
                seconds_text, comma, label = body.partition(",")
                if not comma:
                    raise M3UError("an #EXTINF line needs a comma and a title", number)
                try:
                    seconds = int(seconds_text.strip())
                except ValueError:
                    raise M3UError(f"{seconds_text.strip()!r} is not a whole number of seconds", number) from None
                unknown = seconds < 0
                pending = (0 if unknown else seconds, label.strip(), number, unknown)
                continue
            continue  # every other directive is a comment to us

        if pending is not None:
            seconds, label, _, unknown = pending
            artist, title = _split_label(label)
            pending = None
        else:
            seconds, artist, unknown = 0, "", False
            title = line.rsplit("/", 1)[-1]
        entries.append((line, artist, title or line.rsplit("/", 1)[-1], seconds, unknown, number))

    if pending is not None:
        raise M3UError("an #EXTINF line with no file after it", pending[2])

    # Ids are the path, with a counter for the same file listed twice. A path
    # that already looks like a numbered copy of another one is a file somebody
    # really has, so it keeps its own name and the copies move past it.
    literal = {entry[0] for entry in entries}
    used: set[str] = set()
    seen: dict[str, int] = {}
    tracks: list[Track] = []
    for path, artist, title, seconds, unknown, number in entries:
        count = seen.get(path, 0) + 1
        candidate = path if count == 1 else f"{path}#{count}"
        while candidate in used or (count > 1 and candidate in literal):
            count += 1
            candidate = f"{path}#{count}"
        seen[path] = count
        used.add(candidate)
        try:
            tracks.append(
                Track(
                    track_id=candidate,
                    title=title,
                    artist=artist,
                    path=path,
                    seconds=seconds,
                    unknown_duration=unknown,
                )
            )
        except TrackError as error:
            raise M3UError(str(error), number) from None
    return tracks


def render_m3u(tracks: Sequence[Track], extended: bool = True) -> str:
    lines: list[str] = ["#EXTM3U"] if extended else []
    for track in tracks:
        if track.path.startswith("#"):
            # The format has no way to write this: a line starting with # is a
            # comment to every player, so the track would come back as nothing.
            # Refusing is better than writing a playlist that quietly loses it.
            raise M3UError(
                f"{track.path!r} starts with #, which an .m3u reads as a comment; "
                "rename the file or keep it out of the playlist"
            )
        if extended:
            label = f"{track.artist} - {track.title}" if track.artist else track.title
            seconds = -1 if track.unknown_duration else track.seconds
            lines.append(f"#EXTINF:{seconds},{label}")
        lines.append(track.path)
    return "\n".join(lines) + "\n"
