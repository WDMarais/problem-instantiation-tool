"""
Step-by-step answer entry: a second representation of the problem model.

The paper card prints a question and its memo. This page asks for the method
instead: one input per move result (read the asymptotes, then M; f(0), then D; …),
each checked as it is entered, with follow-through. A later value that is right
from the student's own earlier mistake earns the memos' "CA" mark rather than a
second penalty (``problem_instantiation_tool.model.check``).

The words are a catalogue keyed by (op, result), separate from the model, so a
translation is another catalogue. A point is typed into two boxes and an interval
into two ends between two bracket toggles, with the notation printed around them, so
the concept is checked apart from the punctuation (``parse_entry`` reads the whole
notation as typed, for a notation mode later). Numbers go through a strict parser
(whole numbers, fractions, terminating decimals). Nothing typed is ever evaluated as
code.

Pilot: ``hyperbola_properties`` only (docs: the problem-representation split).
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from typing import Any, Callable

import sympy

from content.problems import hyperbola_properties as hp
from content.steps.hyperbola import OPS as HYPERBOLA_OPS
from problem_instantiation_tool.model import Op, ProblemModel, Verdict, check
from worksheets.cards import ProblemCard
from worksheets.generate import PROBLEMS
from worksheets.paper import _html_document
from worksheets.templates.functions import (
    HYPERBOLA_LAYERS,
    hyperbola_properties_diagram,
)
from worksheets.variants import variant


class EntryParseError(ValueError):
    """A typed answer is not in the shape its box asks for (a number, a point
    "(x; y)", an interval "[a; b)", or one of a box's choices)."""


class EntryActionError(ValueError):
    """A posted page action (add or remove a piece of a set) names no set box on
    the page, no piece in it, or is not an action at all."""


class NoEntryForm(LookupError):
    """A problem has no step-by-step entry form (only the pilot has one)."""


@dataclass(frozen=True)
class EntryForm:
    """What a problem needs for step-by-step entry: its model, the ops to re-run
    its moves, and the words for each move result's box."""

    model: Callable[[dict], ProblemModel]
    ops: dict[str, Op]
    labels: dict[tuple[str, str], str]  # (op, result) → label; inline math in $…$
    choices: dict[str, dict[str, str]]  # result name → {value: words}, for a pick
    diagram: Callable[[ProblemModel, bool], str]  # (model, layered) → SVG
    layers: dict[str, str]  # the diagram's groups a student may hide → words


# The words a box shows, per (op, result). Inline maths in $…$.
_HYPERBOLA_LABELS = {
    ("read_asymptotes", "x_asymptote"): "Vertical asymptote: $x =$",
    ("read_asymptotes", "y_asymptote"): "Horizontal asymptote: $y =$",
    ("intersect", "m_x"): "M: $x$-coordinate",
    ("intersect", "m_y"): "M: $y$-coordinate",
    ("substitute", "d_y"): "$f(0) =$",
    ("line_through", "t"): r"Substitute M into $y = x + t$: $\;t =$",
    ("solve_zero", "c_x"): "Solve $f(x) = 0$: $x =$",
    ("sign_region", "solution_set"): "The values of $x$",
    ("minimise_distance", "u"): r"A is $u$ units right of and above M: $\;u =$",
    ("point_on_branch", "a_x"): "A: $x$-coordinate",
    ("point_on_branch", "a_y"): "A: $y$-coordinate",
    ("identify_transformation", "transformation"): "$f$ to $h$ is a",
    ("image", "a_prime"): "$A'$",
    ("distance", "aa_prime"): "$AA' =$",
}

_TRANSFORMATIONS = {
    "reflect_in_y_axis": "reflection in the y-axis",
    "reflect_in_x_axis": "reflection in the x-axis",
    "reflect_in_y_equals_x": "reflection in the line y = x",
    "translate_horizontally": "horizontal shift",
}

FORMS: dict[str, EntryForm] = {
    "hyperbola_properties": EntryForm(
        model=hp.model,
        ops=HYPERBOLA_OPS,
        labels=_HYPERBOLA_LABELS,
        choices={"transformation": _TRANSFORMATIONS},
        diagram=hyperbola_properties_diagram,
        layers=HYPERBOLA_LAYERS,
    ),
}


# ── reading what was typed ────────────────────────────────────────────────────

_NUM = r"-?\s*\d+(?:[.,]\d+)?(?:\s*/\s*\d+)?"
_NUMBER = re.compile(rf"\s*({_NUM})\s*")
_POINT = re.compile(rf"\s*\(\s*({_NUM})\s*;\s*({_NUM})\s*\)\s*")
_INTERVAL = re.compile(rf"\s*([\[(])\s*({_NUM})\s*;\s*({_NUM})\s*([\])])\s*")


def _number(text: str) -> sympy.Rational:
    text = re.sub(r"\s+", "", text).replace(",", ".")
    num, _, den = text.partition("/")
    value = sympy.Rational(num)  # exact: "2.5" is 5/2, never a float
    if den:
        if int(den) == 0:
            raise EntryParseError(f"{text!r} divides by zero")
        value /= int(den)
    return value


def _number_box(text: str) -> sympy.Rational:
    if not _NUMBER.fullmatch(text):
        raise EntryParseError(f"{text!r} is not a number like -7, 5/3 or 2.5")
    return _number(text)


_INFINITY = re.compile(r"([+-]?)(?:∞|inf|infinity)")


def _end_box(text: str) -> sympy.Expr:
    """An interval's end: a number, or ∞ / −∞ (also typed ``inf``, ``-inf``)."""
    m = _INFINITY.fullmatch(re.sub(r"\s+", "", text).replace("−", "-").lower())
    if m:
        return -sympy.oo if m[1] == "-" else sympy.oo
    if not _NUMBER.fullmatch(text):
        raise EntryParseError(f"{text!r} is not a number like -7, 5/3 or 2.5, or ∞")
    return _number(text)


def shape(like: Any, choices: dict[str, str] | None = None) -> str:
    """What a box asks for, from the model's value for it: "choice", "set",
    "point" or "number"."""
    if choices is not None:
        return "choice"
    if isinstance(like, sympy.Set):
        return "set"
    if isinstance(like, tuple):
        return "point"
    return "number"


# The inputs each shape is typed into. The page prints the notation around them
# ("(", ";", ")"), so the concept is checked apart from the punctuation. A set has
# no fixed parts: it is built from pieces (``PIECES``) the student adds, so the
# page never says how many pieces the answer has, or of what kind.
PARTS = {
    "number": ("",),
    "choice": ("",),
    "point": ("x", "y"),
}
PIECES = {
    "interval": ("left", "lo", "hi", "right"),
    "value": ("v",),
}
_PIECE_WORDS = {"interval": "+ interval", "value": "+ single value"}
_MAX_PIECES = 8
_PIECE_KEY = re.compile(r"(\d+)\.(\w+)")
_LEFT, _RIGHT = ("[", "("), ("]", ")")


def field(name: str, part: str) -> str:
    """The form field for one part of a box: ``t``, ``a_prime.x``, …"""
    return f"{name}.{part}" if part else name


def box_parts(name: str, kind: str, typed: dict[str, str] | None) -> dict[str, str]:
    """The typed parts of one box (part → text): its ``PARTS``, or for a set every
    field under ``name.`` (``0.kind``, ``0.lo``, …, ``none``)."""
    typed = typed or {}
    if kind == "set":
        prefix = f"{name}."
        return {k[len(prefix) :]: v for k, v in typed.items() if k.startswith(prefix)}
    return {p: typed.get(field(name, p), "") for p in PARTS[kind]}


def pieces(parts: dict[str, str]) -> list[tuple[str, dict[str, str]]]:
    """A set box's pieces in order: (kind, piece part → text)."""
    found: dict[int, dict[str, str]] = {}
    for key, text in parts.items():
        m = _PIECE_KEY.fullmatch(key)
        if m:
            found.setdefault(int(m[1]), {})[m[2]] = text
    out = []
    for i in sorted(found):
        kind = found[i].get("kind", "")
        if kind not in PIECES:
            raise EntryParseError(f"piece {i + 1} is not an interval or a value")
        out.append((kind, {p: found[i].get(p, "") for p in PIECES[kind]}))
    return out


def is_blank(kind: str, parts: dict[str, str]) -> bool:
    """Whether nothing was typed in a box (a set's added but empty pieces count as
    nothing)."""
    if kind == "set":
        return parts.get("none") != "1" and not any(
            t.strip() for _, p in pieces(parts) for t in p.values()
        )
    return not any(t.strip() for t in parts.values())


def _read_piece(kind: str, parts: dict[str, str]) -> sympy.Set:
    if kind == "value":
        if not parts["v"]:
            raise EntryParseError("fill in the value")
        return sympy.FiniteSet(_number_box(parts["v"]))
    if parts["left"] not in _LEFT or parts["right"] not in _RIGHT:
        raise EntryParseError("choose both brackets")
    if not (parts["lo"] and parts["hi"]):
        raise EntryParseError("fill in both ends")
    # sympy keeps an infinite end open whichever bracket was chosen; tidy_note says so
    return sympy.Interval(
        _end_box(parts["lo"]),
        _end_box(parts["hi"]),
        left_open=parts["left"] == "(",
        right_open=parts["right"] == ")",
    )


def _read_pieces(parts: dict[str, str]) -> list[sympy.Set]:
    """A set box's pieces read one by one, in the order they were typed."""
    built = pieces(parts)
    if parts.get("none") == "1":
        if built:
            raise EntryParseError("no values is ticked, but there are pieces too")
        return []
    sets = []
    for i, (kind, p) in enumerate(built, 1):
        p = {k: v.strip() for k, v in p.items()}
        if not any(p.values()):
            raise EntryParseError(f"piece {i} is empty: fill it in or remove it")
        try:
            sets.append(_read_piece(kind, p))
        except EntryParseError as e:
            raise EntryParseError(f"piece {i}: {e}") from e
    return sets


def _read_set(parts: dict[str, str]) -> sympy.Set:
    return sympy.Union(*_read_pieces(parts))


def set_text(parts: dict[str, str]) -> str:
    """A set box as typed so far, in the student's order: ``(1; 5] ∪ {6}``, with
    "…" for an empty end and "?" for an unchosen bracket. The page's script
    (``_SET_JS``) writes the same line as the student types."""
    if parts.get("none") == "1":
        return "no values"
    said = []
    for kind, p in pieces(parts):
        p = {k: v.strip() or "…" for k, v in p.items()}
        if kind == "value":
            said.append(f"{{{p['v']}}}")
        else:
            left, right = (b if b != "…" else "?" for b in (p["left"], p["right"]))
            said.append(f"{left}{p['lo']}; {p['hi']}{right}")
    return " ∪ ".join(said) or "nothing yet"


def _components(s: sympy.Set) -> list[sympy.Set]:
    """``s`` as builder pieces in increasing order: intervals and single values."""
    if s is sympy.S.EmptySet:
        return []
    parts = s.args if isinstance(s, sympy.Union) else (s,)
    out: list[sympy.Set] = []
    for p in sorted(parts, key=lambda p: p.inf):
        if isinstance(p, sympy.FiniteSet):
            out.extend(sympy.FiniteSet(v) for v in sorted(p))
        else:
            out.append(p)
    return out


def _end_words(v: sympy.Expr) -> str:
    return {sympy.oo: "∞", -sympy.oo: "-∞"}.get(v, str(v))


def _piece_words(s: sympy.Set) -> str:
    if isinstance(s, sympy.FiniteSet):
        return f"{{{s.args[0]}}}"
    left, right = "(" if s.left_open else "[", ")" if s.right_open else "]"
    return f"{left}{_end_words(s.start)}; {_end_words(s.end)}{right}"


def _closed_at_infinity(parts: dict[str, str]) -> bool:
    """Whether a typed interval puts a square bracket at ∞ or −∞."""
    for kind, p in pieces(parts):
        if kind != "interval":
            continue
        ends = ((p["left"], p["lo"]), (p["right"], p["hi"]))
        if any(b in "[]" and _end_box(e).is_infinite for b, e in ends):
            return True
    return False


def tidy_note(parts: dict[str, str]) -> str:
    """A note when a set box reads as a set written differently from how it was
    typed: pieces out of order, pieces that join up, or a square bracket at ∞.
    Empty when it was already written that way. Not a mark: the set is what is
    checked."""
    typed = _read_pieces(parts)
    tidy = _components(sympy.Union(*typed))
    notes = []
    if _closed_at_infinity(parts):
        notes.append("∞ is never reached, so it always takes a round bracket.")
    if typed != tidy:
        words = " ∪ ".join(_piece_words(p) for p in tidy) or "no values"
        if len(typed) == len(tidy) and set(typed) == set(tidy):
            notes.append(f"The same set, written in order: {words}")
        else:
            notes.append(f"The same set, written more simply: {words}")
    return " ".join(notes)


def read_parts(
    parts: dict[str, str], like: Any, choices: dict[str, str] | None = None
) -> Any:
    """One box's typed parts (see ``box_parts``) read as a value shaped like
    ``like``. A point comes from its two coordinates; a set is the union of its
    pieces (an interval from two brackets and two ends, or a single value), or
    empty when "no values" is ticked. Each part must be filled in."""
    kind = shape(like, choices)
    if kind == "set":
        return _read_set(parts)
    parts = {k: v.strip() for k, v in parts.items()}
    if kind == "choice":
        return parse_entry(parts[""], like, choices)
    if kind == "number":
        return _number_box(parts[""])
    if kind == "point":
        if not (parts["x"] and parts["y"]):
            raise EntryParseError("fill in both coordinates")
        return (_number_box(parts["x"]), _number_box(parts["y"]))
    raise EntryParseError(f"no reader for a {kind} box")


def apply_action(
    action: str, typed: dict[str, str], set_boxes: set[str]
) -> dict[str, str]:
    """``typed`` after a page action: ``add:NAME:KIND`` puts an empty piece at the
    end of set box NAME, ``remove:NAME:I`` takes piece I out (the rest renumbered
    from 0)."""
    verb, _, rest = action.partition(":")
    name, _, arg = rest.partition(":")
    if name not in set_boxes:
        raise EntryActionError(f"{action!r} names no set box on this page")
    prefix = f"{name}."
    mine = {k: v for k, v in typed.items() if k.startswith(prefix) and k != prefix}
    others = {k: v for k, v in typed.items() if k not in mine}
    found: dict[int, dict[str, str]] = {}
    keep = {}
    for key, text in mine.items():
        m = _PIECE_KEY.fullmatch(key[len(prefix) :])
        if m:
            found.setdefault(int(m[1]), {})[m[2]] = text
        else:
            keep[key] = text  # "none"
    order = sorted(found)
    if verb == "add" and arg in PIECES:
        if len(order) >= _MAX_PIECES:
            raise EntryActionError(f"at most {_MAX_PIECES} pieces")
        new = [found[i] for i in order] + [{"kind": arg}]
    elif verb == "remove" and arg.isdigit() and int(arg) in found:
        new = [found[i] for i in order if i != int(arg)]
    else:
        raise EntryActionError(f"{action!r} is not an action on {name!r}")
    for i, piece in enumerate(new):
        keep.update({f"{prefix}{i}.{k}": v for k, v in piece.items()})
    return {**others, **keep}


def parse_entry(text: str, like: Any, choices: dict[str, str] | None = None) -> Any:
    """``text`` read as a value of the same shape as ``like`` (the model's value
    for that box): a number, a point, an interval, or a choice's key."""
    if choices is not None:
        if text not in choices:
            raise EntryParseError(f"{text!r} is not one of the choices")
        return text
    if isinstance(like, sympy.Interval):
        m = _INTERVAL.fullmatch(text)
        if not m:
            raise EntryParseError(f"{text!r} is not an interval like [-2; 3)")
        lo, hi = _number(m[2]), _number(m[3])
        return sympy.Interval(lo, hi, left_open=m[1] == "(", right_open=m[4] == ")")
    if isinstance(like, tuple):
        m = _POINT.fullmatch(text)
        if not m:
            raise EntryParseError(f"{text!r} is not a point like (3; -2)")
        return (_number(m[1]), _number(m[2]))
    if not _NUMBER.fullmatch(text):
        raise EntryParseError(f"{text!r} is not a number like -7, 5/3 or 2.5")
    return _number(text)


# ── the page ──────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Box:
    """One input on the page: the move result it asks for, what was typed, and how
    it fared."""

    name: str
    label: str
    shape: str  # see ``shape``
    typed: dict[str, str]  # part → text, as in ``PARTS``
    verdict: Verdict | None  # None until something is checked
    problem: str = ""  # why what was typed could not be read
    note: str = ""  # a set typed one way, written the usual way (not a mark)


def boxes(
    form: EntryForm,
    model: ProblemModel,
    typed: dict[str, str] | None,
    checking: bool = True,
) -> dict[str, list[Box]]:
    """The page's inputs, grouped by ask. With ``typed`` (form field → text, see
    ``field``) and ``checking``, each box is read and checked; a box left empty is
    missing, one that can't be read is reported and counted as missing. Without
    ``checking`` (a piece was just added or removed), boxes keep what was typed
    but carry no verdicts."""
    expected = model.results()
    shapes = {n: shape(v, form.choices.get(n)) for n, v in expected.items()}
    parts = {n: box_parts(n, s, typed) for n, s in shapes.items()}
    submitted: dict[str, Any] = {}
    problems: dict[str, str] = {}
    notes: dict[str, str] = {}
    checking = checking and typed is not None
    for name, texts in parts.items() if checking else ():
        try:
            if is_blank(shapes[name], texts):
                continue
            submitted[name] = read_parts(texts, expected[name], form.choices.get(name))
            if shapes[name] == "set":
                notes[name] = tidy_note(texts)
        except EntryParseError as e:
            problems[name] = str(e)
    verdicts = (
        {v.name: v for v in check(model, form.ops, submitted)} if checking else {}
    )
    out: dict[str, list[Box]] = {}
    for ask in model.asks:
        out[ask.key] = [
            Box(
                name,
                form.labels[(move.op, name)],
                shapes[name],
                parts[name],
                verdicts.get(name),
                problems.get(name, ""),
                notes.get(name, ""),
            )
            for move in ask.moves
            for name in move.results
        ]
    return out


_ENTRY_CSS = """
.entry .part { margin: 6mm 0; }
.entry .box {
  display: grid; grid-template-columns: 70mm 60mm auto;
  gap: 1mm 3mm; align-items: center; margin: 2mm 0 2mm 6mm;
}
.entry .field { display: flex; align-items: center; gap: 1mm; }
.entry input, .entry select { font: inherit; padding: 1mm 2mm; }
.entry .field input { flex: 1; min-width: 0; }
.entry .field > select:only-child { flex: 1; }
.entry .v { font-size: 0.9em; white-space: nowrap; }
.entry .correct { color: #047857; }
.entry .follow_through { color: #1d4ed8; }
.entry .wrong { color: #b91c1c; }
.entry .missing { color: #6b7280; }
.entry .why { grid-column: 2 / 4; color: #b91c1c; font-size: 0.85em; }
.entry button { font: inherit; padding: 1.5mm 5mm; margin-top: 4mm; }
.entry .tally { margin-top: 4mm; }
.entry .layers { font-size: 0.9em; margin: 2mm 0; }
.entry .layers label { margin-right: 4mm; white-space: nowrap; }
.entry .set { display: flex; flex-direction: column; gap: 1mm; flex: 1; min-width: 0; }
.entry .piece { display: flex; align-items: center; gap: 1mm; }
.entry .piece input { flex: 1; min-width: 0; width: 0; }
.entry .union { text-align: center; color: #6b7280; }
.entry .set button { margin: 0; padding: 0.5mm 2mm; font-size: 0.9em; }
.entry .adds { display: flex; flex-wrap: wrap; gap: 1mm 2mm; align-items: center; }
.entry .adds label { font-size: 0.9em; white-space: nowrap; }
.entry .default { position: absolute; left: -9999px; }
.entry .pieces { display: flex; flex-direction: column; gap: 1mm; }
.entry .pieces:empty { display: none; }
.entry .said { font-size: 0.9em; color: #374151; }
.entry .note { grid-column: 2 / 4; color: #4b5563; font-size: 0.85em; }
.entry .box.is-set { grid-template-columns: 70mm 82mm auto; }
.entry .set button.inf { display: none; padding: 0.5mm 1mm; }
.js .entry .set button.inf { display: inline; }
"""

# Adds and removes set pieces in place, renumbering the rest the way
# ``apply_action`` does, and keeps the "Your answer" line in step with what is
# typed (the same words as ``set_text``). Without it, the buttons post the form.
_SET_JS = """
<script>
(function () {
  function said(set) {
    if (set.querySelector('input[name$=".none"]').checked) return 'no values';
    var out = [];
    set.querySelectorAll('.pieces > .piece').forEach(function (p) {
      function v(part) {
        var el = p.querySelector('[name$=".' + part + '"]');
        return el.value.trim();
      }
      if (v('kind') === 'value') { out.push('{' + (v('v') || '…') + '}'); return; }
      out.push((v('left') || '?') + (v('lo') || '…') + '; ' + (v('hi') || '…') +
               (v('right') || '?'));
    });
    return out.join(' ∪ ') || 'nothing yet';
  }
  function redo(set) {
    var name = set.getAttribute('data-set'), list = set.querySelector('.pieces');
    list.querySelectorAll('.union').forEach(function (u) { u.remove(); });
    var ps = list.querySelectorAll(':scope > .piece');
    ps.forEach(function (p, i) {
      if (i) {
        var u = document.createElement('span');
        u.className = 'union'; u.textContent = '∪';
        list.insertBefore(u, p);
      }
      p.querySelectorAll('[name]').forEach(function (el) {
        if (el.name === 'action') {
          el.value = 'remove:' + name + ':' + i;
          el.setAttribute('aria-label', 'remove piece ' + (i + 1));
          return;
        }
        el.name = name + '.' + i + '.' + el.name.split('.').pop();
        if (el.type !== 'hidden') el.id = el.name;
      });
    });
    var full = ps.length >= +set.getAttribute('data-max');
    set.querySelectorAll('.adds button').forEach(function (b) { b.disabled = full; });
    set.querySelector('.said span').textContent = said(set);
  }
  document.body.classList.add('js');
  document.querySelectorAll('.entry .set').forEach(function (set) {
    set.addEventListener('click', function (e) {
      var inf = e.target.closest('button.inf');
      if (inf) {
        var box = inf.previousElementSibling;
        box.value = inf.getAttribute('data-inf');
        redo(set);
        box.focus();
        return;
      }
      var b = e.target.closest('button[name="action"]');
      if (!b) return;
      e.preventDefault();
      var verb = b.value.split(':')[0], list = set.querySelector('.pieces');
      if (verb === 'add') {
        var kind = b.value.split(':').pop();
        var t = set.querySelector('template[data-kind="' + kind + '"]');
        var p = t.content.firstElementChild.cloneNode(true);
        list.appendChild(p);
        redo(set);
        p.querySelector('select, input:not([type="hidden"])').focus();
      } else {
        b.closest('.piece').remove();
        redo(set);
        set.querySelector('.adds button').focus();
      }
    });
    set.addEventListener('input', function () { redo(set); });
    set.addEventListener('change', function () { redo(set); });
  });
})();
</script>
"""


def _layer_css(layers: dict[str, str]) -> str:
    """Hide a diagram layer while its box is unticked (CSS only, no script)."""
    return "".join(
        f'.entry:has(#show-{g}:not(:checked)) [data-group="{g}"] {{ display: none; }}\n'
        for g in layers
    )


def _layers_html(layers: dict[str, str], typed: dict[str, str] | None) -> str:
    """A tick box per layer, all ticked at first. They post with the answers, so
    what was hidden stays hidden after Check."""
    boxes = [
        f'<label><input type="checkbox" id="show-{g}" name="show.{g}" value="1"'
        f"{'' if typed is not None and f'show.{g}' not in typed else ' checked'}>"
        f" {html.escape(w)}</label>"
        for g, w in layers.items()
    ]
    return f'<p class="layers">Show: {"".join(boxes)}</p>'


_VERDICT_WORDS = {
    "correct": "✓ correct",
    "follow_through": "✓ follows from your earlier answer",
    "wrong": "✗ not yet",
    "missing": "· not answered",
}


def _select(name: str, typed: str, options: dict[str, str], aria: str = "") -> str:
    opts = [
        f'<option value="{html.escape(k)}"'
        f"{' selected' if k == typed else ''}>{html.escape(w)}</option>"
        for k, w in options.items()
    ]
    label = f' aria-label="{aria}"' if aria else ""
    return f'<select id="{name}" name="{name}"{label}>{"".join(opts)}</select>'


def _input(name: str, typed: str, aria: str = "") -> str:
    label = f' aria-label="{aria}"' if aria else ""
    return (
        f'<input id="{name}" name="{name}" value="{html.escape(typed)}"{label} '
        'autocomplete="off">'
    )


def _interval_html(f: dict[str, str], t: dict[str, str]) -> str:
    left = _select(f["left"], t["left"], {"": "?", "[": "[", "(": "("}, "left")
    right = _select(f["right"], t["right"], {"": "?", "]": "]", ")": ")"}, "right")
    lo, hi = _input(f["lo"], t["lo"], "from"), _input(f["hi"], t["hi"], "to")
    neg, pos = _inf_button("-∞", "minus infinity"), _inf_button("∞", "infinity")
    return f"{left}{lo}{neg};{hi}{pos}{right}"


def _inf_button(value: str, aria: str) -> str:
    """Fills the box just before it with ``value``. Shown only with scripts on;
    typing ``inf`` works either way."""
    return (
        f'<button type="button" class="inf" data-inf="{value}"'
        f' aria-label="{aria}">{value.replace("-", "−")}</button>'
    )


def _piece_html(name: str, i: int | str, kind: str, t: dict[str, str]) -> str:
    """One piece of set box ``name`` (escaped) at position ``i``, with its remove
    button."""
    f = {p: f"{name}.{i}.{p}" for p in PIECES[kind]}
    body = (
        _interval_html(f, t)
        if kind == "interval"
        else f"{{{_input(f['v'], t['v'], 'value')}}}"
    )
    n = i + 1 if isinstance(i, int) else i
    return (
        f'<span class="piece">'
        f'<input type="hidden" name="{name}.{i}.kind" value="{kind}">{body}'
        f'<button type="submit" name="action" value="remove:{name}:{i}"'
        f' aria-label="remove piece {n}">×</button></span>'
    )


def _set_html(box: Box) -> str:
    """A set box: its pieces so far (each with a remove button), joined by ∪, the
    answer as one line, then a button per kind of piece and a "no values" tick box.
    The buttons post the form; with scripts on, ``_SET_JS`` does the same in place
    from the blank pieces in the ``<template>``s."""
    name = html.escape(box.name)
    rows = []
    for i, (kind, t) in enumerate(pieces(box.typed)):
        if rows:
            rows.append('<span class="union">∪</span>')
        rows.append(_piece_html(name, i, kind, t))
    adds = "".join(
        f'<button type="submit" name="action" value="add:{name}:{k}">{w}</button>'
        for k, w in _PIECE_WORDS.items()
    )
    none = " checked" if box.typed.get("none") == "1" else ""
    adds += (
        f'<label><input type="checkbox" name="{name}.none" value="1"{none}>'
        " no values</label>"
    )
    blanks = "".join(
        f'<template data-kind="{k}">'
        f"{_piece_html(name, 'N', k, dict.fromkeys(PIECES[k], ''))}</template>"
        for k in PIECES
    )
    said = html.escape(set_text(box.typed))
    return (
        f'<span class="set" data-set="{name}" data-max="{_MAX_PIECES}">'
        f'<span class="pieces">{"".join(rows)}</span>'
        f'<output class="said">Your answer: <span>{said}</span></output>'
        f'<span class="adds">{adds}</span>{blanks}</span>'
    )


def _field_html(box: Box, choices: dict[str, str] | None) -> str:
    """A box's inputs, with the notation printed around them."""
    if box.shape == "set":
        return _set_html(box)
    f = {p: html.escape(field(box.name, p)) for p in PARTS[box.shape]}
    t = box.typed
    if box.shape == "choice":
        return _select(f[""], t[""], {"": "choose…", **(choices or {})})
    if box.shape == "point":
        x, y = _input(f["x"], t["x"], "x"), _input(f["y"], t["y"], "y")
        return f"({x};{y})"
    return _input(f[""], t[""])


def _box_html(box: Box, choices: dict[str, str] | None) -> str:
    first = (
        "" if box.shape == "set" else html.escape(field(box.name, PARTS[box.shape][0]))
    )
    target = f' for="{first}"' if first else ""
    status = ""
    if box.verdict is not None:
        s = box.verdict.status
        status = f'<span class="v {s}">{_VERDICT_WORDS[s]}</span>'
    why = f'<span class="why">{html.escape(box.problem)}</span>' if box.problem else ""
    if box.note:
        why += f'<span class="note">{html.escape(box.note)}</span>'
    return (
        f'<div class="box is-{box.shape}"><label{target}>{box.label}</label>'
        f'<span class="field">{_field_html(box, choices)}</span>'
        f"<span>{status}</span>{why}</div>"
    )


def render_entry_html(problem_id: str, seed: int, typed: dict[str, str] | None) -> str:
    """The entry page for one seed of ``problem_id``: the stem as the paper prints
    it, then each part's question and a box per move result; with ``typed``, each
    box carries its verdict."""
    if problem_id not in FORMS:
        raise NoEntryForm(problem_id)
    form = FORMS[problem_id]
    params = variant(problem_id, seed).params
    card: ProblemCard = PROBLEMS[problem_id].template(params, detail="full")
    model = form.model(params)
    action = (typed or {}).get("action")
    if action is not None:  # a piece added or removed: redraw, don't check
        sets = {n for n, v in model.results().items() if shape(v) == "set"}
        typed = apply_action(action, typed, sets)
    by_ask = boxes(form, model, typed, checking=action is None)
    parts = {sp.part: sp for sp in card.subparts or []}
    sections = []
    for ask in model.asks:
        sp = parts[ask.key]
        rows = "".join(_box_html(b, form.choices.get(b.name)) for b in by_ask[ask.key])
        sections.append(
            f'<div class="part"><p><b>{sp.suffix}</b> {sp.instruction}</p>{rows}</div>'
        )
    tally = ""
    if typed and action is None:
        verdicts = [b.verdict for bs in by_ask.values() for b in bs if b.verdict]
        good = sum(v.status in ("correct", "follow_through") for v in verdicts)
        tally = f'<p class="tally">{good} of {len(verdicts)} steps right.</p>'
    body = (
        '<div class="doc entry">'
        f"<h1>Step by step</h1><p>Seed {seed}. {card.instruction}</p>"
        f"<p>$${card.display_math}$$</p>"
        # Enter in a box presses a form's first submit button: make that Check,
        # not an add or remove button further down
        '<form method="post"><button type="submit" class="default" tabindex="-1"'
        ' aria-hidden="true">Check</button>'
        f"{_layers_html(form.layers, typed)}"
        f"{form.diagram(model, True)}{''.join(sections)}"
        f'<button type="submit">Check</button>{tally}</form></div>'
    )
    css = _ENTRY_CSS + _layer_css(form.layers)
    return _html_document("Step by step", body, script=_SET_JS, extra_css=css)
