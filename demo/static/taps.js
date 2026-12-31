// Tap items (worksheets.items.Taps): the options of a blank are buttons. A student
// taps their picks, kept in this browser per paper and variant, like their marks.
//
// Nothing is checked while the memo is closed: the paper is worked first and marked
// after. Once the item's memo line is on screen (the question's own memo or the
// Memo tab), each pick shows right or wrong, a missed answer is outlined, and the
// line's mark is worked out by the engine's rule (problem_instantiation_tool.
// choices, copied below and tested against it) and handed to self-marking, which
// the student can still change.
const mount = document.querySelector('.pit-selfmark, .pit-taps');
const items = [...document.querySelectorAll('.taps')];
const KEY = mount && `taps:${mount.dataset.doc}:${mount.dataset.seed}`;

function load() {
  try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; }
}
function save(picks) {
  try { localStorage.setItem(KEY, JSON.stringify(picks)); } catch { /* not kept */ }
}

// the engine's count: right picks, less wrong ones on a multi blank, never below 0
export function countRight(blanks, picks) {
  let count = 0;
  blanks.forEach((b, i) => {
    const got = picks[i] || [];
    const right = got.filter(p => b.accepted.includes(p)).length;
    count += b.multi ? right - (got.length - right) : right;
  });
  return Math.max(0, count);
}

// and the marks it earns: one per right pick, or by thresholds
export function marksFor(count, marks, thresholds) {
  if (!thresholds) return Math.min(count, marks);
  return thresholds.filter(t => count >= t).length;
}

// or, where blanks share marks, one for each group with every pick right
export function groupsRight(blanks, picks, groups) {
  return groups.filter(g =>
    countRight(g.map(i => blanks[i]), g.map(i => picks[i])) === g.length).length;
}

if (mount && items.length) {
  const picks = load();
  const memoRows = [...document.querySelectorAll('.memo-row[data-taps]')];
  const rowOf = num => memoRows.find(r =>
    r.querySelector('.memo-num').textContent.trim() === num);

  for (const item of items) {
    const num = item.dataset.num;
    picks[num] ||= [];
    for (const row of item.querySelectorAll('.tap-row')) {
      const i = Number(row.dataset.blank);
      const multi = row.dataset.multi === '1';
      const how = row.querySelector('.tap-how');
      how.textContent = how.textContent.replace('Circle', 'Tap');
      row.querySelector('.tap-opts').setAttribute('aria-label', how.textContent.replace(/:$/, ''));
      for (const b of row.querySelectorAll('.tap-opt')) {
        b.addEventListener('click', () => {
          const j = Number(b.dataset.opt);
          const got = picks[num][i] || [];
          if (got.includes(j)) picks[num][i] = got.filter(p => p !== j);
          else picks[num][i] = multi ? [...got, j] : [j];
          save(picks);
          paint(item);
          check(item, true);
        });
      }
    }
    paint(item);
  }

  // the picks as pressed buttons, and a gap's word in the gap
  function paint(item) {
    const num = item.dataset.num;
    for (const row of item.querySelectorAll('.tap-row')) {
      const got = picks[num][Number(row.dataset.blank)] || [];
      const opts = [...row.querySelectorAll('.tap-opt')];
      for (const b of opts) {
        b.setAttribute('aria-pressed', String(got.includes(Number(b.dataset.opt))));
      }
      const gap = row.querySelector('.tap-gap');
      if (gap) gap.textContent = got.length ? opts[got[0]].textContent : '';
    }
  }

  // right and wrong, once the memo line is on screen; *changed*: the picks just
  // moved, so the line's mark follows them even if it was given by hand
  function check(item, changed) {
    const num = item.dataset.num;
    const memo = rowOf(num);
    const shown = !!memo && memo.offsetParent !== null;
    const rule = memo && JSON.parse(memo.dataset.taps);
    for (const row of item.querySelectorAll('.tap-row')) {
      const i = Number(row.dataset.blank);
      const got = picks[num][i] || [];
      const accepted = rule ? rule.blanks[i].accepted : [];
      // an any-one blank answered right needs none of its other answers
      const done = !rule?.blanks[i].multi && got.some(p => accepted.includes(p));
      for (const b of row.querySelectorAll('.tap-opt')) {
        const j = Number(b.dataset.opt);
        const right = accepted.includes(j);
        const picked = got.includes(j);
        b.classList.toggle('tap-right', shown && picked && right);
        b.classList.toggle('tap-wrong', shown && picked && !right);
        b.classList.toggle('tap-missed', shown && !picked && right && !done);
        b.title = !shown ? '' : picked ? (right ? 'Right' : 'Wrong')
          : right && !done ? 'An answer you did not pick' : '';
      }
    }
    if (!shown) return;
    const answered = picks[num].some(p => p && p.length);
    if (!answered) return;
    const mark = rule.groups
      ? groupsRight(rule.blanks, picks[num], rule.groups)
      : marksFor(countRight(rule.blanks, picks[num]), rule.marks, rule.thresholds);
    document.dispatchEvent(new CustomEvent('pit:automark', {
      detail: { num, mark, replace: changed },
    }));
  }

  const checkAll = () => items.forEach(item => check(item, false));
  // the memo shown or hidden: its tab, or a question's own memo button
  const memoSection = document.getElementById('memo');
  if (memoSection) {
    new MutationObserver(checkAll).observe(memoSection, { attributes: true, attributeFilter: ['class'] });
  }
  document.addEventListener('click', e => {
    if (e.target.closest?.('.q-memo-toggle, .qnav a')) setTimeout(checkAll);
  });
  document.addEventListener('pit:start-over', () => {
    for (const k of Object.keys(picks)) picks[k] = [];
    save(picks);
    items.forEach(paint);
    checkAll();
  });
  // once self-marking is listening
  setTimeout(checkAll);
}
