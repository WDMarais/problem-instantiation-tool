// A teacher's classes and what was handed out to them, kept in this browser only.
//
// Names never reach the server: no link carries one, and nothing here is sent. The
// cost is that the classes live in one browser; a backup file moves them to another.
//
// Stored under one key, as { version: 1, classes: [{name, students: [name…]}],
// handouts: [{at, doc, source, cls, memo, students: [{seed, name}]}] }. A hand-out
// keeps its own copy of the names, so editing the class later can't change who
// had which paper.
const CLASSES_KEY = 'pit.classes';
const HANDOUTS_MAX = 50;

class ClassStoreError extends Error {}

// A pasted class list: a name a line, blank lines dropped, a spreadsheet's columns
// joined by a space.
function parseNames(text) {
  return text.split('\n').map(line => line.replace(/\s+/g, ' ').trim()).filter(Boolean);
}

function emptyStore() {
  return { version: 1, classes: [], handouts: [] };
}

const isText = x => typeof x === 'string';

// a store read back from the browser or a backup file: the shape, or a loud refusal
function checkStore(data) {
  const ok = data && data.version === 1
    && Array.isArray(data.classes) && Array.isArray(data.handouts)
    && data.classes.every(c => isText(c.name) && Array.isArray(c.students)
      && c.students.every(isText))
    && data.handouts.every(h => isText(h.doc) && isText(h.at) && Array.isArray(h.students)
      && h.students.every(s => Number.isInteger(s.seed) && isText(s.name)));
  if (!ok) throw new ClassStoreError('not a saved class list from this site');
  return data;
}

// The browser's storage can be missing (a private window, blocked site data) or
// hold something unreadable. Either way the panel still works for this visit;
// `writable` is false so a save never overwrites what couldn't be read.
function loadStore() {
  let raw;
  try {
    raw = localStorage.getItem(CLASSES_KEY);
  } catch {
    return { store: emptyStore(), writable: false, problem: "This browser won't keep classes." };
  }
  if (raw === null) return { store: emptyStore(), writable: true, problem: '' };
  try {
    return { store: checkStore(JSON.parse(raw)), writable: true, problem: '' };
  } catch (e) {
    console.error('saved classes unreadable', e);
    return {
      store: emptyStore(), writable: false,
      problem: "The classes saved in this browser can't be read, so nothing new is saved over them.",
    };
  }
}

function saveStore(store) {
  localStorage.setItem(CLASSES_KEY, JSON.stringify(store));
}

function putClass(store, name, students, was = name) {
  const rest = store.classes.filter(c => c.name !== was && c.name !== name);
  const classes = [...rest, { name, students }]
    .sort((a, b) => a.name.localeCompare(b.name, undefined, { numeric: true }));
  return { ...store, classes };
}

function dropClass(store, name) {
  return { ...store, classes: store.classes.filter(c => c.name !== name) };
}

const sameHandout = (a, b) => a.doc === b.doc && a.memo === b.memo && a.cls === b.cls
  && JSON.stringify(a.students) === JSON.stringify(b.students);

// newest first; copying the same list twice is one hand-out, not two
function addHandout(store, handout) {
  const rest = store.handouts.filter(h => !sameHandout(h, handout));
  return { ...store, handouts: [handout, ...rest].slice(0, HANDOUTS_MAX) };
}

function dropHandout(store, at) {
  return { ...store, handouts: store.handouts.filter(h => h.at !== at) };
}

// a backup brings its classes and hand-outs in beside the ones already here; a class
// of the same name is replaced by the backup's
function mergeStore(store, backup) {
  let merged = store;
  for (const c of backup.classes) merged = putClass(merged, c.name, c.students);
  for (const h of [...backup.handouts].reverse()) merged = addHandout(merged, h);
  merged.handouts.sort((a, b) => b.at.localeCompare(a.at));
  return merged;
}
