// Answer pads (worksheets/pads.py): each answer box on /answer/<problem> becomes a
// calculator-like pad that only builds valid input. A key that can't come next does
// nothing; a laptop's keyboard types the same keys.
//
// A pad writes its answer as text into the box it replaces, so what is posted is what a
// student without this script would type, and the server reads and marks it the same
// way. An unfinished answer (a lone minus, half a fraction) is never sent.
const mathlive = document.querySelector('script[data-mathlive]')?.dataset.mathlive;
const FINISH = 'Finish this answer first.';

const el = (tag, props = {}, ...children) => {
  const e = Object.assign(document.createElement(tag), props);
  e.append(...children);
  return e;
};

// ── the parts of an answer ───────────────────────────────────────────────────
// A field takes keys into its slots. press(key, slot) returns the slot the cursor is
// in next, or null where the key can't come there.

const isDigit = key => /^[0-9]$/.test(key);

// a number: whole, decimal, a fraction, or a whole number and a fraction
class NumberField {
  constructor(name) { this.name = name; this.max = 12; this.clear(); }
  clear() { Object.assign(this, { neg: false, shape: 'plain', main: '', num: '', den: '' }); }
  get slots() {
    return { plain: ['main'], fraction: ['num', 'den'], mixed: ['main', 'num', 'den'] }[this.shape];
  }
  label(slot) {
    const what = { main: this.shape === 'mixed' ? 'whole number' : 'number', num: 'top of the fraction', den: 'bottom of the fraction' }[slot];
    return `${this.name ? `${this.name}, ` : ''}${what}`;
  }
  press(key, slot) {
    const first = slot === this.slots[0];
    if (isDigit(key)) {
      if (this[slot].length >= this.max) return null;
      this[slot] += key;
      return slot;
    }
    if (key === '.') {
      if (this.shape !== 'plain' || !this.main || this.main.includes('.')) return null;
      this.main += '.';
      return slot;
    }
    if (key === '-') {
      if (!first || this.neg || this[slot]) return null;
      this.neg = true;
      return slot;
    }
    if (key === 'fraction') {
      if (slot === 'num' && this.num) return 'den'; // 1/3 typed after its 1
      if (this.shape !== 'plain' || this.main.includes('.')) return null;
      [this.num, this.main, this.shape] = [this.main, '', 'fraction'];
      return this.num ? 'den' : 'num';
    }
    if (key === 'mixed') {
      if (this.shape !== 'plain' || !this.main || this.main.includes('.')) return null;
      this.shape = 'mixed';
      return 'num';
    }
    if (key === 'delete') return this.delete(slot);
    return null;
  }
  delete(slot) {
    if (this[slot]) { this[slot] = this[slot].slice(0, -1); return slot; }
    if (slot === 'den') { // the fraction goes, its top stays in the line
      if (this.shape === 'mixed') return 'num';
      [this.main, this.num, this.shape] = [this.num, '', 'plain'];
      return 'main';
    }
    if (slot === 'num' && !this.den && (this.shape === 'mixed' || !this.neg)) {
      this.shape = 'plain';
      return 'main';
    }
    if (this.neg && slot === this.slots[0]) { this.neg = false; return slot; }
    return null;
  }
  get blank() { return !this.neg && this.shape === 'plain' && !this.main; }
  get problem() {
    if (this.slots.some(s => !this[s]) || this.main.endsWith('.')) return FINISH;
    if (this.shape !== 'plain' && !Number(this.den)) return "A fraction can't have 0 at the bottom.";
    return '';
  }
  get text() {
    if (this.shape === 'plain') return `${this.neg ? '-' : ''}${this.main}`;
    if (this.shape === 'fraction') return `${this.neg ? '-' : ''}${this.num}/${this.den}`;
    const sum = `${this.main}+${this.num}/${this.den}`;
    return this.neg ? `-(${sum})` : sum;
  }
  draw(cell) {
    const out = this.neg ? [el('span', { className: 'pad-sign', textContent: '−' })] : [];
    if (this.shape !== 'fraction') out.push(cell('main'));
    if (this.shape !== 'plain') {
      out.push(el('span', { className: 'pad-fraction' }, cell('num'), cell('den')));
    }
    return out;
  }
}

