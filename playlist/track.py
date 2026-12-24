"""One track, and the length formatting the interface uses."""

from dataclasses import dataclass


class TrackError(ValueError):
    """A track that cannot exist: no title, a negative length, a line break in a path."""


def format_duration(seconds: int) -> str:
    """83 -> '1:23', 3723 -> '1:02:03'. Used by the list, the totals and the CLI."""
    if not isinstance(seconds, int) or isinstance(seconds, bool):
        raise TrackError("a length is a whole number of seconds")
    if seconds < 0:
        raise TrackError("a length cannot be negative")
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"


@dataclass
class Track:
    """A track in a playlist.

    track_id is the handle the editor looks the node up by; it is the file path
    for anything read from an .m3u, and has to stay unique inside one playlist.
    """

    track_id: str
    title: str
    path: str
    artist: str = ""
    seconds: int = 0
    unknown_duration: bool = False

    def __post_init__(self) -> None:
        for name in ("track_id", "title", "path"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise TrackError(f"a track needs a {name.replace('_', ' ')}")
            if "\n" in value or "\r" in value:
                raise TrackError(f"a {name.replace('_', ' ')} cannot contain a line break")
        if not isinstance(self.seconds, int) or isinstance(self.seconds, bool):
            raise TrackError("a length is a whole number of seconds")
        if self.seconds < 0:
            raise TrackError("a length cannot be negative")
        if not isinstance(self.artist, str):
            raise TrackError("an artist is text")
        if "\n" in self.artist or "\r" in self.artist:
            raise TrackError("an artist cannot contain a line break")

    @property
    def label(self) -> str:
        return f"{self.artist} - {self.title}" if self.artist else self.title

    @property
    def length(self) -> str:
        return "--:--" if self.unknown_duration else format_duration(self.seconds)
