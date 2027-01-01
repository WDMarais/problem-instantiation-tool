// An exam-pace clock for working a paper on screen: the paper's marks at 1.2 minutes
// each (3 hours for 150), counting down in the tab bar. It warns at 10 minutes left
// and at time up, then keeps counting into overtime: the paper still gets finished,
// and the student sees by how much it ran over.
//
// Each part has a tick for "done", in whatever order the student works, and the bar
// says how many marks are done beside how many the exam's pace would have done by
// now: marks for time is the exam's own budget, rough for one part, fair over many.
// A table under the bar gives the time each question's tab was open beside the
// exam's time for it, with the total, and the marks self-marking gave it.
//
// Finish ends the sitting: the clock stops for good, and the bar gives the time it
// took against the exam's, with the times table and the report a tap away. Ticking
// the last part offers it; Start over begins another attempt, and keeps this one's
// marks (attempts.js).
//
// The time is wall-clock (a background tab's timers are slowed, the clock is not)
// and kept per tab, paper, variant and redo set: a reload doesn't lose it, and a
// new tab has a clock of its own. Finish, Start over and closing the tab also put the
// times in the attempt (attempts.js), which outlasts the tab. Nothing is sent.
(() => {
  const mount = document.querySelector('.pit-timer');
  const nav = document.querySelector('.qnav');
  if (!mount || !nav) return;

  const BUDGET = Number(mount.dataset.seconds);
  const WARN_AT = 10 * 60;
  const KEY = `timer:${mount.dataset.doc}:${mount.dataset.seed}:${mount.dataset.parts}`;

  // this sitting's record, shared with self-marking (attempts.js)
  const attempt = window.pitAttempts.here(mount);

  const DONE_KEY = `done:${mount.dataset.doc}:${mount.dataset.seed}:${mount.dataset.parts}`;
  // pace is only shown once it can mean something: 10 marks' worth of time
  const PACE_FROM = 10;

  const el = (tag, props) => Object.assign(document.createElement(tag), props);

  // the parts that carry marks, each with its tick
  const parts = [...document.querySelectorAll('.qsection .slot:not(.stem)')]
    .map(slot => ({
      slot,
      num: slot.querySelector('.slot-num')?.textContent.trim(),
      marks: Number(slot.querySelector('.slot-marks')?.textContent.replace(/\D/g, '') || 0),
    }))
    .filter(p => p.num && p.marks);
  const totalMarks = parts.reduce((sum, p) => sum + p.marks, 0);
  const perMark = totalMarks ? BUDGET / totalMarks : 0;

  // A sitting belongs to its tab: a reload keeps it, another tab on the same paper
  // has its own clock (two tabs sharing one would each save over the other's times).
  // Storage can be missing or throw (private windows, blocked site data); the clock
  // still runs for the visit, it just isn't remembered.
  function load() {
    try { return JSON.parse(sessionStorage.getItem(KEY)) || null; } catch { return null; }
  }
  function save() {
    try {
      if (state) sessionStorage.setItem(KEY, JSON.stringify(state));
      else sessionStorage.removeItem(KEY);
    } catch { /* not kept */ }
  }

  // { began, start (began, later by each pause), paused (ms or null), warned, ended, finished, spent: { q4: ms, ... } }:
  // null until started. A finished sitting is paused for good.
  let state = load();
  // a clock started before there was `began`: fixed now, as `start` moves at each pause
  if (state && state.began === undefined) {
    state.began = state.start;
    save();
  }
  // { "4.3": true, ... }: the parts ticked done
  let done = (() => {
    try { return JSON.parse(sessionStorage.getItem(DONE_KEY)) || {}; } catch { return {}; }
  })();
  function saveDone() {
    try { sessionStorage.setItem(DONE_KEY, JSON.stringify(done)); } catch { /* not kept */ }
  }

  const elapsedMs = () => (state ? (state.paused ?? Date.now()) - state.start : 0);
  const elapsed = () => Math.floor(elapsedMs() / 1000);

  // 2:59:07, 9:05, 0:42
  function hms(seconds) {
    const s = Math.abs(Math.round(seconds));
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const ss = String(s % 60).padStart(2, '0');
    return h ? `${h}:${String(m).padStart(2, '0')}:${ss}` : `${m}:${ss}`;
  }
  function budgetWords(seconds) {
    const m = Math.round(seconds / 60);
    return m >= 60 ? `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ''}` : `${m} min`;
  }

  const box = el('span', { className: 'pt-clock' });
  const start = el('button', {
    type: 'button', className: 'pt-start',
    textContent: `Time it: ${budgetWords(BUDGET)}`,
    title: 'Exam pace: 1.2 minutes a mark',
  });
  const face = el('span', { className: 'pt-face', role: 'timer' });
  const pause = el('button', { type: 'button', className: 'pt-btn' });
  const finish = el('button', {
    type: 'button', className: 'pt-btn pt-extra', textContent: 'Finish',
    title: 'Stop the clock: this sitting is done',
  });
  // always there, so a paper come back to can be worked fresh
  const over = el('button', {
    type: 'button', className: 'pt-btn pt-extra', textContent: 'Start over',
    title: 'A fresh attempt: the clock, the done ticks and your marks from blank',
  });
  // "38 of 150 marks done · exam pace 45"; a phone gets "38/150 · pace 45"
  const tally = el('span', { className: 'pt-tally' });
  // on a phone, while the clock runs, the bar holds the time and Pause, and the rest
  // (.pt-extra, and the light/dark switch) waits behind More, so the paper keeps the
  // screen; a wider window shows them all and no More (timer.css)
  const more = el('button', { type: 'button', className: 'pt-btn pt-more', textContent: 'More' });
  box.append(start, face, pause, more, finish, over, tally);
  // an NSC paper's formulas, in a tab of their own so the clock's tab stays put
  if (mount.dataset.formulas) {
    over.before(el('a', {
      className: 'pt-btn pt-extra', href: mount.dataset.formulas, target: '_blank',
      textContent: 'Formulas', title: 'The formulas the exam gives you, in a new tab',
    }));
  }
  nav.append(box);

  for (const p of parts) {
    // named for its part: a screen reader would otherwise hear only "check mark"
    p.tick = el('button', { type: 'button', className: 'pt-tick', textContent: '✓' });
    p.tick.setAttribute('aria-label', `${p.num} done`);
    p.tick.addEventListener('click', () => {
      if (done[p.num]) delete done[p.num]; else done[p.num] = true;
      saveDone();
      draw();
      if (done[p.num] && allDone()) offerFinish();
    });
    p.slot.append(p.tick);
  }

  // until the first tick, a line under each question's heading saying what the
  // corner boxes are for (only once the clock is going: before, they're optional)
  const hints = [...document.querySelectorAll('.qsection .q-head')].map(head => {
    const hint = el('p', {
      className: 'pt-hint',
      textContent: 'Tick the box in a part\'s corner when it\'s done, in any order: ' +
        'the bar counts your marks done beside the exam pace.',
    });
    head.after(hint);
    return hint;
  });

  // the alert: a bar under the tabs, and a short beep
  const bar = el('div', { className: 'pt-alert', role: 'alert', hidden: true });
  const barText = el('span');
  // the bar's own action, where it has one (Finish, the report): hidden otherwise
  const barAct = el('span', { className: 'pt-act' });
  const barOk = el('button', { type: 'button', className: 'pt-btn', textContent: 'OK' });
  barOk.addEventListener('click', () => { bar.hidden = true; });
  bar.append(barText, barAct, barOk);
  nav.after(bar);

  // on a phone, before the clock starts: switching screens for a formula mid-question
  // is worse than having them on paper, as the exam does (shown by timer.css)
  let onPaper = null;
  if (mount.dataset.formulas) {
    onPaper = el('p', { className: 'pt-on-paper' });
    onPaper.append('Have the formulas on paper before you start: ', el('a', {
      href: mount.dataset.formulas, target: '_blank', textContent: 'print them or copy them out',
    }), '.');
    document.querySelector('main.doc').prepend(onPaper);
  }

  let audio = null;
  function beep(times) {
    if (!audio) return;
    for (let i = 0; i < times; i++) {
      const t = audio.currentTime + i * 0.35;
      const tone = audio.createOscillator();
      const gain = audio.createGain();
      tone.frequency.value = 880;
      gain.gain.setValueAtTime(0.2, t);
      gain.gain.exponentialRampToValueAtTime(0.001, t + 0.25);
      tone.connect(gain).connect(audio.destination);
      tone.start(t);
      tone.stop(t + 0.25);
    }
  }
  function notify(text, times, ...actions) {
    barText.textContent = text;
    barAct.replaceChildren(...actions);
    bar.classList.toggle('pt-good', times === 0);
    bar.style.top = `${nav.offsetHeight}px`;
    bar.hidden = false;
    beep(times);
  }

  function draw() {
    const running = !!state;
    start.hidden = running;
    if (onPaper) onPaper.hidden = running;
    face.hidden = pause.hidden = finish.hidden = !running;
    const finished = running && !!state.finished;
    if (finished) pause.hidden = finish.hidden = true;
    box.classList.toggle('pt-paused', running && state.paused != null && !finished);
    box.classList.toggle('pt-finished', finished);
    box.classList.toggle('pt-running', running);
    drawDone();
    if (!running) return;
    const left = BUDGET - elapsed();
    box.classList.toggle('pt-over', left < 0);
    face.textContent = finished ? `Done in ${hms(elapsed())}`
      : left >= 0 ? `${hms(left)} left` : `${hms(left)} over`;
    pause.textContent = state.paused != null ? 'Resume' : 'Pause';
  }

  function drawDone() {
    let got = 0;
    for (const p of parts) {
      const on = !!done[p.num];
      if (on) got += p.marks;
      p.tick.setAttribute('aria-pressed', String(on));
      p.tick.title = on ? `${p.num} done (tap to undo)` : `Tick ${p.num} when it's done`;
      p.slot.classList.toggle('pt-done', on);
    }
    const anyDone = Object.keys(done).length > 0;
    for (const hint of hints) hint.hidden = !state || anyDone;
    tally.hidden = !state && !anyDone;
    const due = state && elapsed() >= PACE_FROM * perMark
      ? Math.min(totalMarks, Math.floor(elapsed() / perMark)) : null;
    tally.replaceChildren(
      el('span', { className: 'pt-wide', textContent: `${got} of ${totalMarks} marks done` }),
      el('span', {
        className: 'pt-narrow', textContent: `${got}/${totalMarks}${due == null ? ' done' : ''}`,
      }),
    );
    if (due != null) {
      tally.append(
        el('span', { className: 'pt-wide', textContent: ` · exam pace ${due}` }),
        el('span', { className: 'pt-narrow', textContent: ` · pace ${due}` }),
      );
    }
    tally.title = 'Marks for the parts ticked done, beside the marks the exam\'s pace ' +
      '(1.2 minutes a mark) would have done by now';
  }

  // the alerts fire once each, and not again on a reload
  function check() {
    if (!state || state.paused != null) return;
    const left = BUDGET - elapsed();
    if (!state.ended && left <= 0) {
      state.ended = state.warned = true;
      save();
      notify("Time's up. Keep going if you're not done: the clock counts the overtime.", 3);
    } else if (!state.warned && BUDGET > 2 * WARN_AT && left <= WARN_AT) {
      state.warned = true;
      save();
      notify('10 minutes left.', 1);
    }
  }

  // Time with each question's tab showing, while the clock runs and the page is in
  // front: hopping between questions adds to each in turn. The screen only knows
  // which question is showing, not which one is being worked on paper.
  const questions = [...document.querySelectorAll('.qsection[id^="q"]')].map(sec => ({
    id: sec.id,
    marks: Number(sec.querySelector('.q-marks')?.textContent.replace(/\D/g, '') || 0),
  }));
  const showing = () => {
    if (!state || state.paused != null || document.visibilityState !== 'visible') return null;
    const id = document.querySelector('.qsection.active')?.id;
    return questions.some(q => q.id === id) ? id : null;
  };
  let seen = null;
  // the time since the last look goes to the question showing then
  function account() {
    const now = Date.now();
    if (state && seen?.id) {
      state.spent ??= {};
      state.spent[seen.id] = (state.spent[seen.id] || 0) + Math.max(0, now - seen.at);
      save();
    }
    seen = { id: showing(), at: now };
  }
  // a tab change, however it comes (tab, dropdown, a memo number's link back)
  const watch = new MutationObserver(() => { account(); drawTimes(); });
  for (const sec of document.querySelectorAll('.qsection')) {
    watch.observe(sec, { attributes: true, attributeFilter: ['class'] });
  }

  // The Times button opens a table under the bar, on any tab: each question opened,
  // its time beside the exam's time for its marks, and the total of both, so the
  // whole sitting reads against the exam's pace. Self-marking's marks join it once
  // given.
  const timesBtn = el('button', { type: 'button', className: 'pt-btn pt-extra', textContent: 'Times' });
  const times = el('div', { className: 'pt-times', id: 'pt-times', hidden: true });
  // a landmark of its own: it sits between the bar and the paper
  times.setAttribute('role', 'region');
  times.setAttribute('aria-label', 'Time per question');
  timesBtn.setAttribute('aria-controls', times.id);
  timesBtn.setAttribute('aria-expanded', 'false');
  over.before(timesBtn);
  bar.after(times);
  // redrawn each second while open; the Close button stays put, so focus does too
  const timesBody = el('div');
  const close = el('button', { type: 'button', className: 'pt-btn', textContent: 'Close' });
  close.addEventListener('click', () => { showTimes(false); (timesBtn.offsetParent ? timesBtn : more).focus(); });
  times.append(timesBody, close);
  function showTimes(on) {
    times.hidden = !on;
    timesBtn.setAttribute('aria-expanded', String(on));
    drawTimes();
  }
  timesBtn.addEventListener('click', () => showTimes(times.hidden));

  // More opens and closes the rest of the bar; picking one of them closes it again.
  // What sticks under the bar moves with its height.
  function showMore(on) {
    box.classList.toggle('pt-open', on);
    more.setAttribute('aria-expanded', String(on));
    bar.style.top = `${nav.offsetHeight}px`;
    drawTimes();
  }
  more.addEventListener('click', () => showMore(!box.classList.contains('pt-open')));
  for (const extra of box.querySelectorAll('.pt-extra')) {
    extra.addEventListener('click', () => {
      if (!box.classList.contains('pt-open')) return;
      showMore(false);
      if (!extra.offsetParent) more.focus();
    });
  }
  showMore(false);

  const cell = (tag, text) => el(tag, { textContent: text });
  function drawTimes() {
    timesBtn.hidden = !state;
    if (!state) times.hidden = true;
    if (times.hidden) return;
    // under the bar, and under the alert while that shows
    times.style.top = `${nav.offsetHeight + (bar.hidden ? 0 : bar.offsetHeight)}px`;
    const spent = state.spent || {};
    const opened = questions.filter(q => spent[q.id] > 0);
    const scores = window.pitScores || {};
    const marked = opened.some(q => scores[q.id.slice(1)]?.marked);
    const exam = q => q.marks * perMark;
    const row = (name, secs, examSecs, mark) => {
      const tr = el('tr');
      tr.append(cell('th', name), cell('td', hms(secs)), cell('td', hms(examSecs)));
      if (marked) tr.append(cell('td', mark));
      return tr;
    };
    const head = el('tr');
    head.append(cell('th', 'Question'), cell('th', 'Time spent'), cell('th', 'Exam time'));
    if (marked) head.append(cell('th', 'Your marks'));
    const body = opened.map(q => row(
      `Q${q.id.slice(1)}`, spent[q.id] / 1000, exam(q), yourMarks(scores[q.id.slice(1)]),
    ));
    const total = opened.reduce((s, q) => s + spent[q.id] / 1000, 0);
    const totalExam = opened.reduce((s, q) => s + exam(q), 0);
    const got = opened.map(q => scores[q.id.slice(1)]).filter(s => s?.marked);
    const marksSum = got.length
      ? `${got.reduce((s, x) => s + x.got, 0)}/${got.reduce((s, x) => s + x.out, 0)}` : '—';
    const table = el('table');
    table.append(el('thead'), el('tbody'), el('tfoot'));
    table.tHead.append(head);
    table.tBodies[0].append(...body);
    table.tFoot.append(row('Total', total, totalExam, marksSum));
    const diff = Math.round(total - totalExam);
    const verdict = !opened.length
      ? 'No question timed yet: time counts for the question on screen while the ' +
        'clock runs.'
      : diff === 0 ? 'Right on the exam\'s time for these questions.'
        : `${hms(diff)} ${diff > 0 ? 'over' : 'under'} the exam's time for these questions.`;
    timesBody.replaceChildren(
      ...(opened.length ? [table] : []),
      el('p', { className: 'pt-verdict', textContent: verdict }),
      el('p', {
        className: 'pt-times-note',
        textContent: 'Time spent is counted while the clock runs, for the question on ' +
          'screen. Exam time is 1.2 minutes a mark.',
      }),
    );
  }
  // "9/12", or "5/8, 2 lines to mark" while some are still to mark
  function yourMarks(s) {
    if (!s?.marked) return '—';
    const left = s.lines - s.marked;
    return `${s.got}/${s.out}` + (left ? `, ${left} line${left === 1 ? '' : 's'} to mark` : '');
  }
  document.addEventListener('pit:scores', drawTimes);

  const allDone = () => parts.length > 0 && parts.every(p => done[p.num]);
  const report = () => el('a', { className: 'pt-btn', href: '/me/report', textContent: 'Your report' });

  // the last tick offers Finish; on an untimed paper there's nothing to stop, so
  // it just says so
  function offerFinish() {
    if (state?.finished) return;
    if (!state) {
      notify(`All ${totalMarks} marks ticked done.`, 0, report());
      return;
    }
    const now = el('button', { type: 'button', className: 'pt-btn', textContent: 'Finish now' });
    now.addEventListener('click', endSitting);
    notify('Every part is ticked done. Finish the paper and stop the clock?', 0, now);
  }

  function endSitting() {
    if (!state || state.finished) return;
    account();
    state.paused ??= Date.now();
    state.finished = true;
    save();
    keepTimes();
    tick();
    const took = elapsed();
    const diff = Math.round(took - BUDGET);
    const against = diff === 0 ? 'right on the exam\'s time'
      : `${hms(diff)} ${diff > 0 ? 'over' : 'under'} the exam's ${budgetWords(BUDGET)}`;
    const timesNow = el('button', { type: 'button', className: 'pt-btn', textContent: 'Times' });
    timesNow.addEventListener('click', () => showTimes(true));
    notify(`Paper done in ${hms(took)}: ${against}. ` +
      `${doneMarks()} of ${totalMarks} marks ticked done.`, 0, timesNow, report());
  }
  finish.addEventListener('click', endSitting);
  const doneMarks = () => parts.reduce((s, p) => s + (done[p.num] ? p.marks : 0), 0);

  function tick() { account(); check(); draw(); drawTimes(); }

  // a sound needs the page to have been touched first: the Start button is that
  function wakeAudio() {
    try { audio ??= new (window.AudioContext || window.webkitAudioContext)(); } catch { /* silent */ }
    audio?.resume?.();
  }

  start.addEventListener('click', () => {
    wakeAudio();
    // this attempt was timed already, in another tab: the clock again is another sitting
    if (attempt.isTimed()) {
      if (!confirm('You have timed this paper before. Start a new attempt, from ' +
        'blank? The marks and times you have now are kept.')) return;
      startOver();
    }
    const now = Date.now();
    state = { began: now, start: now, paused: null, warned: false, ended: false };
    save();
    tick();
  });
  pause.addEventListener('click', () => {
    wakeAudio();
    account();
    if (state.paused != null) {
      state.start += Date.now() - state.paused;
      state.paused = null;
    } else {
      state.paused = Date.now();
    }
    save();
    tick();
  });
  // the clock's times, into the attempt, which outlasts the tab
  function keepTimes() {
    if (!state) return;
    account();
    attempt.time({
      began: state.began,
      took: elapsedMs(),
      spent: state.spent || {},
      finished: state.finished ? state.paused : null,
    });
  }
  // something is about to read the attempt (its download): give it the times so far
  document.addEventListener('pit:attempt-read', keepTimes);
  // and a tab closed without Finish doesn't lose them
  window.addEventListener('pagehide', keepTimes);

  // The clock and the ticks are cleared, and the page goes on to a new attempt: the
  // old one keeps its marks and times (attempts.js), and self-marking shows the new one's.
  function startOver() {
    keepTimes();
    state = null;
    done = {};
    saveDone();
    bar.hidden = true;
    save();
    attempt.begin();
    document.dispatchEvent(new Event('pit:start-over'));
  }
  over.addEventListener('click', () => {
    const marked = Object.values(window.pitScores || {}).some(s => s.marked);
    if (!state && !Object.keys(done).length && !marked) return;
    if (!confirm('Start this paper over? The clock, your done ticks and your marks ' +
      'start again from blank. The marks and times you have now are kept.')) return;
    startOver();
    tick();
  });
  // after a reload a running clock has no sound until the page is touched
  document.addEventListener('pointerdown', wakeAudio, { once: true });
  document.addEventListener('visibilitychange', tick);
  setInterval(tick, 1000);
  mount.hidden = false;
  tick();
})();
