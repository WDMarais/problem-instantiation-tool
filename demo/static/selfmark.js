// Marking your own paper against its memo. Each memo line gets a row of buttons, one
// per mark it carries, and the paper keeps a running total: overall in the tab bar, and
// per question at the head of the memo, so a student sees which questions to go back to.
//
// The marks stay in this browser, kept per paper and variant; nothing is sent. A memo
// line is marked as a whole, the way a student checks their work against a memo by hand.
// Grading the working line by line is a later step.
const mount = document.querySelector('.pit-selfmark');
const memo = document.querySelector('#memo .memo');
const rows = memo ? [...memo.querySelectorAll('.memo-row')] : [];

const el = (tag, props) => Object.assign(document.createElement(tag), props);
const KEY = mount && `selfmark:${mount.dataset.doc}:${mount.dataset.seed}`;

// storage can be missing or throw (private windows, blocked site data); marking still
// works for the visit, it just isn't remembered
function load() {
  try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; }
}
function save(marks) {
  try { localStorage.setItem(KEY, JSON.stringify(marks)); } catch { /* not kept */ }
}

// each mark is also kept as a result for the report (/me/report): what the line
// tests, and whether it got full marks. A line that names no skill has none.
const SKILLS = mount ? JSON.parse(mount.dataset.skills) : {};
const source = num => `${mount.dataset.doc}/${mount.dataset.seed}/${num}`;
// A record results.js refuses (a device whose clock is far out gives no real day) is
// not kept, and the console says so; the marking goes on.
function keepResults(lines, marks) {
  try { putResults(lines, marks); } catch (e) {
    if (!(e instanceof window.pitResults.ResultRecordError)) throw e;
    console.error('This mark is not kept for the report:', e);
  }
}
function putResults(lines, marks) {
  const results = window.pitResults;
  if (!results) return;  // results.js didn't load; marking works without it
  const known = lines.filter(p => SKILLS[p.num]);
  results.put(known.filter(p => marks[p.num] !== undefined).map(p => ({
    skill: SKILLS[p.num],
    result: marks[p.num] === p.out ? 'passed' : 'missed',
    date: results.today(),
    how: 'self',
    from: source(p.num),
    marks: [marks[p.num], p.out],
  })));
  known.filter(p => marks[p.num] === undefined)
    .forEach(p => results.remove(source(p.num), SKILLS[p.num]));
}

const parts = rows.map(row => {
  const num = row.querySelector('.memo-num').textContent.trim();
  const out = Number(row.querySelector('.memo-marks').textContent.replace(/\D/g, ''));
  // the server names each line's question: "5" of "5(a)", "1" of "1.2"
  return { row, num, out, head: row.dataset.q };
}).filter(p => p.out > 0);

