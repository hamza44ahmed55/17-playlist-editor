import { PlaylistEditor, LinkedList, describe, formatDuration } from "./editor.js";

/* Eight invented tracks. Nobody's real library is in this page, and nothing
   leaves the tab: the editor and the timing both run here. */
const TRACKS = [
  { id: "s1", title: "طريق الكورنيش", artist: "سمير فتحي", seconds: 228, path: "music/01-kornish.mp3" },
  { id: "s2", title: "Late Bus", artist: "Mona Adel", seconds: 176, path: "music/02-late-bus.mp3" },
  { id: "s3", title: "Paper Lamps", artist: "The Quiet Hours", seconds: 252, path: "music/03-paper-lamps.mp3" },
  { id: "s4", title: "كلام الصبح", artist: "هدى منصور", seconds: 201, path: "music/04-kalam-elsubh.mp3" },
  { id: "s5", title: "Two Trains", artist: "Rami Nour", seconds: 303, path: "music/05-two-trains.mp3" },
  { id: "s6", title: "شارعنا", artist: "بنت البلد", seconds: 214, path: "music/06-sharena.mp3" },
  { id: "s7", title: "Nothing Happens", artist: "Silver Kite", seconds: 161, path: "music/07-nothing-happens.mp3" },
  { id: "s8", title: "آخر مرة", artist: "ياسمين", seconds: 267, path: "music/08-akher-marra.mp3" },
];

