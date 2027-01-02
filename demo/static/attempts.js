// One sitting of a paper, kept in this browser: its marks, its times, and who marked
// it. The clock (timer.js) and self-marking (selfmark.js) write to it, the report
// (myreport.js) reads it, and it goes to a file and back. Nothing here is sent.
//
// An attempt is stored under "attempt:<doc>:<seed>:<attempt>", and is exactly:
//   v           1
//   doc, seed   which paper, "paper/2026_mj_p1", and its variant number
//   parts       a redo set's parts as its address has them, "" for the whole paper
//   attempt     1, 2, ...: counted per paper and seed, in the order they were begun
//   started, finished   times of day (ISO, UTC), null where the clock wasn't used
//   took        ms on the clock, its pauses left out, or null
//   marked_by   "self", "tutor", "ai" (an AI marked the written answers) or "ai_checked"
//               (and a person then checked them). The first files said "hub" for "ai".
//   lines       {"1.1.1": 2, ...}: the mark each memo line got; unmarked lines absent
//   spent       {"q1": ms, ...}: the time each question was on screen
//   confidence  {}: for later, and empty until then
//
// A re-sit is a new attempt beside the old one, which keeps its marks and times. A
// tab stays on the attempt it opened (or began) over a reload; a new tab opens the
// latest one of its paper, seed and parts.
//
// A mark is also a result for the report (results.js). Its `from` names the attempt
// after the seed from the second on: "paper/2026_mj_p1/710/1.1.1", then
// "paper/2026_mj_p1/710:2/1.1.1".
window.pitAttempts = (() => {
  const VERSION = 1;
  const MAX_SEED = 9999;
  const DAY = 24 * 60 * 60 * 1000;
  const DOC = /^(paper|worksheet)\/[A-Za-z0-9_-]{1,60}$/;
  const PARTS = /^[0-9a-z.(),]{0,2000}$/;
  const LINE = /^\d[0-9a-z.()]{0,20}$/;
  const QUESTION = /^q\d{1,3}$/;
  const MARKERS = ['self', 'tutor', 'ai', 'ai_checked'];
  const FIELDS = ['v', 'doc', 'seed', 'parts', 'attempt', 'started', 'finished', 'took',
    'marked_by', 'lines', 'spent', 'confidence'];

  // `reason` is the same in words for the person whose file it is
  class AttemptError extends Error {
    constructor(name, reason) {
      super(reason);
      this.name = name;
    }
  }
  // not an attempt record
  class AttemptFormatError extends AttemptError {
    constructor(why) { super('AttemptFormatError', why); }
  }
  // a file for a paper the site doesn't have
  class UnknownPaperError extends AttemptError {
    constructor(why) { super('UnknownPaperError', why); }
  }
  // a record with lines, questions or marks its paper doesn't have; `names` has them
  class AttemptLineError extends AttemptError {
    constructor(why, names) {
      super('AttemptLineError', `${why}: ${names.join(', ')}`);
      this.names = names;
    }
  }
  // the same sitting is here already
  class DuplicateAttemptError extends AttemptError {
    constructor(why) { super('DuplicateAttemptError', why); }
  }
  // it doesn't say when it was sat, and nor did the person adding it
  class AttemptUndatedError extends AttemptError {
    constructor(why) { super('AttemptUndatedError', why); }
  }
  // this browser's storage didn't take it
  class AttemptNotKeptError extends AttemptError {
    constructor(why) { super('AttemptNotKeptError', why); }
  }

  const whole = (n, least) => Number.isSafeInteger(n) && n >= least;
  const isTime = t => typeof t === 'string' && !Number.isNaN(Date.parse(t)) &&
    new Date(t).toISOString() === t;

  // a copy with its fields in one order, or an AttemptFormatError
  function checked(a) {
    const no = why => { throw new AttemptFormatError(why); };
    const isMap = m => m !== null && typeof m === 'object' && !Array.isArray(m);
    if (!isMap(a)) no('it is not an attempt record');
    if (a.v !== VERSION) no(`its version is ${JSON.stringify(a.v)}, not ${VERSION}`);
    const missing = FIELDS.filter(k => !Object.hasOwn(a, k));
    if (missing.length) no(`it has no ${missing.join(', ')}`);
    const extra = Object.keys(a).filter(k => !FIELDS.includes(k));
    if (extra.length) no(`it has fields an attempt doesn't: ${extra.join(', ')}`);
    if (typeof a.doc !== 'string' || !DOC.test(a.doc)) no('doc is not a paper');
    if (!whole(a.seed, 1) || a.seed > MAX_SEED) no(`seed is not 1 to ${MAX_SEED}`);
    if (typeof a.parts !== 'string' || !PARTS.test(a.parts)) no('parts is not a list of parts');
    if (!whole(a.attempt, 1)) no('attempt is not a number from 1');
    for (const k of ['started', 'finished']) {
      if (a[k] !== null && !isTime(a[k])) no(`${k} is not a time`);
      if (a[k] !== null && Date.parse(a[k]) > Date.now() + DAY) no(`${k} is in the future`);
    }
    if (a.finished && !a.started) no('it is finished but never started');
    if (a.finished && a.finished < a.started) no('it is finished before it started');
    if (a.took !== null && !whole(a.took, 0)) no('took is not a time in ms');
    const marked_by = a.marked_by === 'hub' ? 'ai' : a.marked_by;
    if (!MARKERS.includes(marked_by)) no(`marked_by is not ${MARKERS.join(', ')}`);
    if (!['lines', 'spent', 'confidence'].every(k => isMap(a[k]))) {
      no('lines, spent and confidence are objects');
    }
    for (const [num, mark] of Object.entries(a.lines)) {
      if (!LINE.test(num) || !whole(mark, 0)) no(`the mark for ${num} is not one`);
    }
    for (const [q, ms] of Object.entries(a.spent)) {
      if (!QUESTION.test(q) || !whole(ms, 0)) no(`the time for ${q} is not one`);
    }
    if (Object.keys(a.confidence).length) no('confidence is not used yet');
    return Object.fromEntries(FIELDS.map(k => [k, k === 'marked_by' ? marked_by : a[k]]));
  }

  // ── storage ─────────────────────────────────────────────────────────────────
  // It can be missing or throw (private windows, blocked site data): then the
  // attempts last for the visit, in `visit`.
  const visit = new Map();
  let kept = true;
  const keyOf = (doc, seed, n) => `attempt:${doc}:${seed}:${n}`;

  function entries(prefix) {
    const found = new Map();
    try {
      for (const k of Object.keys(localStorage)) {
        if (k.startsWith(prefix)) found.set(k, localStorage.getItem(k));
      }
    } catch { kept = false; }
    if (!kept) for (const [k, text] of visit) if (k.startsWith(prefix)) found.set(k, text);
    return [...found];
  }

  function write(record) {
    const key = keyOf(record.doc, record.seed, record.attempt);
    const text = JSON.stringify(checked(record));
    visit.set(key, text);
    try { localStorage.setItem(key, text); kept = true; } catch { kept = false; }
  }

  // one that can't be read stays where it is, and keeps its number
  function parse(key, text) {
    try { return checked(JSON.parse(text)); } catch (e) {
      console.error(`${key} can't be read:`, e);
      return null;
    }
  }

  // the attempts at one variant, the first first
  function list(doc, seed) {
    return entries(`attempt:${doc}:${seed}:`).map(([k, t]) => parse(k, t)).filter(Boolean)
      .sort((a, b) => a.attempt - b.attempt);
  }
  const nextNumber = (doc, seed) => 1 + Math.max(0,
    ...entries(`attempt:${doc}:${seed}:`).map(([k]) => Number(k.split(':').at(-1)) || 0));

  const blank = (doc, seed, parts, attempt) => ({
    v: VERSION, doc, seed, parts, attempt, started: null, finished: null, took: null,
    marked_by: 'self', lines: {}, spent: {}, confidence: {},
  });
  // (one timed away from the site can have times and no start)
  const isTimed = a => a.started !== null || a.took !== null;
  const isBlank = a => !isTimed(a) && !Object.keys(a.lines).length;

  // Marks from before there were attempts ("selfmark:<doc>:<seed>", line to mark)
  // become the first attempt. They didn't say which parts they were for: those of the
  // page that finds them if it has every one, else the whole paper. The old key goes
  // once the attempt is stored.
  function moveOldMarks(doc, seed, parts) {
    const old = `selfmark:${doc}:${seed}`;
    let text;
    try { text = localStorage.getItem(old); } catch { return; }
    if (text === null) return;
    try {
      const lines = JSON.parse(text);
      const nums = Object.keys(lines);
      if (nums.length) {
        const all = parts.split(',');
        const of = nums.every(n => all.includes(n)) ? parts : '';
        write({ ...blank(doc, seed, of, nextNumber(doc, seed)), lines });
      }
    } catch (e) {
      console.error(`${old} can't be read:`, e);
      return;
    }
    if (kept) localStorage.removeItem(old);
  }

  // ── the attempt a page is on ────────────────────────────────────────────────

  function open(doc, seed, parts) {
    const HERE = `attempt-here:${doc}:${seed}:${parts}`;
    moveOldMarks(doc, seed, parts);
    const mine = () => list(doc, seed).filter(a => a.parts === parts);
    let here = null;  // its number, once it has one
    function stay(n) {
      here = n;
      try { sessionStorage.setItem(HERE, String(n)); } catch { /* for this page only */ }
    }
    let was = null;
    try { was = Number(sessionStorage.getItem(HERE)); } catch { /* none */ }
    const at = mine().find(a => a.attempt === was) || mine().at(-1);
    if (at) stay(at.attempt);

    const get = () => mine().find(a => a.attempt === here) ||
      blank(doc, seed, parts, here ?? nextNumber(doc, seed));
    function change(fields) {
      const next = { ...get(), ...fields };
      write(next);
      if (here !== next.attempt) stay(next.attempt);
    }
    // a new attempt beside this one; one with nothing in it yet will do as it is
    function begin() {
      if (isBlank(get())) return;
      const next = blank(doc, seed, parts, nextNumber(doc, seed));
      write(next);
      stay(next.attempt);
      document.dispatchEvent(new Event('pit:attempt'));
    }
    return {
      get,
      begin,
      isTimed: () => isTimed(get()),
      // marks given on the page are the student's own, whoever gave the ones before
      mark: lines => change({ lines: { ...lines }, marked_by: 'self' }),
      // The clock's times. Another tab may have timed this attempt on a clock of its
      // own: then these belong to a sitting beside it.
      time({ began, took, spent, finished = null }) {
        const started = new Date(began).toISOString();
        const now = get();
        if (isTimed(now) && now.started !== started) begin();
        change({
          started, took: Math.round(took), spent: { ...spent },
          finished: finished === null ? null : new Date(finished).toISOString(),
        });
      },
    };
  }

  // the clock and self-marking on one page share its attempt
  const opened = new Map();
  function here(mount) {
    const { doc, seed, parts } = mount.dataset;
    const key = `${doc}:${seed}:${parts}`;
    if (!opened.has(key)) opened.set(key, open(doc, Number(seed), parts));
    return opened.get(key);
  }

  // ── its marks as results ────────────────────────────────────────────────────

  // the memo lines of a paper's page that carry marks
  const linesOf = page => [...page.querySelectorAll('#memo .memo .memo-row')].map(row => ({
    row,
    num: row.querySelector('.memo-num').textContent.trim(),
    out: Number(row.querySelector('.memo-marks').textContent.replace(/\D/g, '')),
    // the server names each line's question: "5" of "5(a)", "1" of "1.2"
    head: row.dataset.q,
  })).filter(p => p.out > 0);

  const sourceOf = (a, num) =>
    `${a.doc}/${a.seed}${a.attempt > 1 ? `:${a.attempt}` : ''}/${num}`;

  // Keeps an attempt's marks on these lines as results for the report, and takes back
  // those of lines with no mark. *skills*: what each line tests; a line that names no
  // skill has no result.
  function keepResults(a, lines, skills, date) {
    const results = window.pitResults;
    const known = lines.filter(p => skills[p.num]);
    results.put(known.filter(p => a.lines[p.num] !== undefined).map(p => ({
      skill: skills[p.num],
      result: a.lines[p.num] === p.out ? 'passed' : 'missed',
      date,
      how: 'self',
      from: sourceOf(a, p.num),
      marks: [a.lines[p.num], p.out],
    })));
    known.filter(p => a.lines[p.num] === undefined)
      .forEach(p => results.remove(sourceOf(a, p.num), skills[p.num]));
  }

  // ── to a file and back ──────────────────────────────────────────────────────

  const fileName = a => `attempt-${a.doc.split('/')[1]}-${String(a.seed).padStart(4, '0')}` +
    `-${a.attempt}.json`;
  const fileText = a => `${JSON.stringify(a, null, 2)}\n`;

  // the paper an attempt is of, as the site serves it
  async function pageOf(a) {
    const parts = a.parts && `&parts=${encodeURIComponent(a.parts)}`;
    const reply = await fetch(`/${a.doc}?seed=${a.seed}${parts}`);
    if (reply.status === 404 || reply.status === 422) {
      throw new UnknownPaperError(`this site has no ${a.doc} number ${a.seed}` +
        (a.parts && ` with parts ${a.parts}`));
    }
    if (!reply.ok) throw new Error(`${a.doc}: ${reply.status}`);
    return new DOMParser().parseFromString(await reply.text(), 'text/html');
  }

  // Takes an attempt from a file's text: checked against its own paper, line by line,
  // then kept as a tap on each mark would be. It is numbered after the attempts here
  // already. One that is here already is refused, unless the report has lost some of its
  // results (they can be cleared, and the attempt stays): then those are put back.
  // Returns it as kept; refuses with one of the errors above, and then nothing is
  // kept. Its results are dated the day it was sat: where it has no times,
  // *askDay* is called once the rest is right, for "YYYY-MM-DD", or null for no answer.
  async function take(text, askDay) {
    let raw;
    try { raw = JSON.parse(text); } catch { throw new AttemptFormatError('it is not JSON'); }
    const a = checked(raw);
    const page = await pageOf(a);
    const lines = linesOf(page);
    const outOf = new Map(lines.map(p => [p.num, p.out]));
    const strange = Object.keys(a.lines).filter(num => !outOf.has(num));
    if (strange.length) throw new AttemptLineError('its paper has no line', strange);
    const over = Object.entries(a.lines).filter(([num, mark]) => mark > outOf.get(num))
      .map(([num, mark]) => `${num} (${mark} of ${outOf.get(num)})`);
    if (over.length) throw new AttemptLineError('more marks than the line carries', over);
    const noQuestion = Object.keys(a.spent).filter(q => !page.querySelector(`#${q}.qsection`));
    if (noQuestion.length) throw new AttemptLineError('its paper has no question', noQuestion);

    moveOldMarks(a.doc, a.seed, a.parts);
    // the same sitting under another number is still the same sitting
    const same = x => JSON.stringify({
      ...x, attempt: 0, lines: Object.entries(x.lines).sort(), spent: Object.entries(x.spent).sort(),
    });
    const twin = list(a.doc, a.seed).find(b => same(b) === same(a));
    const skills = JSON.parse(page.querySelector('.pit-selfmark').dataset.skills);
    const reported = new Set(window.pitResults.all().map(r => r.from));
    const lost = !twin ? [] : lines.filter(p => skills[p.num] &&
      twin.lines[p.num] !== undefined && !reported.has(sourceOf(twin, p.num)));
    if (twin && !lost.length) {
      throw new DuplicateAttemptError(`it is here already, as attempt ${twin.attempt}`);
    }

    const ended = a.finished ?? a.started;
    const day = ended === null ? await askDay() : window.pitResults.today(new Date(ended));
    if (day === null) throw new AttemptUndatedError('no date was given');

    if (twin) {
      keepResults(twin, lost, skills, day);
      return twin;
    }
    const added = { ...a, attempt: nextNumber(a.doc, a.seed) };
    write(added);
    if (!kept) throw new AttemptNotKeptError('this browser is not keeping data for the site');
    keepResults(added, lines, skills, day);
    return added;
  }

  // who marked the line a result came from: "self" where its attempt isn't here
  function markerOf(from) {
    const [kind, id, place] = from.split('/');
    const [seed, n = '1'] = (place || '').split(':');
    const key = keyOf(`${kind}/${id}`, seed, n);
    let text;
    try { text = localStorage.getItem(key); } catch { text = visit.get(key); }
    return (text && parse(key, text)?.marked_by) || 'self';
  }

  return {
    here,
    list,
    checked,
    linesOf,
    keepResults,
    fileName,
    fileText,
    take,
    markerOf,
    AttemptError,
    AttemptFormatError,
    UnknownPaperError,
    AttemptLineError,
    DuplicateAttemptError,
    AttemptUndatedError,
    AttemptNotKeptError,
  };
})();
