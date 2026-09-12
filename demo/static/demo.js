// The picker, variant box and viewer. Each choice loads /<doc>?seed=N into the
// frame, generated on request; the address bar keeps ?doc=…&seed=… so a reload or
// a shared link shows the same variant.
const MAX_SEED = 9999;
const frame = document.getElementById('frame');
const seedBox = document.getElementById('seed');
const status = document.getElementById('status');
const openLink = document.getElementById('open');
const docs = [...document.querySelectorAll('button.doc')];
let doc = null;
let seed = null;

const validSeed = s => Number.isInteger(s) && s >= 1 && s <= MAX_SEED;

function randomSeed(avoid) {
  let s;
  do { s = 1 + Math.floor(Math.random() * MAX_SEED); } while (s === avoid);
  return s;
}

function show(nextDoc, nextSeed) {
  doc = nextDoc;
  seed = nextSeed;
  const src = `/${doc}?seed=${seed}`;
  docs.forEach(b => b.setAttribute('aria-current', String(b.dataset.doc === doc)));
  seedBox.value = seed;
  openLink.href = src;
  status.textContent = 'Generating…';
  frame.src = src;
  history.replaceState(null, '', `?doc=${doc}&seed=${seed}`);
}

frame.addEventListener('load', () => { status.textContent = ''; });
// a new document keeps the variant number: it's the student's, as in a class set
docs.forEach(b => b.addEventListener('click', () => show(b.dataset.doc, seed)));
document.getElementById('next').addEventListener('click', () => show(doc, randomSeed(seed)));
seedBox.addEventListener('change', () => {
  const s = Number(seedBox.value);
  if (validSeed(s)) show(doc, s);
  else seedBox.value = seed;
});
document.getElementById('print').addEventListener('click', () => frame.contentWindow.print());

const params = new URLSearchParams(location.search);
const wanted = docs.find(b => b.dataset.doc === params.get('doc')) || docs[0];
const s0 = Number(params.get('seed'));
show(wanted.dataset.doc, validSeed(s0) ? s0 : randomSeed());