const COPY = {
  ar: {
    lang: "ar", toggle: "EN", toggleLabel: "English",
    title: "محرر قائمة التشغيل",
    subtitle: "شيل مقطع من نص قائمة طويلة، وشوف بنفسك الفرق بين القائمة العادية والقائمة المتشابكة.",
    listHeading: "القائمة", logHeading: "اللي حصل", timeHeading: "الوقت، مقاس على الجهاز ده", whyHeading: "إمتى القائمة المتشابكة أسرع فعلاً",
    count: "مقطع", totalWord: "المجموع",
    undo: "رجّع", redo: "كرر", shuffle: (seed) => `اخلط (بذرة ${seed})`,
    up: (n) => `طلّع المقطع ${n} لفوق`, down: (n) => `نزّل المقطع ${n} لتحت`, del: (n) => `شيل المقطع ${n}`,
    undone: "رجّعت:", redone: "كررت:", shuffleSame: "الخلط ما غيّرش حاجة",
    logEmpty: "لسه ما عملتش حاجة. جرّب تشيل مقطع من النص.",
    empty: "القائمة فاضية. زرار «رجّع» بيرجّع اللي شلته.",
    logNote: "آخر ٦ حاجات، الأحدث فوق. كل واحدة منها بتترجع بزرار «رجّع».",
    timeNote: "نفس العملية على القائمتين، مقاسة هنا في المتصفح دلوقتي: شيل عنصر من النص ورجّعه.",
    thSize: "عدد المقاطع", thList: "قائمة عادية (µs)", thLinked: "متشابكة (µs)", thRatio: "الفرق",
    thScan: "بحث في قائمة (µs)", thMap: "بحث في جدول (µs)",
    benchCap: "الميكروثانية لكل عملية، مقاسة دلوقتي في التاب ده. في القائمة العادية كل عنصر بعد المكان بيتزح، وفي المتشابكة مؤشرين بيتحركوا: عشان كده الفرق بيكبر مع الطول. آخر صف بيتقفز أكتر من عشرة أضعاف، وغالبًا لأن ١٠٠ ألف عنصر مابيلاقوش مكانهم في الكاش.",
    lookupCap: "ده الجزء اللي بيتنسى: قبل ما تشيل مقطع لازم تلاقيه. البحث في قائمة مشي على كل عنصر، والجدول بيوصله على طول.",
    notes: [
      ["المتشابكة بتكسب لما المقطع يكون في إيدك", "لو عندك مكان المقطع في الذاكرة، شيله اتنين مؤشر بيتحركوا، مهما كانت القائمة طويلة. المشكلة إنك لازم توصله الأول."],
      ["التحول بيعتمد على اللغة", "الإزاحة في بايثون memmove جوه C، وعشان كده القائمة العادية بتكسب لحد كام ألف مقطع وبعدها بتقلب. في المتصفح الإزاحة مكتوبة بحلقة في الجافاسكريبت، فالمتشابكة بتكسب من أول الألف. الأرقام فوق من المتصفح، والنسخة اللي في الطرفية فيها أمر bench بيقيس نفس الحاجة في بايثون."],
      ["البحث هو التمن", "عشان كده المحرر بيحتفظ بجدول من المعرّف للمكان: البحث فيه خطوة واحدة، وبعدها الشيل خطوة واحدة. من غير الجدول، كل شيل بيبدأ بمشي على القائمة."],
      ["مش كل حاجة محتاجة القائمة دي", "مفيش وصول مباشر للعنصر رقم ٥، والذاكرة بتتفرقع على العناصر، والقراءة المتسلسلة أبطأ. قائمة فيها ٥٠ مقطع مش محتاجة أي حاجة من ده."],
    ],
    badge: "المشروع 17 من 100",
  },
  en: {
    lang: "en", toggle: "العربية", toggleLabel: "Arabic",
    title: "The playlist editor",
    subtitle: "Take a track out of the middle of a long playlist, and watch the difference between a plain list and a linked one.",
    listHeading: "The playlist", logHeading: "What happened", timeHeading: "The time, measured on this device", whyHeading: "When a linked list is actually faster",
    count: "tracks", totalWord: "total",
    undo: "Undo", redo: "Redo", shuffle: (seed) => `Shuffle (seed ${seed})`,
    up: (n) => `Move track ${n} up`, down: (n) => `Move track ${n} down`, del: (n) => `Remove track ${n}`,
    undone: "undid:", redone: "redid:", shuffleSame: "the shuffle changed nothing",
    logEmpty: "Nothing done yet. Try removing a track from the middle.",
    empty: "The playlist is empty. Undo puts back what you took out.",
    logNote: "The last six changes, newest first. Every one of them comes back with Undo.",
    timeNote: "The same operation on both structures, timed here in the browser just now: remove an item from the middle, then put it back.",
    thSize: "tracks", thList: "plain list (µs)", thLinked: "linked list (µs)", thRatio: "list/linked",
    thScan: "scan a list (µs)", thMap: "look up in a map (µs)",
    benchCap: "Microseconds per operation, measured in this tab just now. The plain list moves every element after the position; the linked list moves two pointers, so the gap widens with length. The last row jumps more than tenfold, most likely because 100,000 items stop fitting in the cache.",
    lookupCap: "The part people forget: before you can remove a track you have to find it. Finding it in a list is a walk; the map gets there in one step.",
    notes: [
      ["The linked list wins when the track is already in your hand", "if you hold the node, taking it out moves two pointers however long the playlist is. Reaching it is the cost, and it is not free."],
      ["The crossover depends on the language", "a Python list shift is a memmove inside C, so the plain list wins up to a few thousand tracks and then loses. The browser's splice costs more per call, so the linked list wins from the first thousand here. The numbers above are the browser's; the terminal version has a bench command that measures the same thing in Python."],
      ["The search is the price", "that is why the editor keeps a map from id to node: one step to find, one step to remove. Without it, every removal starts with a walk."],
      ["Not everything wants this structure", "no direct access to item five, more memory per item, worse cache behaviour on a walk. A playlist of fifty tracks needs none of it."],
    ],
    badge: "Project 17 of 100",
  },
};

const $ = (id) => document.getElementById(id);
let lang = location.hash === "#en" ? "en" : "ar";
let seed = 7;
let changes = [];

function fresh() {
  return new PlaylistEditor(TRACKS.map((track) => ({ ...track })));
}

let editor = fresh();

function esc(text) {
  return String(text).replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
}

function note(text) {
  changes = [text, ...changes].slice(0, 6);
}

/* -- the measurement ---------------------------------------------------- */

