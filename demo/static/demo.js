// The picker, view switch, variant box and viewer. Each choice loads one student's
// /<doc>?seed=N, or the class set /classset/<doc>?seed=N, into the frame, generated
// on request; the address bar keeps ?doc=…&seed=… (and &view=class) so a reload or
// a shared link shows the same thing.
const MAX_SEED = 9999;
const frame = document.getElementById('frame');
const seedBox = document.getElementById('seed');
const seedLabel = document.getElementById('seed-label');
const nextButton = document.getElementById('next');
const status = document.getElementById('status');
const openLink = document.getElementById('open');
const docs = [...document.querySelectorAll('button.doc')];
const views = [...document.querySelectorAll('button[data-view]')];
const chooser = document.getElementById('choose');
const chosen = document.getElementById('chosen');
const menu = document.getElementById('menu');
const slimDoc = document.getElementById('slim-doc');
const more = document.getElementById('more');
let doc = null;
let seed = null;
let view = 'one';
// a paper with its memo ('1'), handed out before the memo is released ('0'), or
// the memo alone, sent afterwards ('only'): the address carries memo= unless '1'
const MEMO_SETTINGS = ['1', '0', 'only'];
let memo = '1';

const validSeed = s => Number.isInteger(s) && s >= 1 && s <= MAX_SEED;

function randomSeed(avoid) {
  let s;
  do { s = 1 + Math.floor(Math.random() * MAX_SEED); } while (s === avoid);
  return s;
}

function show(nextDoc, nextSeed, nextView = view) {
  doc = nextDoc;
  seed = nextSeed;
  view = nextView;
  const cls = view === 'class';
  const memoArg = memo !== '1' && doc.startsWith('paper/') ? `&memo=${memo}` : '';
  const src = cls ? `/classset/${doc}?seed=${seed}` : `/${doc}?seed=${seed}${memoArg}`;
  docs.forEach(b => b.setAttribute('aria-current', String(b.dataset.doc === doc)));
  // the chooser names what's shown, in the menu's own (already typeset) words
  chosen.innerHTML = docs.find(b => b.dataset.doc === doc).innerHTML;
  views.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.view === view)));
  // a class set runs down the class list from this student
  seedLabel.textContent = cls ? 'From student #' : 'Variant #';
  nextButton.textContent = cls ? 'New class set' : 'New variant';
  seedBox.value = seed;
  const memoOnly = memoArg === '&memo=only' ? ' memo' : '';
  slimDoc.innerHTML = `${chosen.innerHTML}<span class="slim-seed">${cls ? 'from ' : ''}#${id(seed)}${memoOnly}</span>`;
  openLink.href = src;
  status.textContent = 'Generating…';
  frame.src = src;
  // a whole class's papers hand out from the paper being shown, from its student on
  bulk.hidden = !doc.startsWith('paper/');
  setBulk(false);
  bulkLinks();
  history.replaceState(null, '', `?doc=${doc}&seed=${seed}${cls ? '&view=class' : ''}${memoArg}`);
}

const bulk = document.getElementById('bulk');
const bulkOpen = document.getElementById('bulk-open');
const bulkPanel = document.getElementById('bulk-panel');
const bulkCount = document.getElementById('bulk-count');
const bulkList = document.getElementById('bulk-list');
const bulkCopy = document.getElementById('bulk-copy');
const bulkMemo = document.getElementById('bulk-memo');
const bulkMemoCopy = document.getElementById('bulk-memo-copy');
const bulkClass = document.getElementById('bulk-class');
const classEdit = document.getElementById('bulk-class-edit');
const className = document.getElementById('bulk-class-name');
const bulkNames = document.getElementById('bulk-names');
const classNote = document.getElementById('bulk-class-note');
const classDelete = document.getElementById('bulk-class-delete');
const earlier = document.getElementById('bulk-earlier');
const earlierList = document.getElementById('bulk-earlier-list');
const bulkVersions = document.getElementById('bulk-versions');
const CLASS_MAX = 60;
let typedCount = 30;
// printed together, a whole class is more than a modest machine can lay out
const PRINT_MAX = 5;
const NEW_CLASS = '+new';
const SAVED_NOTE = classNote.textContent;

function setBulk(open) {
  bulkPanel.hidden = !open;
  bulkOpen.setAttribute('aria-expanded', String(open));
}

const id = s => String(s).padStart(4, '0');

// ── classes, kept in this browser (classes.js) ──
let { store, writable, problem } = loadStore();
// the class chosen: '' for numbers only, NEW_CLASS while one is being typed in
let chosenClass = '';

function keep(next) {
  store = next;
  if (!writable) return;
  try {
    saveStore(store);
  } catch {
    writable = false;
    problem = "This browser won't keep classes.";
  }
}

