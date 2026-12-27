"""
Scaffolded input: an item's answer typed into boxes with its form printed around
them, ``k(□x + □)(□x + □)`` or ``x₁ = □, x₂ = □``, where the bare item asks for the
whole line.

A scaffold is data for a page to draw, with no words, LaTeX or layout in it: a
``Part`` for each asked move, with its ``form`` and its ``Box``es, each box with a
``role`` in that form. The forms:

- ``product``: ``k( )( )``, or ``( )( )`` for a move with no constant among its
  results. Roles ``k``, then ``first.coefficient``, ``first.constant`` and the same
  for ``second``. The brackets are read as the set of the two linear factors, so
  either can come first, and one typed twice is a repeated factor.
- ``values``: two numbers in either order, read as a set. Roles ``first``,
  ``second``. One box left blank says there is one value; the same number in both
  says so too.
- ``roots``: two numbers in either order that the model names smaller and larger.
  Same roles; the typed numbers are put in order, so x₁ need not be the smaller.
- ``quadratic``: □x² + □x + □, one result. Roles ``square``, ``letter``,
  ``constant``. A term that isn't there is typed as 0.
- ``linear``: □x + □, one result, the same without the square.
- ``terms``: □x² + □x + □ for each result (the two sides of an equation), each held
  as its three coefficients. Roles as for ``quadratic``.
- ``pairs``: two points (□, □), read as a set, so either can come first; x and y
  can't be swapped. Roles ``first.x``, ``first.y`` and the same for ``second``. One
  point left wholly blank says there is one.
- ``coefficients``: one box per result, the roles saying where each stands:
  ``letter`` and ``constant`` in □x + □, ``square`` and ``letter`` in □x² + □x (with
  ``constant``, and ``cube`` before them, for a whole expansion), ``other_side`` in
  □x = □, ``index`` in □x^□. A term that isn't there is typed as 0.

Which form a step takes is written by hand per skill in ``FORMS``. A derivative's is
``BY_DEGREE``: ``quadratic`` for a cubic's, ``linear`` for a quadratic's, and no
form for one that is neither (6 − 1350/x²). The number of boxes is the form's, never
the draw's: a quadratic with one root still shows two boxes, since a single box
would give that away, and x² − 16 still shows three.

A blank box is never filled in by guessing: a blank coefficient is not read as 1,
nor a blank term as 0. A part left wholly blank is missing. One left half done
(``values`` apart, and a whole point of ``pairs``) is ``unread``, with why, and its
results count as missing.

The form is part of what a bare item tests, so a pass here is weaker evidence than a
pass without the boxes. ``Graded.scaffolded`` says so, and ``evidence.from_check``
takes it, so each record carries it. How much weaker is the reader's to decide.

Placement test, step 3 (board: placement-test.md).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import sympy

from content.model_catalogue import family
from placement.next_lines import NextLines, grade
from problem_instantiation_tool.exceptions import ProblemEngineError
from problem_instantiation_tool.model import Move, Op, Verdict
from srs.items import qualify
from worksheets.grading import UnreadableValueError, read_value
from worksheets.maths_reader import notation_for
from worksheets.syllabus import syllabus_of

PRODUCT, VALUES, ROOTS = "product", "values", "roots"
QUADRATIC, LINEAR, COEFFICIENTS = "quadratic", "linear", "coefficients"
TERMS, PAIRS = "terms", "pairs"
BY_DEGREE = "by_degree"  # in FORMS only: a Part's form is what it comes to

_TWO = ("first", "second")
_TERMS = {
    QUADRATIC: ("square", "letter", "constant"),
    LINEAR: ("letter", "constant"),
}
_OF_DEGREE = {2: QUADRATIC, 1: LINEAR}


class NoScaffoldError(ProblemEngineError):
    """An asked move whose skill has no form in ``FORMS``."""


class ScaffoldError(ProblemEngineError):
    """A scaffold and its item disagree: text for a box it doesn't have, or a move
    whose results don't fit the form its skill is given."""


@dataclass(frozen=True)
class Form:
    """How a skill's answer is laid out. ``roles`` are the ``coefficients`` form's,
    one per result in order; the other forms' roles are fixed."""

    kind: str
    roles: tuple[str, ...] = ()


_PRODUCT, _VALUES, _ROOTS = Form(PRODUCT), Form(VALUES), Form(ROOTS)
_QUADRATIC = Form(QUADRATIC)