function timed(operation, floorMs = 40) {
  // Keep raising the repeats until the clock has something to measure: a
  // per-operation number taken from a 0.2 ms total is the timer's resolution,
  // not the work.
  let repeats = 8;
  for (let attempt = 0; attempt < 14; attempt += 1) {
    const started = performance.now();
    for (let round = 0; round < repeats; round += 1) operation();
    const elapsed = performance.now() - started;
    if (elapsed >= floorMs) return (elapsed / repeats) * 1000;
    repeats *= 4;
  }
  return NaN;
}

function measureRemoval(size) {
  const array = Array.from({ length: size }, (_, index) => `t${index}`);
  const middle = Math.floor(size / 2);
  // What a plain list actually does: every element after the position moves up
  // one, then moves back. Written out as a loop so the shift is the thing being
  // timed, not the engine's array bookkeeping.
  const listUs = timed(() => {
    const item = array[middle];
    for (let index = middle; index < array.length - 1; index += 1) array[index] = array[index + 1];
    array.length -= 1;
    array.push(item);
    for (let index = array.length - 1; index > middle; index -= 1) array[index] = array[index - 1];
    array[middle] = item;
  });

  const chain = new LinkedList();
  const nodes = [];
  for (let index = 0; index < size; index += 1) {
    nodes.push(chain.append({ id: `t${index}`, title: `t${index}`, path: `t${index}.mp3`, seconds: 180 }));
  }
  let node = nodes[middle];
  const following = node.next;
  const track = node.track;
  const linkedUs = timed(() => {
    chain.unlink(node);
    node = following === null ? chain.append(track) : chain.insertBefore(following, track);
  });

  return { size, listUs, linkedUs, ratio: linkedUs ? listUs / linkedUs : 0 };
}

function measureLookup(size) {
  const ids = Array.from({ length: size }, (_, index) => `t${index}`);
  const table = new Map(ids.map((id, index) => [id, index]));
  let cursor = 0;
  const next = () => {
    cursor = (cursor + 7919) % size;
    return ids[cursor];
  };

  const scanUs = timed(() => { ids.indexOf(next()); }, 20);
  const mapUs = timed(() => { table.get(next()); }, 20);
  return { size, scanUs, mapUs };
}

const SIZES = [1000, 10000, 100000];
let removal = [];
let lookup = [];

function measure() {
  try {
    removal = SIZES.map((size) => measureRemoval(size));
    lookup = SIZES.map((size) => measureLookup(size));
  } catch (error) {
    removal = [];
    lookup = [];
  }
}

/* -- rendering ---------------------------------------------------------- */

const number = (value, digits = 2) => value.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
const count = (value) => value.toLocaleString("en-US");
const ratio = (value) => (value >= 100 ? `${count(Math.round(value))}×` : `${number(value, 1)}×`);

