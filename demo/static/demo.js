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
let doc = null;
let seed = null;
let view = 'one';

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
  const src = cls ? `/classset/${doc}?seed=${seed}` : `/${doc}?seed=${seed}`;
  docs.forEach(b => b.setAttribute('aria-current', String(b.dataset.doc === doc)));
  views.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.view === view)));
  // a class set runs down the class list from this student
  seedLabel.textContent = cls ? 'From student #' : 'Variant #';
  nextButton.textContent = cls ? 'New class set' : 'New variant';
  seedBox.value = seed;
  openLink.href = src;
  status.textContent = 'Generating…';
  frame.src = src;
  history.replaceState(null, '', `?doc=${doc}&seed=${seed}${cls ? '&view=class' : ''}`);
}

frame.addEventListener('load', () => { status.textContent = ''; });
// a new document keeps the variant number: it's the student's, as in a class set
docs.forEach(b => b.addEventListener('click', () => show(b.dataset.doc, seed)));
views.forEach(b => b.addEventListener('click', () => show(doc, seed, b.dataset.view)));
nextButton.addEventListener('click', () => show(doc, randomSeed(seed)));
seedBox.addEventListener('change', () => {
  const s = Number(seedBox.value);
  if (validSeed(s)) show(doc, s);
  else seedBox.value = seed;
});
document.getElementById('print').addEventListener('click', () => frame.contentWindow.print());

const params = new URLSearchParams(location.search);
const wanted = docs.find(b => b.dataset.doc === params.get('doc')) || docs[0];
const s0 = Number(params.get('seed'));
show(
  wanted.dataset.doc,
  validSeed(s0) ? s0 : randomSeed(),
  params.get('view') === 'class' ? 'class' : 'one',
);