// a whole number of at most *max* digits
class WholeField {
  constructor(name, max = 9) { this.name = name; this.max = max; this.clear(); }
  clear() { this.whole = ''; }
  get slots() { return ['whole']; }
  label() { return this.name; }
  press(key, slot) {
    if (isDigit(key) && this.whole.length < this.max) { this.whole += key; return slot; }
    if (key === 'delete' && this.whole) { this.whole = this.whole.slice(0, -1); return slot; }
    return null;
  }
  get full() { return this.whole.length === this.max; }
  get blank() { return !this.whole; }
  get problem() { return this.whole ? '' : FINISH; }
  get text() { return this.whole; }
  draw(cell) { return [cell('whole')]; }
}

// ── the pads ─────────────────────────────────────────────────────────────────

const say = text => el('span', { className: 'pad-word', textContent: text });
const DIGIT_KEYS = [...'0123456789'].map(d => [d, d, d]);
const D = d => DIGIT_KEYS[d];
const DELETE = ['delete', '⌫', 'delete'];
const NEXT = ['next', '→', 'next box'];
// a face that is a small drawing: # is an empty box, / stacks two, ^ raises one
const FRACTION = ['fraction', '#/#', 'fraction'];
const MIXED = ['mixed', '##/#', 'whole number and fraction'];
const POWER = ['power', '#^#', 'power'];
const LOG = ['log', 'log#( )', 'log to a base'];
const WHOLE_KEYS = [D(7), D(8), D(9), DELETE, D(4), D(5), D(6), NEXT, D(1), D(2), D(3), D(0)];
const NUMBER_KEYS = [
  D(7), D(8), D(9), DELETE,
  D(4), D(5), D(6), FRACTION,
  D(1), D(2), D(3), MIXED,
  ['-', '−', 'minus'], D(0), ['.', '.', 'decimal point'], NEXT,
];

// what each pad is made of: its fields, what is printed around them, and its text
const LAYOUTS = {
  number: () => {
    const n = new NumberField('');
    return { fields: [n], keys: NUMBER_KEYS, draw: f => [f(n)], text: () => n.text };
  },
  ratio: () => {
    const [a, b] = [new WholeField('first part'), new WholeField('second part')];
    return { fields: [a, b], keys: WHOLE_KEYS, draw: f => [f(a), say(':'), f(b)],
      text: () => `${a.text} : ${b.text}` };
  },
  clock: () => {
    const [h, m] = [new WholeField('hours', 2), new WholeField('minutes', 2)];
    return { fields: [h, m], keys: WHOLE_KEYS, draw: f => [f(h), f(m)],
      text: () => `${h.text.padStart(2, '0')} ${m.text}`,
      problem: () => (m.whole.length < 2 ? 'Give the minutes as two digits, like 05.'
        : Number(m.text) > 59 || Number(h.text) > 23 ? "That isn't a time on a 24-hour clock." : '') };
  },
  difference: () => {
    const [h, m] = [new WholeField('hours', 2), new WholeField('minutes', 2)];
    return { fields: [h, m], keys: WHOLE_KEYS, choice: ['ahead', 'behind'],
      draw: f => [f(h), say('hours'), f(m), say('minutes')],
      // no hours, or no minutes, is none of them
      problem: chosen => (h.blank && m.blank ? FINISH
        : Number(m.text) > 59 ? 'Minutes go up to 59: write the rest as hours.'
          : !chosen ? 'Choose ahead or behind.' : ''),
      text: chosen => `${h.text || 0} hours ${m.text || 0} minutes ${chosen}` };
  },
  point: () => {
    const [x, y] = [new NumberField('first coordinate'), new NumberField('second coordinate')];
    return { fields: [x, y], keys: NUMBER_KEYS, draw: f => [say('('), f(x), say(';'), f(y), say(')')],
      text: () => `(${x.text} ; ${y.text})` };
  },
  named: letters => {
    const all = letters.map(l => [l, new NumberField(l)]);
    return { fields: all.map(([, n]) => n), keys: NUMBER_KEYS,
      draw: f => all.map(([l, n]) => el('span', { className: 'pad-named' },
        el('i', { textContent: l }), say('='), f(n))),
      text: () => all.map(([l, n]) => `${l} = ${n.text}`).join(', ') };
  },
};

