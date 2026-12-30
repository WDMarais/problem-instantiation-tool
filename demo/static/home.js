// The front page's one live card: a question from two versions of a paper, side by
// side, each with its memo. Each change fetches the pair, generated on request; New
// numbers changes the second version and leaves the first to compare it with.
const MAX_SEED = 9999;
const paper = document.getElementById('paper');
const chips = document.getElementById('chips');
const box = document.getElementById('question');
const shown = ['first-show', 'second-show'].map(i => document.getElementById(i));
const wholes = ['whole', 'whole-second'].map(i => document.getElementById(i));
const classset = document.getElementById('classset');
const prints = ['papers', 'memos'].map(i => document.getElementById(`print-${i}`));
// the tool's address: empty on its own host, absolute on the landing page's
const tool = document.body.dataset.tool;

let pid = paper.value;
let q = '1';
const first = draw(0);
let second = draw(first);
let pending = null;

function draw(...not) {
  let s;
  do { s = 1 + Math.floor(Math.random() * MAX_SEED); } while (not.includes(s));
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
  [first, second].forEach((seed, i) => {
    shown[i].textContent = `#${pad(seed)}`;
    wholes[i].href = `${tool}/?doc=paper/${pid}&seed=${seed}`;
  });
  classset.href = `${tool}/teachers?doc=paper/${pid}&seed=${second}&view=class`;
  // from the first version, which stays put: papers and memos opened apart still match
  prints.forEach((a, i) => {
    a.href = `${tool}/print/paper/${pid}?seed=${first}&count=4&copy=${['paper', 'memo'][i]}`;
  });
  const ask = `/home/paper/${pid}?seed=${first}&q=${encodeURIComponent(q)}&beside=${second}`;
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
document.getElementById('next').addEventListener('click', () => {
  second = draw(first, second);
  load();
});
// the two workings of a part open and close together (toggle doesn't bubble)
box.addEventListener('toggle', e => {
  const pair = e.target.closest('.pair');
  pair?.querySelectorAll('details').forEach(d => { d.open = e.target.open; });
}, true);

renderChips();
load();
