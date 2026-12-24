# Arena second opinion, 2026-12-24

Model name requested: `arena-auto`. Router answered as `arena-router`. Key taken
with `tools vault write-file` at the start of the review, deleted at the end.

## Calls

1. Probe: `max_tokens 16`, one sentence. 200 in <1s, `content` "ready",
   `usage.cost` 0.00001215 USD.
2. Review, first attempt: `playlist/linked.py`, `playlist/editor.py`,
   `playlist/m3u.py` and `tests/test_m3u.py`, `max_tokens 12000`. Timed out at
   110s with zero bytes received. No cost recorded.
3. Review, second attempt: `editor.py` and `m3u.py` only, `max_tokens 4000`.
   200 in 26s, `finish_reason: length`, 4000 completion tokens all in
   `reasoning_content`, `content` empty. `usage.cost` 0.003 USD. Nothing to apply.
4. Review, third attempt: the `PlaylistEditor` class and `parse_m3u` only,
   `max_tokens 12000`, three questions. 200 in 7s, `finish_reason: stop`,
   389 completion tokens (307 of them reasoning), `content` 331 characters.
   `usage.cost` 0.010966 USD.

Total spent: 0.013978 USD, under the 25-cent guard.

## What it said, and what happened to it

1. "PlaylistEditor.add leaves stale undo history when recording is disabled:
   clear, add without recording, then undo silently discards the new track."
   **Real, if not reachable from the CLI or the page.** `record=False` is only
   used by the constructor. Fixed by refusing an unrecorded add once there is
   history, which turns a silent loss into a clear error. Test added.
2. "Clear both the undo and redo stacks after a successful unrecorded add."
   **Not applied.** That fix throws away the user's undo history to hide the
   problem; refusing the call is the smaller and safer change.
3. "A relative filename like `#intro.mp3` is written as-is by render_m3u but
   treated as a comment by parse_m3u."
   **Real and the best find of the three.** A path starting with `#` cannot be
   written in this format at all, so `render_m3u` now refuses it with a message
   naming the file instead of writing a playlist that quietly loses the track.
   Test added, README updated.

## What it caught that the local pass missed

The `#` path case. The local pass had gone through the duplicate-path ids and the
header position and missed that a path can collide with the comment marker itself.

## Where it was wrong

Finding 2, above. It also had nothing to say about the linked list, the undo
records or the error handling, which is where most of the code is.
