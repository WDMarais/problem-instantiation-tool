// What a student did, kept in this browser: one record per question or move, written
// by the pages that mark something and read by the report (/me/report) and by sync.
// This file is the only one that touches the storage. Nothing here is sent anywhere.
//
// A record is {skill, result, date, how, from} and sometimes {marks, scaffolded}:
//   skill       "node:<graph node>", "part:<problem>" or "part:<problem>/<part>"
//   result      "passed" or "missed"
//   date        the device's own day, "2026-12-29"
//   how         "self" (marked against a memo) or "checked" (marked by the site)
//   from        which paper or check, its number, and the part
//   marks       [got, out of], on a self mark
//   scaffolded  true where the answer's form was given
// It never holds a name, an address, a profile or what was typed. (from, skill) is its
// key: the same line marked again replaces the record, and moves it to the end, so the
// list is in the order things were done.
//
// After a change, document gets a "pit:results" event whose detail is
// {put, removed, source}, source "device" or "sync". The shape is agreed with the
// accounts side (board: parallel-run-11.md); change it there first.
window.pitResults = (() => {
  const KEY = 'pit.results';
  const VERSION = 1;
  const ID = /^[A-Za-z0-9_.:/()-]{1,120}$/;
  const FIELDS = ['skill', 'result', 'date', 'how', 'from', 'marks', 'scaffolded'];

  class ResultRecordError extends Error {
    constructor(why, record) {
      super(`not a result record (${why}): ${JSON.stringify(record)}`);
      this.name = 'ResultRecordError';
    }
  }

  const isDay = d => {
    if (typeof d !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(d)) return false;
    const at = new Date(`${d}T00:00:00Z`);
    return !Number.isNaN(at.getTime()) && at.toISOString().startsWith(d);
  };

  function checked(r) {
    const no = why => { throw new ResultRecordError(why, r); };
    if (r === null || typeof r !== 'object' || Array.isArray(r)) no('not an object');
    const extra = Object.keys(r).filter(k => !FIELDS.includes(k));
    if (extra.length) no(`unknown ${extra.join(', ')}`);
    if (!ID.test(r.skill) || !/^(node|part):./.test(r.skill)) no('skill');
    if (typeof r.from !== 'string' || !ID.test(r.from)) no('from');
    if (!['passed', 'missed'].includes(r.result)) no('result');
    if (!['self', 'checked'].includes(r.how)) no('how');
    if (!isDay(r.date)) no('date');
    if (r.marks !== undefined) {
      const m = r.marks;
      if (!Array.isArray(m) || m.length !== 2 || !m.every(Number.isInteger)) no('marks');
      if (m[0] < 0 || m[1] < 1 || m[0] > m[1]) no('marks');
      if ((r.result === 'passed') !== (m[0] === m[1])) no('marks and result disagree');
    }
    if (r.scaffolded !== undefined && typeof r.scaffolded !== 'boolean') no('scaffolded');
    // a copy, its fields in one order, so equal records are equal text
    return Object.fromEntries(FIELDS.filter(k => r[k] !== undefined).map(k => [k, r[k]]));
  }

  const keyOf = r => `${r.from} ${r.skill}`;
  let visit = [];     // the list when storage can't be used: for this page only
  let kept = true;

  function read() {
    let raw;
    try { raw = localStorage.getItem(KEY); } catch { kept = false; return visit; }
    if (raw === null) return kept ? [] : visit;
    let got;
    try { got = JSON.parse(raw); } catch { got = null; }
    if (got?.v !== VERSION || !Array.isArray(got.results)) {
      // not ours to guess at: set aside under another name, not written over
      console.error(`${KEY}: not version ${VERSION} of the results list`);
      try {
        localStorage.setItem(`${KEY}.unread`, raw);
        localStorage.removeItem(KEY);
      } catch { kept = false; }
      return [];
    }
    return got.results;
  }

  function write(list) {
    visit = list;
    try {
      localStorage.setItem(KEY, JSON.stringify({ v: VERSION, results: list }));
      kept = true;
    } catch { kept = false; }
  }

  function tell(put, removed, source) {
    document.dispatchEvent(new CustomEvent('pit:results', { detail: { put, removed, source } }));
  }

  // the list with `records` in it, and the ones that changed something
  function merged(list, records) {
    const by = new Map(list.map(r => [keyOf(r), r]));
    const put = new Map();
    for (const r of records.map(checked)) {
      const old = by.get(keyOf(r));
      if (old && JSON.stringify(old) === JSON.stringify(r)) continue;
      by.delete(keyOf(r));
      by.set(keyOf(r), r);
      put.set(keyOf(r), r);
    }
    return { list: [...by.values()], put: [...put.values()] };
  }

  return {
    all: () => read().map(r => ({ ...r })),

    put(records) {
      const got = merged(read(), records);
      if (!got.put.length) return;
      write(got.list);
      tell(got.put, [], 'device');
    },

    remove(from, skill) {
      const list = read();
      const left = list.filter(r => r.from !== from || r.skill !== skill);
      if (left.length === list.length) return;
      write(left);
      tell([], [{ from, skill }], 'device');
    },

    clear() {
      const removed = read().map(({ from, skill }) => ({ from, skill }));
      if (!removed.length) return;
      write([]);
      tell([], removed, 'device');
    },

    // the whole list as sync has it
    replace(records) {
      const { list } = merged([], records);
      const now = new Set(list.map(keyOf));
      const removed = read().filter(r => !now.has(keyOf(r)))
        .map(({ from, skill }) => ({ from, skill }));
      write(list);
      tell(list, removed, 'sync');
    },

    // whether the last write reached this browser's storage
    saved: () => kept,

    // today on this device, or the day it was at *d*
    today(d = new Date()) {
      const two = n => String(n).padStart(2, '0');
      return `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}`;
    },

    ResultRecordError,
  };
})();
