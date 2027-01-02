// The report on a student's own results (/me/report): one page to print or show a
// tutor, and the same as text, for a tutor or an LLM. Both are worked out here from
// what this browser holds (results.js); the page's data block only has the names of
// questions and moves. Nothing is sent, and there is no name in either.
//
// What it may say (board: placement-test.md): what was tried and how it went, never
// that an exam would be passed; whether the student or the site marked it; and always
// something to do next.
(() => {
  const mount = document.getElementById('my-report');
  if (!mount) return;
  const { skills, papers, checks, expected, topics } =
    JSON.parse(document.getElementById('report-names').textContent);
  const MAX_SEED = 9999;
  const NEXT = 6;      // what fits one printed page
  const RIGHT = 10;

  const el = (tag, props = {}, ...kids) => {
    const e = Object.assign(document.createElement(tag), props);
    e.append(...kids);
    return e;
  };
  const count = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;
  const MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
  const day = iso => {
    const [y, m, d] = iso.split('-').map(Number);
    return `${d} ${MONTHS[m - 1]} ${y}`;
  };

  // "paper/2024_nov_p1/26/1.1.5" or "check/sequences/26/geo_sum": where a result
  // came from
  function sourceOf(from) {
    const [kind, id, seed, ...part] = from.split('/');
    if (kind === 'check' && checks[id]) {
      return { check: checks[id].path, text: `${checks[id].title} #${seed.padStart(4, '0')}` };
    }
    if (kind !== 'paper' || !papers[id]) return { text: from };
    const number = part.join('/');
    // a re-sit says which: "710:2" (attempts.js)
    const [variant, attempt] = seed.split(':');
    const sitting = `paper #${variant.padStart(4, '0')}${attempt ? `, attempt ${attempt}` : ''}`;
    return { paper: id, number, text: `${papers[id]}, question ${number}, ${sitting}` };
  }

  // a part of a question goes by the question's name
  const nameOf = skill => skills[skill.split('/')[0]] || [skill, 'Other'];

  // The state of one skill from its results, oldest first. The last two decide: if
  // they disagree, one of them was a slip or luck, and we can't tell which.
  function stateOf(results) {
    const [last, before] = [results.at(-1), results.at(-2)];
    return before && before.result !== last.result ? 'unsure' : last.result;
  }

  function summary() {
    // by day, and within a day in the order they were done (sort is stable)
    const all = window.pitResults.all().sort((a, b) => a.date.localeCompare(b.date));
    const by = new Map();
    for (const r of all) by.set(r.skill, [...(by.get(r.skill) || []), r]);
    const items = [...by].map(([skill, results]) => {
      const last = results.at(-1);
      const [name, topic] = nameOf(skill);
      return { skill, name, topic, results, last, state: stateOf(results), source: sourceOf(last.from) };
    });
    // the newest first
    items.sort((a, b) => b.last.date.localeCompare(a.last.date));
    return { all, items, having: s => items.filter(i => i.state === s) };
  }

  const STATE = { passed: 'Right', unsure: 'Not sure yet', missed: 'Missed' };
  const HOW = {
    self: 'self-marked',
    tutor: 'tutor-marked',
    ai: 'AI-marked',
    ai_checked: 'AI-marked, checked by a person',
    checked: 'auto-marked',
  };
  // a mark against a memo is its attempt's marker's; a check is the site's
  const markedBy = r => (r.how === 'checked' ? 'checked' : window.pitAttempts.markerOf(r.from));
  const HOW_TO_READ =
    'Right: full marks last time. Missed: less than full marks. Not sure yet: right one ' +
    'time and not the other, of the last two, so it needs one more try.';
  const LIMITS =
    'This is what was tried and how it went. It doesn\'t predict an exam mark. What the ' +
    'student marked against the memo is weaker evidence than what the site marked.';

  // the two labels easily read as one; not said where the report has neither
  const WHO_MARKED =
    'Auto-marked: checked by fixed rules, with no AI. AI-marked: an AI read the written ' +
    'answers and marked them against the memo.';
  const whoMarked = ({ all }) =>
    (all.some(r => ['checked', 'ai', 'ai_checked'].includes(markedBy(r))) ? [WHO_MARKED] : []);

  // a paper's line is a question; a check marks the steps of one
  const howMany = ({ all }) => {
    const steps = all.filter(r => r.skill.startsWith('node:')).length;
    const questions = all.length - steps;
    return [
      questions && `${count(questions, 'question')} marked`,
      steps && `${count(steps, 'step')} checked`,
    ].filter(Boolean).join(' and ');
  };
  const counts = ({ all }) => {
    const by = all.map(markedBy);
    return Object.keys(HOW).map(who => {
      const n = by.filter(w => w === who).length;
      return n && `${n} ${HOW[who]}${who === 'self' ? ' against the memo' : ''}`;
    }).filter(Boolean).join(', ');
  };
  const span = ({ all }) => {
    const [a, b] = [day(all[0].date), day(all.at(-1).date)];
    return a === b ? a : `${a} to ${b}`;
  };
  const marksOf = r => (r.marks ? `${r.marks[0]}/${r.marks[1]}` : '');

  function topicRows({ items }) {
    const known = topics.filter(t => items.some(i => i.topic === t));
    const others = items.some(i => i.topic === 'Other') ? ['Other'] : [];
    return [...known, ...others].map(topic => {
      const its = items.filter(i => i.topic === topic);
      const n = s => its.filter(i => i.state === s).length;
      const last = its.map(i => i.last.date).sort().at(-1);
      return { topic, passed: n('passed'), unsure: n('unsure'), missed: n('missed'), last };
    });
  }
  const untried = ({ items }) => expected.filter(t => !items.some(i => i.topic === t));

  // ── the page ────────────────────────────────────────────────────────────────

  function again({ source }) {
    if (source.check) {
      return el('a', { className: 'mr-again', href: source.check, textContent: 'Take the check again' });
    }
    if (!source.paper) return '';
    const seed = 1 + Math.floor(Math.random() * MAX_SEED);
    return el('a', {
      className: 'mr-again',
      href: `/paper/${source.paper}?seed=${seed}&parts=${encodeURIComponent(source.number)}&redo=1`,
      textContent: 'Try it with new numbers',
    });
  }

  function line(item) {
    const marks = marksOf(item.last);
    const where = [marks, item.source.text, day(item.last.date)].filter(Boolean).join(' · ');
    return el('li', {},
      el('span', { className: 'mr-name', textContent: item.name }), ' ',
      el('span', { className: 'mr-where', textContent: where }), ' ', again(item));
  }

  function list(title, items, max, note = '') {
    if (!items.length) return [];
    const more = items.length - max;
    return [
      el('h2', { textContent: title }),
      ...(note ? [el('p', { className: 'mr-note', textContent: note })] : []),
      el('ul', { className: 'mr-list' }, ...items.slice(0, max).map(line)),
      ...(more > 0
        ? [el('p', { className: 'mr-note', textContent: `And ${more} more, in the text version.` })]
        : []),
    ];
  }

  function table(s) {
    const head = el('tr', {}, ...['Topic', ...['passed', 'unsure', 'missed'].map(k => STATE[k]), 'Last tried']
      .map(textContent => el('th', { scope: 'col', textContent })));
    const rows = topicRows(s).map(r => el('tr', {},
      el('th', { scope: 'row', textContent: r.topic }),
      ...[r.passed, r.unsure, r.missed, day(r.last)].map(v => el('td', { textContent: v }))));
    return el('table', { className: 'mr-topics' }, el('thead', {}, head), el('tbody', {}, ...rows));
  }

  function next(s) {
    const missed = s.having('missed');
    const unsure = s.having('unsure');
    if (missed.length || unsure.length) {
      return [
        ...list('Work on these next', missed, NEXT),
        ...list('Not sure yet', unsure, missed.length ? NEXT / 2 : NEXT,
          'Right one time and not the other. One more try will settle each.'),
      ];
    }
    const left = untried(s);
    return [
      el('h2', { textContent: 'What to do next' }),
      el('p', {}, 'Nothing here was missed. ',
        left.length ? `Try a topic that isn't here yet: ${left[0]}. ` : 'Try a whole paper, timed. ',
        el('a', { href: '/', textContent: 'Choose a paper' })),
    ];
  }

  // the report, redrawn at each change; adding a file stays put under it
  const body = el('div');
  mount.replaceChildren(body, addFile());

  function draw() {
    const s = summary();
    if (!s.all.length) {
      body.replaceChildren(
        el('p', {}, 'Nothing to report yet. Work a paper, then mark it against its memo: ',
          'each line you mark is added here.'),
        el('p', {}, 'Marked one already? Results stay in the browser they were marked in, ' +
          'so open this page on that phone or computer. To see them here, open the paper ' +
          'there, tap “Download this attempt” on its memo, and add the file below.'),
        el('p', {}, el('a', { href: '/', textContent: 'Choose a paper' })));
      return;
    }
    const left = untried(s);
    body.replaceChildren(
      el('p', { className: 'mr-lead', textContent:
        `${howMany(s)}, ${span(s)}: ${counts(s)}.` }),
      ...whoMarked(s).map(t => el('p', { className: 'mr-note', textContent: t })),
      ...next(s),
      el('h2', { textContent: 'By topic' }),
      table(s),
      ...(left.length
        ? [el('p', { className: 'mr-note', textContent: `Nothing marked yet in: ${left.join(', ')}.` })]
        : []),
      ...list('Right', s.having('passed'), RIGHT),
      el('p', { className: 'mr-note mr-key', textContent: HOW_TO_READ }),
      el('p', { className: 'mr-note', textContent: LIMITS }),
      buttons(),
    );
  }

  // An attempt downloaded from a paper's page (attempts.js), added to this report. The
  // file is read here; the site is only asked for its paper.
  function addFile() {
    const said = el('p', { className: 'mr-note' });
    said.setAttribute('role', 'status');
    const file = el('input', { type: 'file', accept: '.json,application/json', hidden: true });
    const add = el('button', { type: 'button', textContent: 'Add an attempt from a file' });
    add.addEventListener('click', () => file.click());
    const asked = el('div');
    const askDay = () => new Promise(resolve => {
      const today = window.pitResults.today();
      const day = el('input', { type: 'date', required: true, max: today, value: today });
      const cancel = el('button', { type: 'button', textContent: 'Cancel' });
      const form = el('form', { className: 'mr-asked' },
        el('label', {}, 'When was this paper sat? ', day),
        el('button', { type: 'submit', textContent: 'Add' }), cancel);
      const answer = a => { asked.replaceChildren(); resolve(a); };
      form.addEventListener('submit', e => { e.preventDefault(); answer(day.value); });
      cancel.addEventListener('click', () => answer(null));
      said.textContent = '';
      asked.replaceChildren(form);
      day.focus();
    });
    file.addEventListener('change', async () => {
      const [picked] = file.files;
      if (!picked) return;
      add.disabled = true;
      said.textContent = `Checking ${picked.name} against its paper...`;
      try {
        const a = await window.pitAttempts.take(await picked.text(), askDay);
        const lines = Object.keys(a.lines).length;
        const title = papers[a.doc.split('/')[1]] || a.doc;
        said.textContent = `Added: ${title}, paper #${String(a.seed).padStart(4, '0')}, ` +
          `attempt ${a.attempt}, with ${count(lines, 'line')} marked.`;
      } catch (e) {
        if (!(e instanceof window.pitAttempts.AttemptError)) console.error(e);
        const why = e instanceof window.pitAttempts.AttemptError ? e.message
          : 'the paper could not be opened to check it. Try again';
        said.textContent = `${picked.name} was not added: ${why}.`;
      }
      file.value = '';  // so the same file can be picked again
      add.disabled = false;
    });
    return el('div', { className: 'mr-actions' }, add, file, asked, said);
  }

  // ── the text ────────────────────────────────────────────────────────────────

  function text() {
    const s = summary();
    const row = i => `- ${i.name} [${i.topic}]: ` +
      `${i.results.map(r => `${r.date} ${marksOf(r) || r.result} (${HOW[markedBy(r)]}` +
        `${r.scaffolded ? ', form of the answer given' : ''}; ${sourceOf(r.from).text})`).join('; ')}`;
    const section = (title, items) =>
      [`## ${title} (${items.length})`, ...(items.length ? items.map(row) : ['- none']), ''];
    return [
      '# Maths practice report',
      '',
      `${howMany(s)}, ${span(s)}: ${counts(s)}.`,
      'South African matric maths (NSC) unless a paper named below says otherwise.',
      '',
      '## How to read this',
      `- ${HOW_TO_READ}`,
      ...whoMarked(s).map(t => `- ${t}`),
      `- ${LIMITS}`,
      '- A date is the day it was marked. A pair such as 3/4 is marks earned out of marks available.',
      '- A question got right says nothing certain about each step of its method.',
      '- A topic with nothing marked is unknown, not weak.',
      '- The paper number (#0026) gives the exact numbers used: the same paper and number',
      `  always give the same questions and memo, at ${location.origin}/`,
      '- If you are an AI helping this student: start from what was missed, ask to see their',
      '  working before explaining, and don\'t tell them they would pass or fail.',
      '',
      ...section('Missed', s.having('missed')),
      ...section('Not sure yet', s.having('unsure')),
      ...section('Right', s.having('passed')),
      '## By topic',
      ...topicRows(s).map(r =>
        `- ${r.topic}: ${r.passed} right, ${r.unsure} not sure yet, ${r.missed} missed; last tried ${r.last}`),
      ...(untried(s).length ? [`- Nothing marked yet: ${untried(s).join(', ')}`] : []),
      '',
    ].join('\n');
  }

  function buttons() {
    const button = (textContent, act) => {
      const b = el('button', { type: 'button', textContent });
      b.addEventListener('click', () => act(b));
      return b;
    };
    const shown = el('textarea', { readOnly: true, rows: 14, hidden: true });
    shown.setAttribute('aria-label', 'The report as text');
    return el('div', { className: 'mr-actions' },
      button('Print or save as PDF', () => window.print()),
      button('Copy as text', async b => {
        shown.value = text();
        shown.hidden = false;
        try {
          await navigator.clipboard.writeText(shown.value);
          b.textContent = 'Copied';
        } catch {
          shown.select();
          b.textContent = 'Selected: now copy it';
        }
      }),
      button('Download as text', () => {
        const url = URL.createObjectURL(new Blob([text()], { type: 'text/plain' }));
        el('a', { href: url, download: `maths-report-${window.pitResults.today()}.txt` }).click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      }),
      button('Clear these results', () => {
        if (confirm('Clear every result this report uses? The marks on each paper stay.')) {
          window.pitResults.clear();
        }
      }),
      el('p', { className: 'mr-note', textContent:
        'The text version has every result, for a tutor or an AI such as ChatGPT or Claude. ' +
        'There is no name in the report or the text. ' +
        'What you share, and with whom, is up to you.' }),
      shown);
  }

  document.addEventListener('pit:results', draw);
  // marked in another tab
  window.addEventListener('storage', draw);
  draw();
})();
