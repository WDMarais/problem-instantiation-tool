// Quantity items (worksheets.items.Quantity): a number is typed and its unit tapped,
// kept in this browser per paper and variant, like the marks.
//
// Nothing is checked while the memo is closed. Once the item's memo line is on
// screen, the number and the unit each show right or wrong, and the line's mark is
// worked out by the engine's rule (problem_instantiation_tool.verifier,
// _rate_quantity, copied below and tested against it) and handed to self-marking,
// which the student can still change.
const mount = document.querySelector('.pit-selfmark, .pit-quantity');
const items = [...document.querySelectorAll('.quantity')];
const KEY = mount && `quantity:${mount.dataset.doc}:${mount.dataset.seed}`;

function load() {
  try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; }
}
function save(answers) {
  try { localStorage.setItem(KEY, JSON.stringify(answers)); } catch { /* not kept */ }
}

// a typed number as [mantissa, power of ten], or null: 14000, 14 000, 14,000, 1.4e4,
// 1.4 x 10^4, 1.4 × 10⁴; a comma before anything but three digits is a decimal comma
const SUPERSCRIPT = '⁰¹²³⁴⁵⁶⁷⁸⁹';
export function readNumber(text) {
  let s = text.trim().replace(/−/g, '-')
    .replace(/[⁰¹²³⁴⁵⁶⁷⁸⁹]/g, c => SUPERSCRIPT.indexOf(c)).replace(/⁻/g, '-')
    .replace(/[\s\u00a0\u202f]/g, '');
  if (/^\d{1,3}(,\d{3})+(?!\d)/.test(s)) s = s.replace(/,/g, '');
  else s = s.replace(',', '.');
  const m = /^(\d+\.?\d*|\.\d+)(?:(?:e|[x×*·]10\^?)\(?([+-]?\d{1,3})\)?)?$/i.exec(s);
  return m && [m[1], Number(m[2] || 0)];
}

// from decimal text each time, so a limit such as 1.35 compares exactly
const shifted = ([m, e], k) => Number(`${m}e${e + k}`);
const within = (x, [lo, hi, closed]) =>
  x >= Number(lo) && (x < Number(hi) || (closed && x === Number(hi)));

// the engine's rule: right in the unit picked; or the right figures, whatever the
// unit or the power of ten; or nothing
export function marksFor(number, unit, rule) {
  if (!number) return 0;
  if (rule.ranges[unit] && within(shifted(number, 0), rule.ranges[unit])) return rule.marks;
  const own = Object.values(rule.ranges)[0];
  for (let k = -rule.shift; k <= rule.shift; k++) {
    if (within(shifted(number, k), own)) return rule.figures;
  }
  return 0;
}

if (mount && items.length) {
  const answers = load();
  const memoRows = [...document.querySelectorAll('.memo-row[data-quantity]')];
  const rowOf = num => memoRows.find(r =>
    r.querySelector('.memo-num').textContent.trim() === num);

  for (const item of items) {
    const num = item.dataset.num;
    answers[num] ||= { number: '', unit: null };
    const box = item.querySelector('.qty-number');
    box.addEventListener('input', () => {
      answers[num].number = box.value;
      save(answers);
      check(item, true);
    });
    for (const b of item.querySelectorAll('.tap-opt')) {
      b.addEventListener('click', () => {
        const unit = b.textContent;
        answers[num].unit = answers[num].unit === unit ? null : unit;
        save(answers);
        paint(item);
        check(item, true);
      });
    }
    paint(item);
  }

  function paint(item) {
    const { number, unit } = answers[item.dataset.num];
    const box = item.querySelector('.qty-number');
    if (box.value !== number) box.value = number;
    for (const b of item.querySelectorAll('.tap-opt')) {
      b.setAttribute('aria-pressed', String(b.textContent === unit));
    }
  }

  // right and wrong, once the memo line is on screen; *changed*: the answer just
  // moved, so the line's mark follows it even if it was given by hand
  function check(item, changed) {
    const num = item.dataset.num;
    const memo = rowOf(num);
    const shown = !!memo && memo.offsetParent !== null;
    const { number, unit } = answers[num];
    const box = item.querySelector('.qty-number');
    const note = item.querySelector('.qty-note');
    const rule = memo && JSON.parse(memo.dataset.quantity);
    const read = readNumber(number);
    const typed = number.trim() !== '';
    // the number against the unit picked; with a wrong unit or none, against any
    const right = !!rule && !!read && (rule.ranges[unit]
      ? within(shifted(read, 0), rule.ranges[unit])
      : Object.values(rule.ranges).some(r => within(shifted(read, 0), r)));
    box.classList.toggle('qty-right', shown && typed && right);
    box.classList.toggle('qty-wrong', shown && typed && !right);
    note.hidden = !(shown && typed && !read);
    for (const b of item.querySelectorAll('.tap-opt')) {
      const picked = b.textContent === unit;
      const fits = !!rule && b.textContent in rule.ranges;
      b.classList.toggle('tap-right', shown && picked && fits);
      b.classList.toggle('tap-wrong', shown && picked && !fits);
      b.title = shown && picked ? (fits ? 'Right' : 'Wrong') : '';
    }
    if (!shown || !typed || !read) return;
    document.dispatchEvent(new CustomEvent('pit:automark', {
      detail: { num, mark: marksFor(read, unit, rule), replace: changed },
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
    for (const k of Object.keys(answers)) answers[k] = { number: '', unit: null };
    save(answers);
    items.forEach(paint);
    checkAll();
  });
  // once self-marking is listening
  setTimeout(checkAll);
}
