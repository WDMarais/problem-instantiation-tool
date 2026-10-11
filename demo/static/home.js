// The front page's one live card: a paper tab, a question chip, a student number.
// Each change fetches that student's question and memo, generated on request.
const MAX_SEED = 9999;
const tabs = [...document.querySelectorAll('.tabs button')];
const chips = document.getElementById('chips');
const box = document.getElementById('question');
const seedShow = document.getElementById('seed-show');
const whole = document.getElementById('whole');
const classset = document.getElementById('classset');
// the tool's address: empty on its own host, absolute on the landing page's
const tool = document.body.dataset.tool;

let pid = tabs[0].dataset.pid;
let q = '1';
let seed = 0;
seed = draw();
let pending = null;

function draw() {
  let s;
  do { s = 1 + Math.floor(Math.random() * MAX_SEED); } while (s === seed);
  return s;
}

function pad(n) { return String(n).padStart(4, '0'); }

function renderChips() {
  const tab = tabs.find(t => t.dataset.pid === pid);
  tabs.forEach(t => t.setAttribute('aria-selected', String(t === tab)));
  const qs = tab.dataset.qs.split(',');
  if (!qs.includes(q)) q = qs[0];
  chips.replaceChildren(...qs.map(n => {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = `Q${n}`;
    b.setAttribute('aria-pressed', String(n === q));
    b.addEventListener('click', () => { q = n; renderChips(); load(); });
    return b;
  }));
}

async function load() {
  seedShow.textContent = `#${pad(seed)}`;
  whole.href = `${tool}/?doc=paper/${pid}&seed=${seed}`;
  classset.href = `${tool}/?doc=paper/${pid}&seed=${seed}&view=class`;
  const ask = `/home/paper/${pid}?seed=${seed}&q=${encodeURIComponent(q)}`;
  pending = ask;
  box.classList.add('loading');
  let text;
  try {
    const r = await fetch(ask);
    if (!r.ok) throw new Error(`${r.status}`);
    text = await r.text();
  } catch (e) {
    if (pending !== ask) return;
    box.classList.remove('loading');
    box.innerHTML = '<p class="error">That one didn\'t load. Try New numbers again.</p>';
    return;
  }
  if (pending !== ask) return;  // a later click won
  box.innerHTML = text;
  box.classList.remove('loading');
  box.classList.remove('fresh');
  void box.offsetWidth;  // restart the highlight
  box.classList.add('fresh');
}

tabs.forEach(t => t.addEventListener('click', () => {
  pid = t.dataset.pid; renderChips(); load();
}));
document.getElementById('next').addEventListener('click', () => { seed = draw(); load(); });

renderChips();
load();
