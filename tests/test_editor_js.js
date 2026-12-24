/* The page's editor has to follow the same rules as the Python one. */

import assert from "node:assert/strict";
import { PlaylistEditor, LinkedList, PlaylistError, describe, formatDuration } from "../docs/editor.js";

let passed = 0;
function check(name, fn) {
  try {
    fn();
    passed += 1;
  } catch (error) {
    console.error(`FAIL ${name}: ${error.message}`);
    process.exitCode = 1;
  }
}

const track = (id, seconds = 180) => ({ id, title: id.toUpperCase(), artist: "", path: `music/${id}.mp3`, seconds });
const editor = (...ids) => new PlaylistEditor(ids.map((id) => track(id)));

check("tracks stay in the order they were added", () => {
  assert.deepEqual(editor("a", "b", "c").ids(), ["a", "b", "c"]);
});

check("removing from the middle keeps the rest in order", () => {
  const list = editor("a", "b", "c");
  list.remove("b");
  assert.deepEqual(list.ids(), ["a", "c"]);
});

check("removing a track that is not there says so", () => {
  assert.throws(() => editor("a").remove("zzz"), PlaylistError);
});

check("the same id twice is refused", () => {
  const list = editor("a");
  assert.throws(() => list.add(track("a")), PlaylistError);
});

check("moving to the top", () => {
  const list = editor("a", "b", "c");
  assert.equal(list.move("c", 0), true);
  assert.deepEqual(list.ids(), ["c", "a", "b"]);
});

check("moving where it already is changes nothing and records nothing", () => {
  const list = editor("a", "b", "c");
  assert.equal(list.move("b", 1), false);
  assert.equal(list.canUndo, false);
});

check("moving past the end is refused", () => {
  assert.throws(() => editor("a", "b").move("a", 5), RangeError);
});

check("undo puts a removed track back where it was", () => {
  const list = editor("a", "b", "c");
  list.remove("b");
  list.undo();
  assert.deepEqual(list.ids(), ["a", "b", "c"]);
});

check("undo of an add takes it out again", () => {
  const list = editor("a");
  list.add(track("b"));
  list.undo();
  assert.deepEqual(list.ids(), ["a"]);
});

check("undo of a move puts it back", () => {
  const list = editor("a", "b", "c");
  list.move("c", 0);
  list.undo();
  assert.deepEqual(list.ids(), ["a", "b", "c"]);
});

check("undo of a clear brings everything back", () => {
  const list = editor("a", "b", "c");
  list.clear();
  assert.deepEqual(list.ids(), []);
  list.undo();
  assert.deepEqual(list.ids(), ["a", "b", "c"]);
});

check("redo runs the change again", () => {
  const list = editor("a", "b", "c");
  list.remove("b");
  list.undo();
  list.redo();
  assert.deepEqual(list.ids(), ["a", "c"]);
});

check("a new change drops the redo history", () => {
  const list = editor("a", "b", "c");
  list.remove("b");
  list.undo();
  list.remove("a");
  assert.equal(list.canRedo, false);
});

check("undo with nothing to undo says so", () => {
  assert.throws(() => editor("a").undo(), PlaylistError);
});

check("the same seed shuffles the same way", () => {
  const one = editor("a", "b", "c", "d", "e", "f");
  const two = editor("a", "b", "c", "d", "e", "f");
  one.shuffle(42);
  two.shuffle(42);
  assert.deepEqual(one.ids(), two.ids());
});

check("a shuffle keeps every track", () => {
  const list = editor("a", "b", "c", "d");
  list.shuffle(3);
  assert.deepEqual(list.ids().sort(), ["a", "b", "c", "d"]);
});

check("undo of a shuffle restores the order", () => {
  const list = editor("a", "b", "c", "d", "e");
  const before = list.ids();
  list.shuffle(7);
  list.undo();
  assert.deepEqual(list.ids(), before);
});

check("the pointers hold after a mix of edits", () => {
  const list = editor("a", "b", "c", "d", "e");
  list.remove("c");
  list.move("e", 0);
  list.add(track("f"), { position: 2 });
  list.shuffle(11);
  list.undo();
  list.redo();
  list.checkInvariants();
  assert.deepEqual(list.ids().sort(), ["a", "b", "d", "e", "f"]);
});

check("the total length follows the edits", () => {
  const list = editor("a", "b");
  list.remove("a");
  assert.equal(list.totalSeconds(), 180);
});

check("a node from another list is refused", () => {
  const first = new LinkedList();
  const second = new LinkedList();
  first.append(track("a"));
  second.append(track("b"));
  assert.throws(() => first.unlink(second.head), PlaylistError);
});

check("a node cannot be taken out twice", () => {
  const list = new LinkedList();
  const node = list.append(track("a"));
  list.unlink(node);
  assert.throws(() => list.unlink(node), PlaylistError);
});

check("durations read like a player", () => {
  assert.equal(formatDuration(83), "1:23");
  assert.equal(formatDuration(3723), "1:02:03");
});

check("a change describes itself in both languages", () => {
  const op = { kind: "move", trackId: "x", fromPos: 2, toPos: 0 };
  assert.match(describe(op, "en"), /moved x from 3 to 1/);
  assert.match(describe(op, "ar"), /نقلت x/);
});

console.log(`browser engine: ${passed} checks passed`);
if (process.exitCode) console.error("some checks failed");