function classOptions() {
  bulkClass.replaceChildren(
    new Option('Numbers only', ''),
    ...store.classes.map(c => new Option(`${c.name} (${c.students.length})`, c.name)),
    new Option('New class…', NEW_CLASS),
  );
  bulkClass.value = chosenClass;
}

// the class to open with next time, in this browser
function rememberClass(name) {
  try { localStorage.setItem('pit.lastClass', name); } catch {}
}

function chooseClass(name) {
  chosenClass = name;
  const saved = store.classes.find(c => c.name === name);
  classEdit.hidden = name === '';
  // a saved class is chosen to be used; a new one, to be typed in
  classEdit.open = name === NEW_CLASS;
  className.value = saved ? saved.name : '';
  bulkNames.value = saved ? saved.students.join('\n') : '';
  classDelete.hidden = !saved;
  classNote.textContent = problem || SAVED_NOTE;
  rememberClass(name === NEW_CLASS ? '' : name);
  classOptions();
  if (!names().length) bulkCount.value = typedCount;
  bulkLinks();
  if (name === NEW_CLASS) className.focus();
}

const names = () => (chosenClass === '' ? [] : parseNames(bulkNames.value));

// a class is saved as soon as it has a name and someone in it; renamed in place
function saveClass() {
  const name = className.value.trim();
  const was = chosenClass === NEW_CLASS ? null : chosenClass;
  const list = names();
  if (!name || !list.length) return;
  if (name !== was && store.classes.some(c => c.name === name)) {
    classNote.textContent = `There's already a class called ${name}: give this one another name.`;
    return;
  }
  keep(putClass(store, name, list, was ?? name));
  chosenClass = name;
  rememberClass(name);
  classDelete.hidden = false;
  classNote.textContent = problem || SAVED_NOTE;
  classOptions();
}

// ── the lists ──
const listText = (listDoc, students, arg) => students
  .map(({ seed: s, name }) => {
    const link = `${location.origin}/?doc=${listDoc}&seed=${s}${arg}`;
    return name ? `${name} — #${id(s)} — ${link}` : `#${id(s)}  ${link}`;
  })
  .join('\n');

const shortName = d => docs.find(b => b.dataset.doc === d)?.dataset.short || d;

let handoutStudents = [];

// a few versions dealt round the class in turn, so neighbours on the list differ;
// 0 is one each
const versionCount = () => Number(bulkVersions.value);

// one link per student, down the class list from this one, wrapping past the last ID
function bulkLinks() {
  const listed = names();
  const named = listed.slice(0, CLASS_MAX);
  // a class list sets the count; without one, the box does, as last typed
  bulkCount.disabled = named.length > 0;
  if (!named.length) {
    typedCount = Math.min(CLASS_MAX, Math.max(1, Math.round(Number(bulkCount.value)) || 30));
  }
  const n = named.length || typedCount;
  bulkCount.value = n;
  // more versions than students is one each
  const versions = Math.min(versionCount() || n, n);
  handoutStudents = Array.from({ length: n }, (_, i) => ({
    seed: (seed - 1 + i % versions) % MAX_SEED + 1, name: named[i] || '',
  }));
  // held back, the memos are a second list, copied now and sent when it's time
  bulkList.value = listText(doc, handoutStudents, bulkMemo.checked ? '' : '&memo=0');
  memoList = listText(doc, handoutStudents, '&memo=only');
  bulkMemoCopy.hidden = bulkMemo.checked;
  bulkMemoCopy.textContent = 'Copy memo list, for later';
  const about = document.getElementById('bulk-about');
  const shared = versions < n
    ? `${versions} versions, #${id(seed)} to #${id(handoutStudents[versions - 1].seed)}, `
      + 'in turn down the list. '
    : '';
  about.textContent = shared + (bulkMemo.checked
    ? `A link for each student, from #${id(seed)} on, to their own paper with its `
      + 'memo at the end. Send each student theirs, or paste the list into the class group.'
    : `A link for each student, from #${id(seed)} on, to their own paper, without `
      + 'its memo. Copy the list, and the memo list waits under Earlier hand-outs: '
      + 'send it when the papers are done, and each student gets just their own memo.');
  if (listed.length > CLASS_MAX) {
    about.textContent +=
      ` Only the first ${CLASS_MAX} names have links: a list holds ${CLASS_MAX} at most.`;
  }
  bulkCopy.textContent = 'Copy list';
  // a few versions print whole, a copy of each to copy for the class
  const printed = Math.min(versions, PRINT_MAX);
  document.getElementById('bulk-few').textContent = versions < n && versions <= PRINT_MAX
    ? `Printing for them? The ${versions} versions print together, one copy each:`
    : `Printing for them? The first ${PRINT_MAX} print together:`;
  const base = `/print/${doc}?seed=${seed}&count=${printed}`;
  document.getElementById('bulk-papers').href = `${base}&copy=paper`;
  document.getElementById('bulk-memos').href = `${base}&copy=memo`;
}