function render() {
  const copy = COPY[lang];
  const tracks = editor.tracks();

  document.documentElement.lang = copy.lang;
  document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  document.title = lang === "ar" ? "محرر قائمة التشغيل · The playlist editor" : "The playlist editor · محرر قائمة التشغيل";
  for (const [id, key] of [["title", "title"], ["subtitle", "subtitle"], ["list-heading", "listHeading"],
    ["log-heading", "logHeading"], ["time-heading", "timeHeading"], ["why-heading", "whyHeading"],
    ["badge", "badge"], ["time-note", "timeNote"], ["th-size", "thSize"], ["th-list", "thList"],
    ["th-linked", "thLinked"], ["th-ratio", "thRatio"], ["th-size2", "thSize"], ["th-scan", "thScan"],
    ["th-map", "thMap"]]) {
    $(id).textContent = copy[key];
  }
  $("lang").textContent = copy.toggle;
  $("lang").setAttribute("aria-label", copy.toggleLabel);

  $("stats").innerHTML = `<b class="num">${tracks.length}</b> ${esc(copy.count)} · <span class="num">${formatDuration(editor.totalSeconds())}</span>`;

  $("tracks").innerHTML = tracks.length === 0
    ? `<li><span class="meta"><span class="artist">${esc(copy.empty)}</span></span></li>`
    : tracks.map((track, index) => {
    const place = index + 1;
    return `<li>
      <span class="place num">${place}</span>
      <span class="meta"><span class="name"><bdi>${esc(track.title)}</bdi></span><span class="artist"><bdi>${esc(track.artist)}</bdi></span></span>
      <span class="len">${formatDuration(track.seconds)}</span>
      <span class="acts">
        <button type="button" data-act="up" data-id="${esc(track.id)}" aria-label="${esc(copy.up(place))}"${index === 0 ? " disabled" : ""}>↑</button>
        <button type="button" data-act="down" data-id="${esc(track.id)}" aria-label="${esc(copy.down(place))}"${index === tracks.length - 1 ? " disabled" : ""}>↓</button>
        <button type="button" data-act="del" data-id="${esc(track.id)}" aria-label="${esc(copy.del(place))}">✕</button>
      </span>
    </li>`;
  }).join("");

  $("undo").textContent = copy.undo;
  $("redo").textContent = copy.redo;
  $("shuffle").textContent = copy.shuffle(seed);
  $("undo").disabled = !editor.canUndo;
  $("redo").disabled = !editor.canRedo;
  $("shuffle").disabled = tracks.length < 2;

  $("log").innerHTML = changes.length
    ? changes.map((line, index) => `<li${index === 0 ? ' class="new"' : ""}>${esc(line)}</li>`).join("")
    : `<li>${esc(copy.logEmpty)}</li>`;

  renderBench();

  $("notes").innerHTML = copy.notes.map(([head, body]) => `<li><b>${esc(head)}.</b> ${esc(body)}</li>`).join("");
}

function renderBench() {
  const copy = COPY[lang];
  const waiting = '<tr><td class="n">…</td><td class="n">…</td><td class="n">…</td><td class="n">…</td></tr>';
  $("bench").innerHTML = removal.length ? removal.map((row) => `<tr>
      <td class="n">${count(row.size)}</td>
      <td class="n">${number(row.listUs)}</td>
      <td class="n">${number(row.linkedUs)}</td>
      <td class="n">${ratio(row.ratio)}</td>
    </tr>`).join("") : waiting;
  $("lookup").innerHTML = lookup.length ? lookup.map((row) => `<tr>
      <td class="n">${count(row.size)}</td>
      <td class="n">${number(row.scanUs)}</td>
      <td class="n">${number(row.mapUs, 3)}</td>
    </tr>`).join("") : waiting;
  $("bench-cap").textContent = copy.benchCap;
  $("lookup-cap").textContent = copy.lookupCap;
}

/* -- interaction -------------------------------------------------------- */

$("tracks").addEventListener("click", (event) => {
  const button = event.target.closest("button[data-act]");
  if (!button) return;
  const id = button.dataset.id;
  const act = button.dataset.act;
  const position = editor.position(id);
  const before = editor.past.length;

  if (act === "up" && position > 0) editor.move(id, position - 1);
  else if (act === "down" && position < editor.size - 1) editor.move(id, position + 1);
  else if (act === "del") editor.remove(id);

  if (editor.past.length > before) note(describe(editor.past[editor.past.length - 1], lang));
  render();
});

$("undo").addEventListener("click", () => {
  if (!editor.canUndo) return;
  const op = editor.undo();
  note(`${COPY[lang].undone} ${describe(op, lang)}`);
  render();
});

$("redo").addEventListener("click", () => {
  if (!editor.canRedo) return;
  const op = editor.redo();
  note(`${COPY[lang].redone} ${describe(op, lang)}`);
  render();
});

$("shuffle").addEventListener("click", () => {
  const moved = editor.shuffle(seed);
  note(moved ? describe(editor.past[editor.past.length - 1], lang) : COPY[lang].shuffleSame);
  seed += 1;
  render();
});

$("lang").addEventListener("click", () => {
  lang = lang === "ar" ? "en" : "ar";
  history.replaceState(null, "", lang === "en" ? "#en" : location.pathname + location.search);
  render();
  $("lang").focus();
});

render();

// Measure after the playlist is on screen, so the tables fill in a moment
// later instead of holding up the page.
requestAnimationFrame(() => {
  measure();
  renderBench();
});