function drawn(face) {
  if (!face.includes('#')) return [face];
  const box = kind => el('span', { className: `face-box ${kind}` });
  if (face === POWER[1]) return [box(''), box('raised')];
  if (face === LOG[1]) return ['log', box('lowered'), '( )'];
  const stack = el('span', { className: 'face-fraction' }, box('small'), box('small'));
  return face === MIXED[1] ? [box(''), stack] : [stack];
}

function keypad(keys, press, className) {
  const pad = el('div', { className: `pad-keys ${className}` });
  for (const [key, face, name] of keys) {
    const b = el('button', { type: 'button', className: 'pad-key' }, ...drawn(face));
    b.dataset.key = key;
    b.setAttribute('aria-label', name);
    // detail 0 is a press from the keyboard, which keeps its place on the key
    b.addEventListener('click', e => press(key, e.detail > 0));
    pad.append(b);
  }
  return pad;
}

// digits and fractions typed into boxes: every pad but the words and the expression
function boxesPad(layout, changed) {
  const { fields, draw, choice } = layout;
  let at = [fields[0], fields[0].slots[0]];
  let chosen = '';
  const line = el('div', { className: 'pad-line' });
  const picks = (choice || []).map(word => {
    const b = el('button', { type: 'button', className: 'pad-pick', textContent: word });
    b.setAttribute('aria-pressed', 'false');
    b.addEventListener('click', () => {
      chosen = chosen === word ? '' : word;
      picks.forEach(p => p.setAttribute('aria-pressed', String(p.textContent === chosen)));
      changed();
    });
    return b;
  });
  const cells = () => fields.flatMap(f => f.slots.map(s => [f, s]));
  const same = ([f, s], [g, t]) => f === g && s === t;

  function paint(focus) {
    const cell = field => slot => {
      const here = same(at, [field, slot]);
      const b = el('button', { type: 'button', className: `pad-cell${here ? ' here' : ''}`,
        textContent: field[slot] });
      b.setAttribute('aria-label', `${field.label(slot)}: ${field[slot] || 'empty'}`);
      b.addEventListener('click', () => { at = [field, slot]; paint(true); });
      return b;
    };
    line.replaceChildren(
      ...draw(field => el('span', { className: 'pad-field' }, ...field.draw(cell(field)))),
      ...(picks.length ? [el('span', { className: 'pad-picks' }, ...picks)] : []));
    if (focus) line.querySelector('.here').focus({ preventScroll: true });
  }
  function move(by) {
    const all = cells();
    const to = all[all.findIndex(c => same(c, at)) + by];
    if (to) at = to;
    return Boolean(to);
  }
  function press(key, focus = false) {
    if (key === 'next' || key === 'back') move(key === 'next' ? 1 : -1);
    else {
      const slot = at[0].press(key, at[1]);
      if (slot === null) {
        if (key !== 'delete' || !move(-1)) return;
      } else {
        at = [at[0], slot];
        // a two-digit box that is full hands on to the next
        if (at[0].full && at[0].max === 2 && key !== 'delete') move(1);
        changed();
      }
    }
    paint(focus || line.contains(document.activeElement));
  }
  const TYPED = { '/': 'fraction', ' ': 'mixed', ':': 'next', '−': '-', Backspace: 'delete', ArrowRight: 'next', ArrowLeft: 'back' };
  paint(false);
  return {
    nodes: [line, keypad(layout.keys, press, 'four')],
    blank: () => fields.every(f => f.blank) && !chosen,
    problem: () => (layout.problem
      ? (fields.some(f => f.problem) && !choice ? FINISH : layout.problem(chosen))
      : fields.map(f => f.problem).find(Boolean) || ''),
    text: () => layout.text(chosen),
    focus: () => line.querySelector('.here').focus({ preventScroll: true }),
    typed(e) {
      // a space or Enter on a key or a pick presses it
      if (e.key === ' ' && !e.target.classList.contains('pad-cell')) return false;
      press(TYPED[e.key] || e.key);
      return e.key.length === 1 || e.key in TYPED;
    },
  };
}

