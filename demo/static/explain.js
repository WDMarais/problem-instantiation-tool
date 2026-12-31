// Explain and drawn items (worksheets.items): the student writes their answer in the
// box under the question (or draws it on paper, where there is no box), then opens
// the memo and ticks the points they made. The
// ticks give the line's mark by the engine's rule (problem_instantiation_tool.
// points, copied below and tested against it), handed to self-marking, which the
// student can still change.
//
// The written answers and the ticks stay in this browser, per paper and variant,
// like the marks; nothing is sent anywhere.
const mount = document.querySelector('.pit-selfmark, .pit-explain');
const items = [...document.querySelectorAll('.explain')];
const rows = [...document.querySelectorAll('.memo-row[data-explain]')];
const KEY = mount && `explain:${mount.dataset.doc}:${mount.dataset.seed}`;

function load() {
  try {
    const got = JSON.parse(localStorage.getItem(KEY)) || {};
    return { text: got.text || {}, ticks: got.ticks || {} };
  } catch { return { text: {}, ticks: {} }; }
}
function save(state) {
  try { localStorage.setItem(KEY, JSON.stringify(state)); } catch { /* not kept */ }
}

// the engine's rule: per group, the points that count (ticked, and with the point
// each needs), up to the group's cap; never past the item's marks
export function marksFor(rule, ticks) {
  const ticked = new Set(ticks);
  const counts = i => ticked.has(i) && (rule.needs[i] == null || counts(rule.needs[i]));
  let total = 0;
  let start = 0;
  for (const g of rule.groups) {
    let n = 0;
    for (let i = start; i < start + g.size; i++) if (counts(i)) n++;
    total += Math.min(g.cap, n);
    start += g.size;
  }
  return Math.min(total, rule.marks);
}

if (mount && rows.length) {
  const state = load();

  for (const item of items) {
    const num = item.dataset.num;
    const box = item.querySelector('.explain-text');
    box.value = state.text[num] || '';
    box.placeholder = 'Write your answer, then open the memo and tick the points you made.';
    box.addEventListener('input', () => {
      state.text[num] = box.value;
      save(state);
    });
  }

  for (const row of rows) {
    const num = row.querySelector('.memo-num').textContent.trim();
    const rule = JSON.parse(row.dataset.explain);
    state.ticks[num] ||= [];
    const boxes = [];
    for (const pt of row.querySelectorAll('.ex-pt')) {
      const i = Number(pt.dataset.pt);
      const tick = document.createElement('input');
      tick.type = 'checkbox';
      tick.checked = state.ticks[num].includes(i);
      tick.setAttribute('aria-label', 'I made this point');
      pt.classList.add('ex-live');
      pt.append(tick);
      boxes.push([i, tick]);
      tick.addEventListener('change', () => {
        state.ticks[num] = boxes.filter(([, t]) => t.checked).map(([j]) => j);
        save(state);
        document.dispatchEvent(new CustomEvent('pit:automark', {
          detail: { num, mark: marksFor(rule, state.ticks[num]), replace: true },
        }));
      });
      // the whole line is the target, not only the box
      pt.closest('.ml')?.addEventListener('click', e => {
        if (e.target === tick) return;
        tick.click();
      });
    }
  }

  document.addEventListener('pit:start-over', () => {
    state.text = {};
    for (const k of Object.keys(state.ticks)) state.ticks[k] = [];
    save(state);
    for (const item of items) item.querySelector('.explain-text').value = '';
    for (const t of document.querySelectorAll('.ex-pt input')) t.checked = false;
  });
}
