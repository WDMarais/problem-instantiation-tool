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
const about = document.querySelector('.about');
let doc = null;  // views is empty on the reader's page, which shows one student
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
  const memoArg = memo !== '1' && /^(paper|worksheet)\//.test(doc) ? `&memo=${memo}` : '';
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
  history.replaceState(null, '', `?doc=${doc}&seed=${seed}${cls ? '&view=class' : ''}${memoArg}`);
  document.dispatchEvent(new Event('pit-shown'));
}

const id = s => String(s).padStart(4, '0');

// Folded, the header is one line: what's shown, whose it is, and Print. A link to a
// document opens folded (see the script in the page's head); More unfolds the rest.
function setSlim(slim) {
  document.documentElement.classList.toggle('slim', slim);
  more.textContent = slim ? 'More' : 'Less';
  more.setAttribute('aria-expanded', String(!slim));
  if (slim) setMenu(false);
  document.dispatchEvent(new Event('pit-folded'));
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
document.addEventListener('click', e => {
  if (!menu.hidden && !menu.contains(e.target) && !chooser.contains(e.target)) setMenu(false);
  if (!about.contains(e.target)) about.open = false;
});
document.addEventListener('keydown', e => {
  if (e.key !== 'Escape') return;
  if (!menu.hidden) { setMenu(false); chooser.focus(); }
  if (about.open) { about.open = false; about.querySelector('summary').focus(); }
});
// a click in the paper stays in its frame; what the page sees is the focus going there
window.addEventListener('blur', () => {
  if (document.activeElement === frame) about.open = false;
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
  views.length && params.get('view') === 'class' ? 'class' : 'one',
);