# skill (srs.items.qualify) -> form. Steps that content.graph.skills leaves UNPLACED
# are here too: a run of moves k..m can include them.
FORMS: dict[str, Form] = {
    # k( )( ), or ( )( )
    "factorising.monic_trinomial": _PRODUCT,
    "factorising.scaled_trinomial": _PRODUCT,
    "factorising.common_factor": _PRODUCT,
    "factorising.difference_of_squares": _PRODUCT,
    "factorising.trinomial": _PRODUCT,
    "factorising.brackets": _PRODUCT,
    "quadratics.factorised": _PRODUCT,
    # two numbers, held as a set
    "zero_product.each_zero": _VALUES,
    "factorising.m_and_n": _VALUES,
    "quadratics.critical_values": _VALUES,
    "quadratics.roots": _VALUES,
    "quadratics.survivors": _VALUES,
    "simultaneous.roots": _VALUES,
    "exponents.u_roots": _VALUES,
    "exponents.positive_only": _VALUES,
    "exponents.equate_each": _VALUES,
    # two numbers, held as the smaller and the larger
    "quadratics.formula_roots": _ROOTS,
    # □x² + □x + □
    "quadratics.standard_form": _QUADRATIC,
    "simultaneous.one_side": _QUADRATIC,
    "exponents.in_u": _QUADRATIC,
    "sequences.quad_general_term": _QUADRATIC,
    # □x² + □x + □ on each side
    "simultaneous.expanded": Form(TERMS),
    "simultaneous.expanded_sides": Form(TERMS),
    # (□, □) and (□, □)
    "simultaneous.pairs": Form(PAIRS),
    "cubic.points_on": Form(PAIRS),
    # □x² + □x + □ or □x + □
    "cubic.derivative": Form(BY_DEGREE),
    # a whole expansion, each coefficient a result of its own
    "parabola.expand_factored": Form(COEFFICIENTS, ("square", "letter", "constant")),
    "parabola.expand_vertex_form": Form(COEFFICIENTS, ("square", "letter", "constant")),
    "cubic.expand": Form(COEFFICIENTS, ("cube", "square", "letter", "constant")),
    # a pair of coefficients
    "linear.expand": Form(COEFFICIENTS, ("letter", "constant")),
    "linear.gather": Form(COEFFICIENTS, ("letter", "other_side")),
    "linear.cancel_squares": Form(COEFFICIENTS, ("letter", "other_side")),
    "linear.expand_quadratic": Form(COEFFICIENTS, ("square", "letter")),
    "exponents.monomial_power": Form(COEFFICIENTS, ("letter", "index")),
    "exponents.monomial_product": Form(COEFFICIENTS, ("letter", "index")),
}


@dataclass(frozen=True)
class Box:
    """One thing to type. ``key`` names it in the item (``factors.first.constant``),
    ``role`` in its part. ``takes`` is ``"number"``, or ``"expression"`` where the
    answer has a letter in it (bq in (a − c)x = bq)."""

    key: str
    role: str
    takes: str


@dataclass(frozen=True)
class Part:
    """One asked move's boxes. ``results`` are the names ``grade`` takes, in the
    move's order; ``letter`` is the unknown printed in a ``product``'s brackets, a
    ``quadratic``, a ``linear`` or ``terms``."""

    form: str
    results: tuple[str, ...]
    boxes: tuple[Box, ...]
    letter: sympy.Symbol | None = None


@dataclass(frozen=True)
class Scaffold:
    """An item with its boxes, a part per asked move in the method's order."""

    item: NextLines
    parts: tuple[Part, ...]

    def boxes(self) -> tuple[Box, ...]:
        return tuple(b for p in self.parts for b in p.boxes)


@dataclass(frozen=True)
class Reading:
    """What was typed, as values: ``values`` is what ``grade`` takes, ``unread``
    says why a box (by key) gave nothing, and ``blank`` lists the boxes left empty,
    so a page can ask about a second root before it marks."""

    values: dict[str, Any]
    unread: dict[str, str]
    blank: tuple[str, ...]


@dataclass(frozen=True)
class Graded:
    """A scaffolded answer's verdicts, with how it was read. ``scaffolded`` is
    ``evidence.from_check``'s argument of that name."""

    verdicts: list[Verdict]
    reading: Reading
    scaffolded: bool = True


def _forms(item: NextLines) -> list[Form | None]:
    pid = item.model.problem_id
    skills = qualify(family(pid).ops, pid)
    return [_form(skills[mv.op], mv) for mv in item.asked]


