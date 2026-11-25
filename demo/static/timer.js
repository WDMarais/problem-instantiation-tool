// An exam-pace clock for working a paper on screen: the paper's marks at 1.2 minutes
// each (3 hours for 150), counting down in the tab bar. It warns at 10 minutes left
// and at time up, then keeps counting into overtime: the paper still gets finished,
// and the student sees by how much it ran over.
//
// Each part has a tick for "done", in whatever order the student works, and the bar
// says how many marks are done beside how many the exam's pace would have done by
// now: marks for time is the exam's own budget, rough for one part, fair over many.
// The memo then shows the time each question's tab was open beside its pace, and
// the marks self-marking gave it.
//
// The time is wall-clock (a background tab's timers are slowed, the clock is not)
// and kept per tab, paper, variant and redo set: a reload doesn't lose it, and a
// new tab is a new sitting. Nothing is sent.
(() => {
  const mount = document.querySelector('.pit-timer');
  const nav = document.querySelector('.qnav');
  if (!mount || !nav) return;

  const BUDGET = Number(mount.dataset.seconds);
  const WARN_AT = 10 * 60;
  const KEY = `timer:${mount.dataset.doc}:${mount.dataset.seed}:${mount.dataset.parts}`;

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

  // { start, paused (ms or null), warned, ended, spent: { q4: ms, ... } }: null
  // until started
  let state = load();
  // { "4.3": true, ... }: the parts ticked done
  let done = (() => {
    try { return JSON.parse(sessionStorage.getItem(DONE_KEY)) || {}; } catch { return {}; }
  })();
  function saveDone() {
    try { sessionStorage.setItem(DONE_KEY, JSON.stringify(done)); } catch { /* not kept */ }
  }

  const elapsed = () =>
    state ? Math.floor(((state.paused ?? Date.now()) - state.start) / 1000) : 0;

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
  // always there, so a paper come back to can be worked fresh
  const over = el('button', {
    type: 'button', className: 'pt-btn', textContent: 'Start over',
    title: 'Clear the clock, the done ticks and your marks on this paper',
  });
  // "38 of 150 marks done · exam pace 45"; a phone gets "38/150 · pace 45"
  const tally = el('span', { className: 'pt-tally' });
  box.append(start, face, pause, over, tally);
  nav.append(box);

  for (const p of parts) {
    // named for its part: a screen reader would otherwise hear only "check mark"
    p.tick = el('button', { type: 'button', className: 'pt-tick', textContent: '✓' });
    p.tick.setAttribute('aria-label', `${p.num} done`);
    p.tick.addEventListener('click', () => {
      if (done[p.num]) delete done[p.num]; else done[p.num] = true;
      saveDone();
      draw();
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
  const barOk = el('button', { type: 'button', className: 'pt-btn', textContent: 'OK' });
  barOk.addEventListener('click', () => { bar.hidden = true; });
  bar.append(barText, barOk);
  nav.after(bar);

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
  function notify(text, times) {
    barText.textContent = text;
    bar.style.top = `${nav.offsetHeight}px`;
    bar.hidden = false;
    beep(times);
  }

  function draw() {
    const running = !!state;
    start.hidden = running;
    face.hidden = pause.hidden = !running;
    box.classList.toggle('pt-paused', running && state.paused != null);
    drawDone();
    if (!running) return;
    const left = BUDGET - elapsed();
    box.classList.toggle('pt-over', left < 0);
    face.textContent = left >= 0 ? `${hms(left)} left` : `${hms(left)} over`;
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

  // at the top of the memo: each question's time beside its exam pace
  const memo = document.querySelector('#memo .memo');
  const times = el('div', { className: 'pt-times', hidden: true });
  memo?.querySelector('h2')?.after(times);
  const minutes = ms => `${Math.round(ms / 60000)} min`;
  // a question only passed through on the way to another isn't listed
  const GLANCE = 30 * 1000;
  function drawTimes() {
    const spent = state?.spent || {};
    times.hidden = !Object.values(spent).some(ms => ms >= GLANCE);
    if (times.hidden || !document.getElementById('memo')?.classList.contains('active')) return;
    times.replaceChildren(
      el('span', { className: 'pt-times-head', textContent: 'Time with each question open' }),
      ...questions.filter(q => spent[q.id] >= GLANCE).map(q => el('span', {
        className: 'pt-time',
        textContent: `Q${q.id.slice(1)} ${minutes(spent[q.id])} · ` +
          `pace ${minutes(q.marks * perMark * 1000)}${scored(q)}`,
      })),
    );
    times.title = 'Counted while the clock runs, for the question on screen; ' +
      'pace is 1.2 minutes a mark; marks are your own, from the memo below';
  }
  // the marks self-marking has given it: "· 9/12 marks", or "· 5/8 marks so far"
  // while lines are still to mark
  function scored(q) {
    const s = window.pitScores?.[q.id.slice(1)];
    if (!s?.marked) return '';
    return ` · ${s.got}/${s.out} marks${s.all ? '' : ' so far'}`;
  }
  document.addEventListener('pit:scores', drawTimes);

  function tick() { account(); check(); draw(); drawTimes(); }

  // a sound needs the page to have been touched first: the Start button is that
  function wakeAudio() {
    try { audio ??= new (window.AudioContext || window.webkitAudioContext)(); } catch { /* silent */ }
    audio?.resume?.();
  }

  start.addEventListener('click', () => {
    wakeAudio();
    state = { start: Date.now(), paused: null, warned: false, ended: false };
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
  // the clock, the ticks, and self-marking's marks (selfmark.js clears its own on
  // pit:start-over)
  over.addEventListener('click', () => {
    const marked = Object.values(window.pitScores || {}).some(s => s.marked);
    if (!state && !Object.keys(done).length && !marked) return;
    if (!confirm('Start this paper over? This clears the clock, your done ticks ' +
      'and your marks.')) return;
    state = null;
    done = {};
    saveDone();
    bar.hidden = true;
    save();
    document.dispatchEvent(new Event('pit:start-over'));
    tick();
  });
  // after a reload a running clock has no sound until the page is touched
  document.addEventListener('pointerdown', wakeAudio, { once: true });
  document.addEventListener('visibilitychange', tick);
  setInterval(tick, 1000);
  mount.hidden = false;
  tick();
})();
