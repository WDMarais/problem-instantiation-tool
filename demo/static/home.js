// The front page's one live card: a paper, a question chip, a student number.
// Each change fetches that student's question and memo, generated on request.
const MAX_SEED = 9999;
const paper = document.getElementById('paper');
const chips = document.getElementById('chips');
const box = document.getElementById('question');
const seedShow = document.getElementById('seed-show');
const whole = document.getElementById('whole');
const classset = document.getElementById('classset');
// the tool's address: empty on its own host, absolute on the landing page's
const tool = document.body.dataset.tool;

let pid = paper.value;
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
  const qs = paper.selectedOptions[0].dataset.qs.split(',');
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

// nginx's busy (503), too-fast (429) and restarting (502) pages say how long to
// wait; the app's own timeout 503 doesn't, and a slow draw isn't worth re-running.
const MAX_WAIT_S = 30;

function retryAfter(r) {
  const h = r.headers.get('Retry-After');
  if (h === null) return null;
  let s = /^\s*\d+\s*$/.test(h) ? Number(h) : (Date.parse(h) - Date.now()) / 1000;
  if (Number.isNaN(s)) return null;
  return Math.min(Math.max(s, 0), MAX_WAIT_S);
}

async function load() {
  seedShow.textContent = `#${pad(seed)}`;
  whole.href = `${tool}/?doc=paper/${pid}&seed=${seed}`;
  classset.href = `${tool}/teachers?doc=paper/${pid}&seed=${seed}&view=class`;
  const ask = `/home/paper/${pid}?seed=${seed}&q=${encodeURIComponent(q)}`;
  pending = ask;
  box.classList.add('loading');
  let text;
  try {
    let r = await fetch(ask);
    const wait = r.ok ? null : retryAfter(r);
    if (wait !== null && pending === ask) {
      box.classList.remove('loading');
      box.innerHTML = '<p class="busy">Lots of people are asking at once. '
        + `Trying again in ${Math.ceil(wait)} s…</p>`;
      await new Promise(done => setTimeout(done, wait * 1000));
      if (pending !== ask) return;  // a later click took over
      box.classList.add('loading');
      r = await fetch(ask);
    }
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

paper.addEventListener('change', () => { pid = paper.value; renderChips(); load(); });
document.getElementById('next').addEventListener('click', () => { seed = draw(); load(); });

renderChips();
load();
