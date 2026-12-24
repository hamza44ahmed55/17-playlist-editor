/* The page's copy of the editor, written to follow the same rules as
   playlist/editor.py: a doubly linked list, a table of ids, and an undo history
   that runs the inverse of each change. The node test checks it against the
   same cases the Python tests use. */

export class PlaylistError extends Error {}

function seeded(seed) {
  // mulberry32: the same seed gives the same shuffle here as it does twice in a row.
  let state = seed >>> 0;
  return function next() {
    state = (state + 0x6d2b79f5) >>> 0;
    let t = state;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

class Node {
  constructor(track, owner) {
    this.track = track;
    this.prev = null;
    this.next = null;
    this.owner = owner;
  }
}

export class LinkedList {
  constructor() {
    this.head = null;
    this.tail = null;
    this.length = 0;
    this.token = Symbol("list");
  }

  append(track) {
    const node = new Node(track, this.token);
    node.prev = this.tail;
    if (this.tail === null) this.head = node;
    else this.tail.next = node;
    this.tail = node;
    this.length += 1;
    return node;
  }

  insertBefore(target, track) {
    this.check(target);
    const node = new Node(track, this.token);
    node.prev = target.prev;
    node.next = target;
    if (target.prev === null) this.head = node;
    else target.prev.next = node;
    target.prev = node;
    this.length += 1;
    return node;
  }

  nodeAt(position) {
    if (position < 0 || position >= this.length) throw new RangeError(`there is no node at ${position}`);
    let node = this.head;
    for (let step = 0; step < position; step += 1) node = node.next;
    return node;
  }

  positionOf(node) {
    this.check(node);
    let position = 0;
    let walk = this.head;
    while (walk !== null && walk !== node) {
      position += 1;
      walk = walk.next;
    }
    return position;
  }

  unlink(node) {
    this.check(node);
    if (node.prev === null) this.head = node.next;
    else node.prev.next = node.next;
    if (node.next === null) this.tail = node.prev;
    else node.next.prev = node.prev;
    const track = node.track;
    node.prev = null;
    node.next = null;
    node.owner = null;
    this.length -= 1;
    return track;
  }

  check(node) {
    if (!node || node.owner !== this.token) throw new PlaylistError("that node is not in this list");
  }

  *tracks() {
    let node = this.head;
    while (node !== null) {
      yield node.track;
      node = node.next;
    }
  }
}

export class PlaylistEditor {
  constructor(tracks = []) {
    this.list = new LinkedList();
    this.nodes = new Map();
    this.past = [];
    this.future = [];
    for (const track of tracks) this.add(track, { record: false });
  }

  get size() {
    return this.list.length;
  }

  tracks() {
    return [...this.list.tracks()];
  }

  ids() {
    return this.tracks().map((track) => track.id);
  }

  get(trackId) {
    return this.node(trackId).track;
  }

  position(trackId) {
    return this.list.positionOf(this.node(trackId));
  }

  totalSeconds() {
    return this.tracks().reduce((sum, track) => sum + track.seconds, 0);
  }

  get canUndo() {
    return this.past.length > 0;
  }

  get canRedo() {
    return this.future.length > 0;
  }

  node(trackId) {
    const node = this.nodes.get(trackId);
    if (!node) throw new PlaylistError(`there is no track called ${trackId}`);
    return node;
  }

  insert(track, position) {
    const where = Math.max(0, Math.min(position, this.list.length));
    const node = where === this.list.length
      ? this.list.append(track)
      : this.list.insertBefore(this.list.nodeAt(where), track);
    this.nodes.set(track.id, node);
    return node;
  }

  take(trackId) {
    const node = this.node(trackId);
    const position = this.list.positionOf(node);
    const track = this.list.unlink(node);
    this.nodes.delete(trackId);
    return { track, position };
  }

  moveRaw(trackId, position) {
    const { track } = this.take(trackId);
    this.insert(track, position);
  }

  record(op) {
    this.past.push(op);
    this.future.length = 0;
  }

  add(track, { position = null, record = true } = {}) {
    if (this.nodes.has(track.id)) throw new PlaylistError(`${track.id} is already in the playlist`);
    const where = position === null ? this.list.length : position;
    if (where < 0 || where > this.list.length) throw new RangeError(`${where} is not a place in this playlist`);
    this.insert(track, where);
    if (record) this.record({ kind: "add", trackId: track.id, track, toPos: where });
    return where;
  }

  remove(trackId) {
    const { track, position } = this.take(trackId);
    this.record({ kind: "remove", trackId, track, fromPos: position });
    return track;
  }

  move(trackId, position) {
    const current = this.position(trackId);
    if (position < 0 || position >= this.list.length) throw new RangeError(`${position} is not a place in this playlist`);
    if (position === current) return false;
    this.moveRaw(trackId, position);
    this.record({ kind: "move", trackId, fromPos: current, toPos: position });
    return true;
  }

  shuffle(seed) {
    const tracks = this.tracks();
    if (tracks.length < 2) return false;
    const random = seeded(seed);
    const mixed = tracks.slice();
    for (let index = mixed.length - 1; index > 0; index -= 1) {
      const pick = Math.floor(random() * (index + 1));
      [mixed[index], mixed[pick]] = [mixed[pick], mixed[index]];
    }
    const before = tracks.map((track) => track.id);
    const after = mixed.map((track) => track.id);
    if (after.every((id, index) => id === before[index])) return false;
    this.restoreTracks(mixed);
    this.record({ kind: "shuffle", before, after, tracks });
    return true;
  }

  clear() {
    const tracks = this.tracks();
    if (!tracks.length) return 0;
    this.list = new LinkedList();
    this.nodes.clear();
    this.record({ kind: "clear", tracks, before: tracks.map((track) => track.id) });
    return tracks.length;
  }

  restoreTracks(tracks) {
    this.list = new LinkedList();
    this.nodes.clear();
    for (const track of tracks) this.insert(track, this.list.length);
  }

  restoreIds(order) {
    const byId = new Map(this.tracks().map((track) => [track.id, track]));
    this.list = new LinkedList();
    this.nodes.clear();
    for (const id of order) {
      const track = byId.get(id);
      if (!track) throw new PlaylistError(`a restore asked for ${id}, which is not in this playlist`);
      this.insert(track, this.list.length);
    }
  }

  undo() {
    if (!this.past.length) throw new PlaylistError("there is nothing to undo");
    const op = this.past.pop();
    if (op.kind === "add") this.take(op.trackId);
    else if (op.kind === "remove") this.insert(op.track, op.fromPos);
    else if (op.kind === "move") this.moveRaw(op.trackId, op.fromPos);
    else if (op.kind === "shuffle") this.restoreIds(op.before);
    else if (op.kind === "clear") this.restoreTracks(op.tracks);
    else throw new PlaylistError(`cannot undo ${op.kind}`);
    this.future.push(op);
    return op;
  }

  redo() {
    if (!this.future.length) throw new PlaylistError("there is nothing to redo");
    const op = this.future.pop();
    if (op.kind === "add") this.insert(op.track, op.toPos);
    else if (op.kind === "remove") this.take(op.trackId);
    else if (op.kind === "move") this.moveRaw(op.trackId, op.toPos);
    else if (op.kind === "shuffle") this.restoreIds(op.after);
    else if (op.kind === "clear") for (const id of this.ids()) this.take(id);
    else throw new PlaylistError(`cannot redo ${op.kind}`);
    this.past.push(op);
    return op;
  }

  checkInvariants() {
    let node = this.list.head;
    let previous = null;
    const seen = [];
    while (node !== null) {
      if (node.prev !== previous) throw new PlaylistError("a node's prev pointer is wrong");
      seen.push(node.track.id);
      previous = node;
      node = node.next;
    }
    if (previous !== this.list.tail) throw new PlaylistError("the tail is not the last node");
    if (seen.length !== this.list.length) throw new PlaylistError("the length disagrees with the chain");
    if (seen.length !== this.nodes.size) throw new PlaylistError("the id table holds a different number of tracks");
    if (new Set(seen).size !== seen.length) throw new PlaylistError("a track id appears twice");
  }
}

export function describe(op, lang = "en") {
  const ar = lang === "ar";
  if (op.kind === "add") return ar ? `أضفت ${op.trackId} في ${op.toPos + 1}` : `added ${op.trackId} at ${op.toPos + 1}`;
  if (op.kind === "remove") return ar ? `شلت ${op.trackId} من ${op.fromPos + 1}` : `removed ${op.trackId} from ${op.fromPos + 1}`;
  if (op.kind === "move") {
    return ar
      ? `نقلت ${op.trackId} من ${op.fromPos + 1} لـ ${op.toPos + 1}`
      : `moved ${op.trackId} from ${op.fromPos + 1} to ${op.toPos + 1}`;
  }
  if (op.kind === "shuffle") return ar ? `خلطت ${op.before.length} مقطع` : `shuffled ${op.before.length} tracks`;
  if (op.kind === "clear") return ar ? `فضّيت القائمة (${op.tracks.length} مقطع)` : `cleared the playlist (${op.tracks.length} tracks)`;
  return op.kind;
}

export function formatDuration(seconds) {
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const rest = seconds % 60;
  const pad = (value) => String(value).padStart(2, "0");
  return hours ? `${hours}:${pad(minutes)}:${pad(rest)}` : `${minutes}:${pad(rest)}`;
}