if (mount && parts.length) {
  let marks = load();
  const total = parts.reduce((sum, p) => sum + p.out, 0);
  const heads = [...new Set(parts.map(p => p.head))];

  // the running total, in the tab bar so it shows while scrolling the memo
  const tally = el('span', { className: 'sm-tally' });
  // and the way back in beside it, where the eye goes, not only at the memo's top; a
  // button, not a link, so the tabs script never takes it for a tab
  const barRedo = el('button', { type: 'button', className: 'sm-bar-redo' });
  barRedo.addEventListener('click', () => window.open(redoHref(), '_blank', 'noopener'));
  document.querySelector('.qnav')?.append(tally, barRedo);

  // what to do, and where each question stands, at the top of the memo
  const intro = el('div', { className: 'sm-intro' });
  const byQuestion = el('div', { className: 'sm-questions' });
  const clear = el('button', { type: 'button', className: 'sm-clear', textContent: 'Clear my marks' });
  // the parts marked below full marks, again with new numbers: the same questions
  // from another student's paper, opened beside this one so these marks stay in view
  const redo = el('a', { className: 'sm-redo', target: '_blank', rel: 'noopener' });
  intro.append(
    el('p', {
      className: 'sm-how',
      innerHTML: '<b>Mark your own paper.</b> Check each answer against the memo and tap ' +
        'the marks you earned. Your marks stay in this browser; nothing is sent. ' +
        '<a href="/help#students" target="_blank" rel="noopener">How to work a paper →</a>',
    }),
    byQuestion, redo, clear,
  );
  // past a row's worth of questions (the bar switches to a dropdown at the same
  // point), the chips fold under one line, so the memo doesn't open on a wall of them
  const left = el('span', { className: 'sm-left' });
  const long = !!document.querySelector('.qnav.long');
  if (long) {
    const fold = el('details', { className: 'sm-fold' });
    const head = el('summary');
    head.append(el('span', { className: 'sm-fold-name', textContent: 'Marks by question' }), left);
    byQuestion.replaceWith(fold);
    fold.append(head, byQuestion);
  }

  const MAX_SEED = 9999;
  const seed = Number(mount.dataset.seed);
  function newSeed() {
    let s;
    do { s = 1 + Math.floor(Math.random() * MAX_SEED); } while (s === seed);
    return s;
  }
  // a fresh draw on every click, so redoing twice gives two new papers
  redo.addEventListener('click', () => { redo.href = redoHref(); });
  function dropped() { return parts.filter(p => marks[p.num] !== undefined && p.out > marks[p.num]); }
  function redoHref() {
    const nums = dropped().map(p => p.num).join(',');
    return `${location.pathname}?seed=${newSeed()}&parts=${nums}`;
  }
  memo.querySelector('h2').after(intro);

  function clearMarks() {
    marks = {};
    save(marks);
    keepResults(parts, marks);
    parts.forEach(paint);
    sum();
  }
  clear.addEventListener('click', () => {
    if (!Object.keys(marks).length || !confirm('Clear all the marks on this paper?')) return;
    clearMarks();
  });
  // the bar's Start over (timer.js), which has asked already
  document.addEventListener('pit:start-over', clearMarks);
  // a line the page can mark itself (a tap item, taps.js; an explain item's
  // ticked points, explain.js): its mark, unless the student has given one by
  // hand and the answer hasn't changed since
  document.addEventListener('pit:automark', e => {
    const { num, mark, replace } = e.detail;
    const p = parts.find(q => q.num === num);
    if (!p || (marks[num] !== undefined && !replace)) return;
    marks[num] = Math.min(mark, p.out);
    save(marks);
    keepResults([p], marks);
    paint(p);
    sum();
  });

  for (const p of parts) {
    const pick = el('div', { className: 'sm-pick', role: 'group' });
    pick.setAttribute('aria-label', `Your mark for ${p.num}, out of ${p.out}`);
    pick.append(el('span', { className: 'sm-label', textContent: 'Your mark' }));
    for (let m = 0; m <= p.out; m++) {
      const b = el('button', { type: 'button', textContent: m });
      b.dataset.mark = m;
      // a second tap on the chosen mark takes it back to unmarked
      b.addEventListener('click', () => {
        if (marks[p.num] === m) delete marks[p.num]; else marks[p.num] = m;
        save(marks);
        keepResults([p], marks);
        paint(p);
        sum();
      });
      pick.append(b);
    }
    p.pick = pick;
    p.row.querySelector('.memo-steps').after(pick);
    paint(p);
  }

  function paint(p) {
    const got = marks[p.num];
    for (const b of p.pick.querySelectorAll('button')) {
      b.setAttribute('aria-pressed', String(Number(b.dataset.mark) === got));
    }
    p.row.classList.toggle('sm-done', got !== undefined);
  }

  // A score is out of what has been marked until everything is: a perfect Q1 reads
  // 20/20 so far, not 20/150. The paper's total only appears once it is the real one.
  // (A question's chip is dashed while open, so it doesn't need the words.)
  const score = (lines, all, open = '') => {
    const got = lines.reduce((s, p) => s + marks[p.num], 0);
    const out = lines.reduce((s, p) => s + p.out, 0);
    if (!lines.length) return '—';
    return `${got}/${out}` + (lines.length < all.length ? open : '');
  };

  function sum() {
    const done = parts.filter(p => marks[p.num] !== undefined);
    tally.textContent = `Your marks: ${score(done, parts, ' so far')}`;
    tally.title = `The paper is out of ${total}`;
    tally.hidden = !done.length && !memoShown();
    // each question's score, for the clock's table of times (timer.js)
    const scores = {};
    byQuestion.replaceChildren(...heads.map(head => {
      const qs = parts.filter(p => p.head === head);
      const marked = qs.filter(p => marks[p.num] !== undefined);
      scores[head] = {
        got: marked.reduce((s, p) => s + marks[p.num], 0),
        out: marked.reduce((s, p) => s + p.out, 0),
        marked: marked.length,
        lines: qs.length,
      };
      const q = el('span', { className: 'sm-q' });
      q.textContent = `Q${head} ${score(marked, qs)}`;
      // a question with lines still to mark says so, rather than reading as a low score
      if (marked.length < qs.length) q.classList.add('sm-open');
      return q;
    }));
    window.pitScores = scores;
    document.dispatchEvent(new Event('pit:scores'));
    const missed = dropped();
    redo.hidden = !missed.length;
    redo.textContent = 'Redo what I dropped marks on' +
      ` (${missed.length} part${missed.length === 1 ? '' : 's'}), with new numbers →`;
    redo.href = redoHref();
    barRedo.hidden = !missed.length;
    // "dropped" gives way on a phone, so the bar stays one row
    barRedo.replaceChildren(`Redo ${missed.length}`,
      el('span', { className: 'sm-wide', textContent: ' dropped' }), ' →');
    barRedo.title = redo.textContent;
    const open = parts.length - done.length;
    left.textContent = open ? `${open} of ${parts.length} lines still to mark` : 'All marked';
    if (!long) byQuestion.append(left);
  }

  // the tabs script shows one section at a time; before any mark is given, the total
  // is only shown on the memo, where it means something
  const memoSection = document.getElementById('memo');
  // (or a question's own memo, under it on its tab)
  const memoShown = () => !document.body.classList.contains('tabbed') ||
    memoSection.classList.contains('active') ||
    !!document.querySelector('.qsection.active .q-memo:not([hidden])');
  new MutationObserver(sum).observe(memoSection, { attributes: true, attributeFilter: ['class'] });
  document.addEventListener('click', e => {
    if (e.target.closest?.('.q-memo-toggle')) setTimeout(sum);
  });

  sum();
}
