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
const bulkNames = document.getElementById('bulk-names');
const CLASS_MAX = 60;
let typedCount = 30;
// printed together, a whole class is more than a modest machine can lay out
const PRINT_MAX = 5;

function setBulk(open) {
  bulkPanel.hidden = !open;
  bulkOpen.setAttribute('aria-expanded', String(open));
}

const id = s => String(s).padStart(4, '0');

// A pasted class list: a name a line, blank lines dropped, a spreadsheet's columns
// joined by a space. The names only label the copied lists; no link carries one.
function classList() {
  return bulkNames.value.split('\n')
    .map(line => line.replace(/\s+/g, ' ').trim())
    .filter(Boolean);
}

// one link per student, down the class list from this one, wrapping past the last ID
function bulkLinks() {
  const pasted = classList();
  const names = pasted.slice(0, CLASS_MAX);
  // a class list sets the count; without one, the box does, as last typed
  bulkCount.disabled = names.length > 0;
  if (!names.length) {
    typedCount = Math.min(CLASS_MAX, Math.max(1, Math.round(Number(bulkCount.value)) || 30));
  }
  const n = names.length || typedCount;
  bulkCount.value = n;
  const students = Array.from({ length: n }, (_, i) => (seed - 1 + i) % MAX_SEED + 1);
  const list = arg => students
    .map((s, i) => {
      const link = `${location.origin}/?doc=${doc}&seed=${s}${arg}`;
      return names.length ? `${names[i]} — #${id(s)} — ${link}` : `#${id(s)}  ${link}`;
    })
    .join('\n');
  // held back, the memos are a second list, copied now and sent when it's time
  bulkList.value = list(bulkMemo.checked ? '' : '&memo=0');
  memoList = list('&memo=only');
  bulkMemoCopy.hidden = bulkMemo.checked;
  bulkMemoCopy.textContent = 'Copy memo list, for later';
  document.getElementById('bulk-about').textContent = bulkMemo.checked
    ? `A link for each student, from #${id(seed)} on, to their own paper with its `
      + 'memo at the end. Send each student theirs, or paste the list into the class group.'
    : `A link for each student, from #${id(seed)} on, to their own paper, without `
      + 'its memo. Copy the memo list too and keep it: send it when the papers are done, '
      + 'and each student gets just their own memo.';
  if (pasted.length > CLASS_MAX) {
    document.getElementById('bulk-about').textContent +=
      ` Only the first ${CLASS_MAX} names have links: a list holds ${CLASS_MAX} at most.`;
  }
  bulkCopy.textContent = 'Copy list';
  const base = `/print/${doc}?seed=${seed}&count=${Math.min(n, PRINT_MAX)}`;
  document.getElementById('bulk-papers').href = `${base}&copy=paper`;
  document.getElementById('bulk-memos').href = `${base}&copy=memo`;
}

let memoList = '';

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

function setMenu(open) {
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
bulkNames.addEventListener('input', () => {
  // the box shows the list's length while there is one; cleared, the typed count returns
  if (!classList().length) bulkCount.value = typedCount;
  bulkLinks();
});
bulkCopy.addEventListener('click', () => copyList(bulkList.value, bulkCopy));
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
const params = new URLSearchParams(location.search);
const wanted = docs.find(b => b.dataset.doc === params.get('doc')) || docs[0];
const s0 = Number(params.get('seed'));
memo = MEMO_SETTINGS.includes(params.get('memo')) ? params.get('memo') : '1';
show(
  wanted.dataset.doc,
  validSeed(s0) ? s0 : randomSeed(),
  params.get('view') === 'class' ? 'class' : 'one',
);