def _form(skill: str, move: Move) -> Form | None:
    form = FORMS.get(skill)
    if form is None or form.kind != BY_DEGREE:
        return form
    (value,) = move.results.values()
    letter = _letter(move, value)
    if not value.is_polynomial(letter):
        return None
    kind = _OF_DEGREE.get(sympy.degree(value, letter))
    return None if kind is None else Form(kind)


def has_scaffold(item: NextLines) -> bool:
    """Whether every asked move has a form, so ``scaffold`` will take the item."""
    return None not in _forms(item)


def scaffold(item: NextLines) -> Scaffold:
    """The item's boxes. Raises ``NoScaffoldError`` when an asked move has no form:
    ask that item bare."""
    forms = _forms(item)
    bare = [mv.op for mv, form in zip(item.asked, forms) if form is None]
    if bare:
        raise NoScaffoldError(
            f"{item.model.problem_id}/{item.ask}: no form for {bare} "
            "(placement.scaffolds.FORMS)"
        )
    return Scaffold(item, tuple(_part(item, mv, f) for mv, f in zip(item.asked, forms)))


def _part(item: NextLines, move: Move, form: Form) -> Part:
    names = tuple(move.results)
    if form.kind == PRODUCT and len(names) in (1, 2):
        *constant, factors = names
        boxes = [Box(k, "k", "number") for k in constant]
        boxes += [
            Box(f"{factors}.{b}.{part}", f"{b}.{part}", "number")
            for b in _TWO
            for part in ("coefficient", "constant")
        ]
        letter = _letter(move, *move.results[factors])
        return Part(PRODUCT, names, tuple(boxes), letter)
    if form.kind == VALUES and len(names) == 1:
        boxes = [Box(f"{names[0]}.{which}", which, "number") for which in _TWO]
        return Part(VALUES, names, tuple(boxes))
    if form.kind == ROOTS and len(names) == 2:
        stem = "+".join(names)
        boxes = [Box(f"{stem}.{which}", which, "number") for which in _TWO]
        return Part(ROOTS, names, tuple(boxes))
    if form.kind in _TERMS and len(names) == 1:
        terms = _TERMS[form.kind]
        boxes = [Box(f"{names[0]}.{term}", term, "number") for term in terms]
        letter = _letter(move, move.results[names[0]])
        return Part(form.kind, names, tuple(boxes), letter)
    if form.kind == TERMS and all(len(v) == 3 for v in move.results.values()):
        boxes = [
            Box(f"{name}.{term}", term, "number")
            for name in names
            for term in _TERMS[QUADRATIC]
        ]
        return Part(TERMS, names, tuple(boxes), _letter(move, *_read_by(item, move)))
    if form.kind == PAIRS and len(names) == 1:
        boxes = [
            Box(f"{names[0]}.{which}.{c}", f"{which}.{c}", "number")
            for which in _TWO
            for c in ("x", "y")
        ]
        return Part(PAIRS, names, tuple(boxes))
    if form.kind == COEFFICIENTS and len(names) == len(form.roles):
        boxes = [
            Box(name, role, _takes(move.results[name]))
            for name, role in zip(names, form.roles)
        ]
        return Part(COEFFICIENTS, names, tuple(boxes))
    raise ScaffoldError(f"{move.op}: results {names} don't fit the form {form}")


def _read_by(item: NextLines, move: Move) -> list[sympy.Expr]:
    """The expressions the move works on: coefficients alone don't say of what."""
    env = {**item.givens, **item.shown, **item.expected()}
    named = [env.get(v) if isinstance(v, str) else v for v in move.inputs.values()]
    return [v for v in named if isinstance(v, sympy.Expr)]


def _letter(move: Move, *polys: sympy.Expr) -> sympy.Symbol:
    letters = set().union(*(p.free_symbols for p in polys))
    if len(letters) != 1:
        raise ScaffoldError(
            f"{move.op}: not in one letter: {sorted(map(str, letters))}"
        )
    return letters.pop()


def _takes(value: Any) -> str:
    return "number" if sympy.sympify(value).is_number else "expression"