// a number in words: a tile per word, always the full set
const WORDS = ('one two three four five six seven eight nine ten eleven twelve thirteen '
  + 'fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty '
  + 'seventy eighty ninety hundred thousand million and').split(' ');
function wordsPad(changed) {
  const chosen = [];
  let typing = '';
  const line = el('div', { className: 'pad-line pad-said', tabIndex: 0 });
  line.setAttribute('role', 'group');
  function paint() {
    line.replaceChildren(...chosen.map(say), el('span', { className: 'pad-typing', textContent: typing }));
    line.setAttribute('aria-label', `Your number: ${chosen.join(' ') || 'empty'}`);
  }
  function press(key, focus = false) {
    if (key === 'delete') {
      if (typing) typing = typing.slice(0, -1); else chosen.pop();
    } else if (chosen.length < 20) {
      chosen.push(key);
      typing = '';
    }
    changed();
    paint();
    if (focus) line.focus({ preventScroll: true });
  }
  paint();
  return {
    nodes: [line, keypad([...WORDS.map(w => [w, w, w]), DELETE], press, 'words')],
    blank: () => !chosen.length && !typing,
    problem: () => (typing && !WORDS.includes(typing)) || (typing || chosen.at(-1)) === 'and' ? FINISH : '',
    text: () => [...chosen, ...(typing ? [typing] : [])].join(' '),
    focus: () => line.focus({ preventScroll: true }),
    // letters spell a word on a tile; a space, a hyphen or a comma ends it
    typed(e) {
      if (e.key === 'Backspace') { press('delete'); return true; }
      if (e.target !== line || e.key.length !== 1) return false;
      const next = typing + e.key.toLowerCase();
      if (WORDS.some(w => w.startsWith(next))) { typing = next; changed(); paint(); }
      else if (' -,'.includes(e.key) && WORDS.includes(typing)) press(typing);
      return true;
    },
  };
}

// ── the pads with an editable line of maths (MathLive) ────────────────────────
// expression, and three that add to it: log (a log to any base), solutions (several
// values with "or") and interval (the values of one letter)