let memoList = '';

// ── what was handed out, so its memo list can be sent later ──
function recordHandout() {
  keep(addHandout(store, {
    at: new Date().toISOString(),
    doc,
    source: shortName(doc),
    cls: chosenClass === NEW_CLASS ? className.value.trim() : chosenClass,
    memo: bulkMemo.checked,
    students: handoutStudents,
  }));
  showEarlier();
}

function showEarlier() {
  earlier.hidden = store.handouts.length === 0;
  earlierList.replaceChildren(...store.handouts.map(h => {
    const li = document.createElement('li');
    const when = new Date(h.at).toLocaleDateString(undefined, { day: 'numeric', month: 'short' });
    const what = document.createElement('span');
    const versions = new Set(h.students.map(s => s.seed)).size;
    const shared = versions < h.students.length ? ` in ${versions} versions` : '';
    what.textContent = `${h.source} · ${h.cls || 'numbers only'} · `
      + `from #${id(h.students[0].seed)} · ${h.students.length}${shared} · ${when}`;
    const button = (label, title, act) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.textContent = label;
      b.title = title;
      b.addEventListener('click', () => act(b));
      return b;
    };
    li.append(
      what,
      button('Memo list', 'Copy the memo links for this hand-out',
        b => copyList(listText(h.doc, h.students, '&memo=only'), b)),
      button('Links', 'Copy the paper links again',
        b => copyList(listText(h.doc, h.students, h.memo ? '' : '&memo=0'), b)),
      button('×', 'Forget this hand-out', () => { keep(dropHandout(store, h.at)); showEarlier(); }),
    );
    return li;
  }));
}

function backup() {
  const file = new Blob([JSON.stringify(store, null, 1)], { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(file);
  a.download = `chunkingtools-classes-${new Date().toISOString().slice(0, 10)}.json`;
  a.click();
  URL.revokeObjectURL(a.href);
}

async function restore(file) {
  try {
    keep(mergeStore(store, checkStore(JSON.parse(await file.text()))));
  } catch (e) {
    alert(`${file.name} isn't a class backup from this site, so nothing was restored.`);
    return;
  }
  classOptions();
  showEarlier();
  classNote.textContent = writable ? `Restored from ${file.name}.` : problem;
}

async function copyList(text, button) {
  try {
    await navigator.clipboard.writeText(text);
    button.textContent = 'Copied';
  } catch {
    // no clipboard access (an old browser, or not https): show it, selected to copy
    bulkList.value = text;
    bulkList.focus();
    bulkList.select();
    button.textContent = 'Selected: copy it';
  }
}

// Folded, the header is one line: what's shown, whose it is, and Print. A link to a
// document opens folded (see the script in the page's head); More unfolds the rest.
function setSlim(slim) {
  document.documentElement.classList.toggle('slim', slim);
  more.textContent = slim ? 'More' : 'Less';
  more.setAttribute('aria-expanded', String(!slim));
  if (slim) { setMenu(false); setBulk(false); }
}

// The papers show one exam board at a time: the open paper's, else the one last
// picked here, else the first. Picking a board keeps it for next time.
const boardButtons = [...menu.querySelectorAll('.boards button')];
const boardSections = [...menu.querySelectorAll('section.papers')];
function showBoard(board) {
  if (!boardButtons.some(b => b.dataset.board === board)) board = boardButtons[0]?.dataset.board;
  boardButtons.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.board === board)));
  boardSections.forEach(s => { s.hidden = boardButtons.length > 0 && s.dataset.board !== board; });
}
function openBoard() {
  const open = menu.querySelector('[aria-current="true"]')?.closest('section.papers');
  let kept = '';
  try { kept = localStorage.getItem('pit.board') || ''; } catch {}
  showBoard(open?.dataset.board || kept);
}
boardButtons.forEach(b => b.addEventListener('click', () => {
  try { localStorage.setItem('pit.board', b.dataset.board); } catch {}
  showBoard(b.dataset.board);
}));

function setMenu(open) {
  if (open) openBoard();
  menu.hidden = !open;
  chooser.setAttribute('aria-expanded', String(open));
  if (open) menu.querySelector('[aria-current="true"]')?.focus();
}