def read(sc: Scaffold, typed: dict[str, str]) -> Reading:
    """The typed boxes (text by ``Box.key``; one left out is blank) as the values
    ``grade`` takes, each in the notation of the problem's syllabus. Raises
    ``ScaffoldError`` for a box the scaffold doesn't have, and lets
    ``ValueOverLimitError`` through, as the API's reader does."""
    keys = [b.key for b in sc.boxes()]
    if extra := set(typed) - set(keys):
        raise ScaffoldError(f"no boxes {sorted(extra)} (boxes: {keys})")
    texts = {k: typed.get(k, "").strip() for k in keys}
    decimal_comma = notation_for(syllabus_of(sc.item.model.problem_id)).decimal_comma
    got: dict[str, sympy.Expr] = {}
    unread: dict[str, str] = {}
    for box in sc.boxes():
        if not texts[box.key]:
            continue
        try:
            value = read_value(texts[box.key], decimal_comma=decimal_comma)
        except UnreadableValueError as e:
            unread[box.key] = str(e)
            continue
        if value.has(sympy.zoo, sympy.nan, sympy.oo):
            unread[box.key] = "divides by zero"
        elif box.takes == "number" and value.free_symbols:
            unread[box.key] = "want a number"
        else:
            got[box.key] = value
    blank = tuple(k for k in keys if not texts[k])
    values: dict[str, Any] = {}
    for part in sc.parts:
        values.update(_VALUE_OF[part.form](part, got, unread))
    return Reading(values, unread, blank)


def _all_of(boxes, got: dict, unread: dict) -> list | None:
    """The boxes' values, or None when any has none; a box left blank beside a typed
    one is noted in ``unread``."""
    empty = [b.key for b in boxes if b.key not in got and b.key not in unread]
    if 0 < len(empty) < len(boxes):
        unread.update(dict.fromkeys(empty, "left blank"))
    if any(b.key not in got for b in boxes):
        return None
    return [got[b.key] for b in boxes]


def _product(part: Part, got: dict, unread: dict) -> dict[str, Any]:
    *constant, factors = part.results
    out = {k: got[k] for k in constant if k in got}
    parts = _all_of([b for b in part.boxes if b.role != "k"], got, unread)
    if parts is not None:
        p, q, r, s = parts
        out[factors] = frozenset({p * part.letter + q, r * part.letter + s})
    return out


def _values(part: Part, got: dict, unread: dict) -> dict[str, Any]:
    keys = [b.key for b in part.boxes]
    if any(k in unread for k in keys) or not any(k in got for k in keys):
        return {}
    return {part.results[0]: frozenset(got[k] for k in keys if k in got)}


def _roots(part: Part, got: dict, unread: dict) -> dict[str, Any]:
    pair = _all_of(part.boxes, got, unread)
    if pair is None:
        return {}
    # a typed √(−5) has no place in the order: left as typed, and marked wrong
    if all(v.is_extended_real for v in pair):
        pair.sort(key=lambda v: v.evalf())
    return dict(zip(part.results, pair))


def _polynomial(part: Part, got: dict, unread: dict) -> dict[str, Any]:
    terms = _all_of(part.boxes, got, unread)
    if terms is None:
        return {}
    powers = range(len(terms) - 1, -1, -1)
    total = sum((c * part.letter**n for c, n in zip(terms, powers)), sympy.S.Zero)
    return {part.results[0]: total}


def _terms(part: Part, got: dict, unread: dict) -> dict[str, Any]:
    # each side is a result of its own, so one can be right with the other blank
    out = {}
    for i, name in enumerate(part.results):
        side = _all_of(part.boxes[3 * i : 3 * i + 3], got, unread)
        if side is not None:
            out[name] = tuple(side)
    return out


def _pairs(part: Part, got: dict, unread: dict) -> dict[str, Any]:
    points = [_all_of(part.boxes[i : i + 2], got, unread) for i in (0, 2)]
    if any(b.key in unread for b in part.boxes) or points == [None, None]:
        return {}
    return {part.results[0]: frozenset(tuple(p) for p in points if p is not None)}


def _coefficients(part: Part, got: dict, unread: dict) -> dict[str, Any]:
    # each box is a result of its own, so one can be right with the other blank
    return {b.key: got[b.key] for b in part.boxes if b.key in got}


_VALUE_OF = {
    PRODUCT: _product,
    VALUES: _values,
    ROOTS: _roots,
    QUADRATIC: _polynomial,
    LINEAR: _polynomial,
    TERMS: _terms,
    PAIRS: _pairs,
    COEFFICIENTS: _coefficients,
}


def grade_scaffold(sc: Scaffold, ops: dict[str, Op], typed: dict[str, str]) -> Graded:
    """``next_lines.grade`` on what the boxes say, marked as scaffolded."""
    reading = read(sc, typed)
    return Graded(grade(sc.item, ops, reading.values), reading)