const plainTex = tex => tex.replace(/\\left|\\right|\s/g, '');
const OPERATOR = String.raw`(?:[+-]|\\times)`;
const NOT_NEXT = [
  /\.\d*\./, /(?:^|[^\d])\./, // a number has one point, after a digit
  new RegExp(`${OPERATOR}${OPERATOR}`),
  /(?:^|[({])(?:\+|\\times)/, // nothing before a + or a times
  /[A-Za-z](?<!\\[a-z]*)\d/, // x2: a power or a product?
  /\d\\frac(?:\d|\{\d+\})(?:\d|\{\d+\})/, // 4 1/2 would be read as 4 times 1/2
];
const texParts = /\\(?:frac|sqrt|times|placeholder|log(?=_))|[A-Za-z0-9.+\-^(){}_]/g;

export function canStand(tex, letters) {
  const plain = plainTex(tex);
  const parts = plain.match(texParts) || [];
  return parts.join('') === plain
    && parts.every(p => !/^[A-Za-z]$/.test(p) || letters.includes(p))
    && !NOT_NEXT.some(rule => rule.test(plain));
}
export function unfinished(tex) {
  const plain = plainTex(tex);
  return /\\placeholder|\(\)|\{\}|\.(?!\d)/.test(plain)
    || new RegExp(`${OPERATOR}(?:$|[)}])`).test(plain)
    || plain.split('(').length !== plain.split(')').length;
}

// "or", between the pieces of a set of answers
const OR = '\\operatorname{or}';
const pieces = tex => tex.split(/\\operatorname\{(?:\\mathrm\{or\}|or)\}/); // as MathLive gives it back

export function solutionsStand(tex, letters) {
  const all = pieces(tex);
  // an empty piece only at the end, where the next value goes
  return all.every((p, i) => (p.trim() ? canStand(p, letters) : i === all.length - 1));
}

// an interval's signs, one character each; the rest of a piece is a number or the letter
const SIGNS = [[/\\leq?(?![a-z])/g, '≤'], [/\\geq?(?![a-z])/g, '≥'], [/\\lt(?![a-z])/g, '<'],
  [/\\gt(?![a-z])/g, '>'], [/\\neq?(?![a-z])/g, '≠'], [/\\in\s*(?:\\R(?![a-z])|\\mathbb\{R\})/g, '∈'],
  [/\\in(?![a-z])/g, '∋']]; // what is left when the R of "in R" is deleted
const signed = tex => plainTex(SIGNS.reduce((t, [from, to]) => t.replace(from, to), tex));
const SIGN = /[<>≤≥=≠∈∋]/;
const BOUND = /^(?:\\(?:frac|sqrt|placeholder)|[\d.\-{}])*$/;

function pieceStands(piece, letter, alone) {
  const terms = piece.split(SIGN);
  const signs = piece.match(new RegExp(SIGN, 'g')) || [];
  const last = terms.length - 1;
  if (!terms.every((t, i) => (t === letter || (BOUND.test(t) && !/[\d}]-|--|\.\d*\.|(?:^|\D)\./.test(t)))
    && (t || i === last))) return false;
  if (terms.filter(t => t === letter).length > 1) return false;
  if (!signs.length) return true;
  if (signs.some(s => '=≠∈∋'.includes(s))) { // x = 2; and x not 2, or any x, as the whole answer
    return signs.length === 1 && terms[0] === letter && (signs[0] === '=' || alone)
      && (!'∈∋'.includes(signs[0]) || !terms[1]);
  }
  if (signs.length > 2 || (signs.length === 2 && terms[1] !== letter)) return false;
  // 3 < x > 1: both signs point one way
  return new Set(signs.map(s => '<≤'.includes(s))).size === 1
    && (signs.length === 2 || !terms[1] || terms.includes(letter));
}
export function intervalStands(tex, letters) {
  const all = pieces(tex).map(signed);
  return all.every((p, i) => (p ? pieceStands(p, letters[0], all.length === 1) : i === all.length - 1));
}
export function intervalUnfinished(tex, letters) {
  return pieces(tex).map(signed).some(p => {
    const terms = p.split(SIGN);
    return !intervalStands(tex, letters) || terms.length < 2 || !terms.includes(letters[0])
      || (!p.endsWith('∈') && terms.some(t => !t || t === '-' || unfinished(t)));
  });
}
// what a line may hold after a delete, so a wrong first bound can be replaced: only
// the pad's own parts, in any order
const known = (tex, letters) => pieces(tex).map(signed).join('').replace(new RegExp(SIGN, 'g'), '')
  .replace(texParts, p => (/^[A-Za-z]$/.test(p) && !letters.includes(p) ? '?' : '')) === '';

// Deleting one bracket leaves MathLive's one-sided pair ("(x" with an invisible end),
// which is no answer: the other goes too. The line without them, or null.
export function withoutHalfPair(tex) {
  const marks = [...tex.matchAll(/\\(left|right)([.()])/g)];
  const half = marks.findIndex(m => m[2] === '.');
  if (half < 0) return null;
  const step = marks[half][1] === 'right' ? -1 : 1;
  let depth = 0;
  for (let i = half; marks[i]; i += step) {
    depth += marks[i][1] === marks[half][1] ? 1 : -1;
    if (!depth) {
      const [a, b] = [marks[half], marks[i]].sort((m, n) => m.index - n.index);
      return tex.slice(0, a.index) + tex.slice(a.index + a[0].length, b.index) + tex.slice(b.index + b[0].length);
    }
  }
  return null;
}

// a log is of what is in its bracket: "log base 3 of 2" would read as base 32
const LOG_BARE = /\\log_(?:[^{]|\{(?:[^{}]|\{[^{}]*\})*\})(?!\()/;
export function logUnfinished(tex) {
  return unfinished(tex) || LOG_BARE.test(plainTex(tex));
}

// two letters side by side are a product, which the marking wants said: nx is n*x
export function withTimes(text) {
  return text.replace(/sqrt|log|\bor\b|[A-Za-z](?=\s*(?!or\b)[A-Za-z(])/g,
    m => (m.length > 1 ? m : `${m}*`));
}

// how long an answer is, as worksheets.pads.items_in counts it
const ITEM = /sqrt|log|or|[<>]=|[^\s()*_]/g;
export const itemsIn = text => (text.replaceAll('**', '^').match(ITEM) || []).length;

const EXPRESSION_KEYS = [
  D(7), D(8), D(9), ['+', '+', 'plus'], DELETE,
  D(4), D(5), D(6), ['-', '−', 'minus'], FRACTION,
  D(1), D(2), D(3), ['times', '×', 'times'], POWER,
  D(0), ['.', '.', 'decimal point'], ['brackets', '( )', 'brackets'], ['root', '√', 'square root'],
  ['right', '→', 'move right'],
];
const INTERVAL_KEYS = [
  D(7), D(8), D(9), ['<', '<', 'less than'], DELETE,
  D(4), D(5), D(6), ['>', '>', 'greater than'], FRACTION,
  D(1), D(2), D(3), ['≤', '≤', 'less than or equal to'], ['root', '√', 'square root'],
  D(0), ['.', '.', 'decimal point'], ['-', '−', 'minus'], ['≥', '≥', 'greater than or equal to'],
  ['right', '→', 'move right'],
];
const OR_KEY = ['or', 'or', 'or'];
// each line of maths: the keys beside its letters, its other keys, and what it takes
const LINES = {
  expression: { extra: [], keys: EXPRESSION_KEYS, stands: canStand, unfinished },
  log: { extra: [LOG], keys: EXPRESSION_KEYS, loose: true, unfinished: logUnfinished,
    stands: (tex, letters) => canStand(tex, letters) && !LOG_BARE.test(plainTex(tex)) },
  solutions: { extra: [OR_KEY], keys: EXPRESSION_KEYS, stands: solutionsStand,
    unfinished: tex => pieces(tex).some(p => !p.trim() || unfinished(p)), loose: true },
  interval: { extra: [['=', '=', 'equals'], ['≠', '≠', 'not equal to'],
    ['real', '∈ ℝ', 'is any real number'], OR_KEY], keys: INTERVAL_KEYS,
    stands: intervalStands, unfinished: intervalUnfinished, loose: true },
};

async function mathsPad(kind, letters, most, changed) {
  const pad = LINES[kind];
  const { MathfieldElement } = await import(mathlive);
  MathfieldElement.soundsDirectory = null;
  MathfieldElement.fontsDirectory = null; // the page has KaTeX's
  const mf = new MathfieldElement();
  mf.className = 'pad-maths';
  mf.setAttribute('aria-label', 'Your answer');
  let last = { tex: '', position: 0 };
  let deleting = false;
  const read = () => mf.getValue('latex');
  // MathLive spells an operator's name out: "2o r 6"
  const text = () => {
    const typed = mf.getValue('ascii-math').replace(/o r/g, ' or ');
    return kind === 'interval' ? typed : withTimes(typed);
  };
  mf.addEventListener('input', () => {
    let tex = read();
    const whole = deleting && withoutHalfPair(tex);
    if (whole !== null && whole !== false) {
      const [at, after] = [mf.position, mf.lastOffset - mf.position];
      const wasRight = tex.includes('\\right.');
      mf.setValue(whole, { silenceNotifications: true });
      mf.position = Math.max(0, wasRight ? mf.lastOffset - after + 1 : at - 1);
      tex = read();
    }
    const fits = deleting || itemsIn(text()) <= most;
    if ((fits && pad.stands(tex, letters)) || (deleting && pad.loose && known(tex, letters))) last = { tex, position: mf.position };
    else {
      mf.setValue(last.tex, { silenceNotifications: true });
      mf.position = last.position;
    }
    changed();
  });
  const INSERT = { fraction: '\\frac{#@}{#?}', power: '#@^{#?}', root: '\\sqrt{#?}', brackets: '\\left(#?\\right)', times: '\\times',
    log: '\\log_{#?}\\left(#?\\right)', or: OR, real: '\\in\\R', '≤': '\\le', '≥': '\\ge', '≠': '\\ne' };
  const COMMAND = { delete: 'deleteBackward', left: 'moveToPreviousChar', right: 'moveToNextChar' };
  function press(key) {
    deleting = key === 'delete';
    // a log's base, then what it is of: on to the box still empty
    if (key === 'right' && kind === 'log' && read().includes('\\placeholder')) mf.executeCommand('moveToNextPlaceholder');
    else if (COMMAND[key]) mf.executeCommand(COMMAND[key]);
    else {
      // a fraction or a power takes the number before it, but never a sign or an "or"
      const before = signed(pieces(mf.getValue(0, mf.position, 'latex')).at(-1));
      const put = /[\w)}]$/.test(before) ? INSERT[key] : INSERT[key]?.replace('#@', '#?');
      mf.insert(put || key, { focus: true, selectionMode: INSERT[key]?.includes('#?') ? 'placeholder' : 'after' });
    }
    mf.focus();
  }
  // before MathLive's own reading of a key: only the pad's
  mf.addEventListener('keydown', e => {
    const stop = () => { e.preventDefault(); e.stopImmediatePropagation(); };
    const chord = e.ctrlKey || e.metaKey || e.altKey;
    deleting = e.key === 'Backspace' || e.key === 'Delete';
    if (e.key === '*') { stop(); press('times'); }
    else if (!chord && kind === 'interval' && '<>='.includes(e.key)) {
      stop();
      // typed "<=" is one sign
      const before = e.key === '=' && read().slice(-1);
      if (before === '<' || before === '>') { press('delete'); press(before === '<' ? '≤' : '≥'); }
      else press(e.key);
    } else if (!chord && e.key === 'o' && pad.extra.includes(OR_KEY) && !letters.includes('o')) { stop(); press('or'); }
    else if (e.key === 'Enter') { stop(); mf.closest('form').requestSubmit(); }
    else if (chord ? !['a', 'c', 'z', 'y'].includes(e.key.toLowerCase()) : e.key.length === 1
      && !/[0-9+\-.()/^]/.test(e.key) && !letters.includes(e.key)) stop();
  }, { capture: true });
  for (const kind of ['paste', 'drop']) mf.addEventListener(kind, e => { e.preventDefault(); e.stopImmediatePropagation(); }, { capture: true });
  const letterKeys = [...letters.map(l => [l, l, l]), ...pad.extra, ['left', '←', 'move left']];
  return {
    nodes: [mf, keypad(letterKeys, press, kind === 'interval' ? 'letters six' : 'letters'), keypad(pad.keys, press, 'five')],
    ready() {
      mf.mathVirtualKeyboardPolicy = 'manual';
      mf.menuItems = [];
      mf.inlineShortcuts = {};
      mf.smartMode = false;
    },
    blank: () => !read(),
    problem: () => (pad.unfinished(read(), letters) ? FINISH : ''),
    text,
    focus: () => mf.focus(),
    typed: () => false, // the line reads its own keys
  };
}

// ── the page ─────────────────────────────────────────────────────────────────

const form = document.querySelector('.answers form');
const tally = form?.querySelector('.tally');
const pads = [];

async function mountPad(answer) {
  const { pad: kind, letters: printed, items } = answer.dataset;
  const letters = printed ? printed.split(' ') : [];
  const input = answer.querySelector('input');
  const result = answer.querySelector('.result');
  const changed = () => { result.textContent = ''; tally.textContent = ''; };
  const pad = LINES[kind] ? await mathsPad(kind, letters, Number(items), changed)
    : kind === 'words' ? wordsPad(changed) : boxesPad(LAYOUTS[kind](letters), changed);

  const label = answer.querySelector('label');
  label.id = `${input.id}-label`;
  label.removeAttribute('for');
  const box = el('div', { className: 'pad' }, ...pad.nodes);
  answer.setAttribute('role', 'group');
  answer.setAttribute('aria-labelledby', label.id);
  input.type = 'hidden';
  input.value = ''; // a browser going back may put the old text there
  input.after(pad.nodes[0]);
  answer.querySelector('.hint').remove();
  result.after(box);
  pad.ready?.();
  answer.addEventListener('focusin', () => open(answer));
  answer.addEventListener('keydown', e => {
    if (e.ctrlKey || e.metaKey || e.altKey || e.defaultPrevented) return;
    if (e.key === 'Enter' && !e.target.matches('.pad-key, .pad-pick')) {
      e.preventDefault();
      form.requestSubmit();
    } else if (pad.typed(e)) e.preventDefault();
  });
  pads.push({ answer, input, result, pad });
}

// one keypad on screen at a time: the answer being given
function open(answer) {
  for (const a of form.querySelectorAll('.answer')) a.classList.toggle('open', a === answer);
}

function show(result, text, state) {
  result.replaceChildren(el('span', { className: `said ${state}`, textContent: text }));
}

async function check() {
  const stuck = pads.filter(({ pad }) => !pad.blank() && pad.problem());
  stuck.forEach(({ result, pad }) => show(result, pad.problem(), 'unread'));
  if (stuck.length) {
    tally.textContent = '';
    open(stuck[0].answer);
    stuck[0].pad.focus();
    return;
  }
  for (const { input, pad } of pads) input.value = pad.blank() ? '' : pad.text();
  tally.textContent = 'Checking...';
  try {
    const reply = await fetch(form.action, { method: 'POST', body: new URLSearchParams(new FormData(form)) });
    if (!reply.ok) throw new Error(`${reply.status}`);
    const page = new DOMParser().parseFromString(await reply.text(), 'text/html');
    const marked = page.querySelectorAll('.answers .result');
    form.querySelectorAll('.result').forEach((r, i) => r.replaceChildren(...marked[i].childNodes));
    tally.textContent = page.querySelector('.answers .tally').textContent;
  } catch {
    tally.textContent = "We couldn't check that just now. Your answer is still here: try again.";
  }
}

if (form) {
  const answers = [...form.querySelectorAll('.answer')];
  // a pad that can't load leaves its plain box, which works the same
  await Promise.allSettled(answers.map(mountPad));
  if (pads.length) {
    form.addEventListener('submit', e => { e.preventDefault(); check(); });
    open(answers.find(a => !a.hasAttribute('data-optional')));
  }
  form.dataset.ready = '1';
}