// A sheet is fixed A4 pages; on a screen narrower than a page, show the page whole
// rather than a corner of it. Screen only: printing still gets the real A4.
function fitSheet() {
  const sheet = frame.contentDocument;
  if (!sheet?.querySelector('.page')) return;
  const zoom = Math.min(1, frame.clientWidth / sheet.documentElement.scrollWidth);
  if (zoom === 1) return;
  const style = sheet.createElement('style');
  style.textContent = `@media screen { body { zoom: ${zoom.toFixed(3)}; } }`;
  sheet.head.append(style);
}

// the frame fills what the (sticky, on a phone) toolbar leaves of the screen
const toolbar = document.getElementById('toolbar');
const measureBar = () =>
  document.documentElement.style.setProperty('--bar', `${toolbar.offsetHeight}px`);
new ResizeObserver(measureBar).observe(toolbar);

frame.addEventListener('load', () => { status.textContent = ''; fitSheet(); });
chooser.addEventListener('click', () => setMenu(menu.hidden));
more.addEventListener('click', () => setSlim(!document.documentElement.classList.contains('slim')));
bulkOpen.addEventListener('click', () => setBulk(bulkPanel.hidden));
bulkCount.addEventListener('change', bulkLinks);
bulkMemo.addEventListener('change', bulkLinks);
bulkVersions.addEventListener('change', () => {
  try { localStorage.setItem('pit.versions', bulkVersions.value); } catch {}
  bulkLinks();
});
bulkNames.addEventListener('input', () => {
  // the box shows the list's length while there is one; cleared, the typed count returns
  if (!names().length) bulkCount.value = typedCount;
  bulkLinks();
  saveClass();
});
className.addEventListener('input', saveClass);
bulkClass.addEventListener('change', () => chooseClass(bulkClass.value));
classDelete.addEventListener('click', () => {
  if (!confirm(`Delete the class ${chosenClass} from this browser?`)) return;
  keep(dropClass(store, chosenClass));
  chooseClass('');
});
document.getElementById('bulk-backup').addEventListener('click', backup);
document.getElementById('bulk-restore').addEventListener('change', e => {
  if (e.target.files[0]) restore(e.target.files[0]);
  e.target.value = '';
});
bulkCopy.addEventListener('click', () => { copyList(bulkList.value, bulkCopy); recordHandout(); });
bulkMemoCopy.addEventListener('click', () => copyList(memoList, bulkMemoCopy));
document.addEventListener('click', e => {
  if (!menu.hidden && !menu.contains(e.target) && !chooser.contains(e.target)) setMenu(false);
  if (!bulkPanel.hidden && !bulk.contains(e.target)) setBulk(false);
});
document.addEventListener('keydown', e => {
  if (e.key !== 'Escape') return;
  if (!menu.hidden) { setMenu(false); chooser.focus(); }
  if (!bulkPanel.hidden) { setBulk(false); bulkOpen.focus(); }
});
// a new document keeps the variant number: it's the student's, as in a class set
docs.forEach(b => b.addEventListener('click', () => { setMenu(false); show(b.dataset.doc, seed); }));
views.forEach(b => b.addEventListener('click', () => show(doc, seed, b.dataset.view)));
nextButton.addEventListener('click', () => show(doc, randomSeed(seed)));
seedBox.addEventListener('change', () => {
  const s = Number(seedBox.value);
  if (validSeed(s)) show(doc, s);
  else seedBox.value = seed;
});
// Facebook's and Instagram's built-in browsers ignore print(), so the button would
// do nothing at all; there, say how to get to a browser that prints
const inApp = /FBAN|FBAV|FB_IAB|Instagram/.test(navigator.userAgent);
document.getElementById('print').addEventListener('click', () => {
  if (inApp) {
    alert("Facebook's built-in browser can't print. Tap ⋯ (top right) and choose "
      + "Open in browser, then Print from there.");
  } else {
    frame.contentWindow.print();
  }
});

setSlim(document.documentElement.classList.contains('slim'));
// the versions last chosen in this browser, if still on offer
try {
  const v = localStorage.getItem('pit.versions');
  if ([...bulkVersions.options].some(o => o.value === v)) bulkVersions.value = v;
} catch {}
const params = new URLSearchParams(location.search);
const wanted = docs.find(b => b.dataset.doc === params.get('doc')) || docs[0];
const s0 = Number(params.get('seed'));
memo = MEMO_SETTINGS.includes(params.get('memo')) ? params.get('memo') : '1';
show(
  wanted.dataset.doc,
  validSeed(s0) ? s0 : randomSeed(),
  params.get('view') === 'class' ? 'class' : 'one',
);
// the class last chosen in this browser comes back, with its earlier hand-outs
let lastClass = '';
try { lastClass = localStorage.getItem('pit.lastClass') || ''; } catch {}
chooseClass(store.classes.some(c => c.name === lastClass) ? lastClass : '');
showEarlier();
