"""
A student's values for one drawn model, checked move by move with follow-through.
Served at ``POST /api/check/{problem_id}?seed=``.

This is the API's door into ``model.check``. ``check`` re-runs each move's op on
the student's own values, and an op may hand an input to SymPy, so outside text
never reaches it as text (``tests/test_check_door.py``). Each submitted value is
read by the shape of the model's value under the same name:

Text is read in the notation of the type's syllabus (``worksheets.syllabus``): the
NSC forms below, or Cambridge's, with a decimal point and ``(3, 4)``
(``worksheets.maths_reader``). The reply names the notation it read with.

- a number or expression: ``worksheets.grading.read_value``, under its ``LIMITS``
  (``2,5``, ``121°``, ``x = …``, ``√60``); where the model's value is a number, a
  value with a letter in it is unreadable, so no op meets a sort of value no draw
  gives it;
- a point (a tuple of numbers): ``(3 ; 4)``, or a JSON array of the same length;
  another tuple or a list: a JSON array of the same length, item by item; a
  record: a JSON object with the same keys;
- a set of values (``k = 2 or k = 6``): that, ``2 or 6``, ``2 ; 6``, or a JSON
  array in any order;
- a set of points: ``(−3 ; 109) and (3 ; −107)``;
- an interval or a union: ``x ∈ (−3 ; −1]``, ``−3 < x < −1``, ``x ≤ 180``, joined
  by ``or`` or ``∪``;
- a truth: a JSON boolean;
- a label (a name such as ``larger``, a class such as ``30 < x ≤ 40``, a time
  such as ``11:01``): a short string with no brackets, quotes, dots or ``=``, so
  that no parser could turn one into a call.

The text forms are read by ``worksheets.maths_reader``, which reads each number
in them through ``read_value``.

A value that cannot be read is ``unreadable`` and checked as if missing. A value
over a reader's limit refuses the request (``CheckRequestError``), as ``/grade``
does.
"""

from __future__ import annotations

import re
from typing import Any

import sympy

from content.model_catalogue import family
from content.op_catalogue import op_ids
from content.scope_predicates import PREDICATES
from problem_instantiation_tool.exceptions import ProblemEngineError
from problem_instantiation_tool.model import check
from worksheets.grading import (
    SeedOutOfScopeError,
    UnreadableValueError,
    ValueOverLimitError,
    read_value,
)
from worksheets.maths_reader import (
    Notation,
    notation_for,
    read_interval,
    read_point,
    read_points,
    read_solutions,
)
from worksheets.model_json import value_json
from worksheets.syllabus import syllabus_of
from worksheets.variants import _engine

MAX_ITEMS = 50  # in one submitted array or object; the largest model value has 21
MAX_LABEL_CHARS = 40
# a label is compared as a string, never parsed; still, no brackets, quotes, dots or
# "=", so nothing in one can make a call or an assignment if an op ever parsed it
_LABEL_CHARS = "A-Za-z0-9_ :;,<>≤≥+\\-/°%"
_LABEL = re.compile(r"[%s]{1,%d}" % (_LABEL_CHARS, MAX_LABEL_CHARS))


class CheckRequestError(ProblemEngineError):
    """A check request the API refuses: a seed below 1, values that are not an
    object, a name the model does not have, or a value over a reader's limit."""


class _Unreadable(Exception):
    """A submitted value this door cannot read as the model's kind of value."""


def _text(raw: Any, reader, *args) -> Any:
    try:
        return reader(raw, *args)
    except UnreadableValueError as e:
        raise _Unreadable(str(e)) from e


def _label_key(text: str) -> str:
    return re.sub(r"\s+", "", text).casefold()


def _is_number(v: Any) -> bool:
    if isinstance(v, bool):
        return False
    return isinstance(v, (int, float)) or (isinstance(v, sympy.Expr) and v.is_number)


def _is_point_set(v: Any) -> bool:
    """A set of points: a frozenset of tuples, or a SymPy set of them."""
    points = v.args if isinstance(v, sympy.FiniteSet) else v
    return (
        isinstance(v, frozenset | sympy.FiniteSet)
        and bool(points)
        and all(
            isinstance(p, tuple | sympy.Tuple) and all(map(_is_number, p))
            for p in points
        )
        and len({len(p) for p in points}) == 1
    )


def _read(raw: Any, like: Any, notation: Notation) -> Any:
    """``raw`` read as the same kind of value as the model's ``like``, text in
    ``notation``."""
    if isinstance(like, bool):
        if not isinstance(raw, bool):
            raise _Unreadable("want true or false")
        return raw
    if isinstance(like, str):
        if not isinstance(raw, str) or not _LABEL.fullmatch(raw):
            raise _Unreadable(
                f"want a label of at most {MAX_LABEL_CHARS}: letters, digits, spaces"
                " and _ : ; , < > ≤ ≥ + - / ° %"
            )
        # "30<x≤40" for "30 < x ≤ 40", "Larger" for "larger": the same label
        return like if _label_key(raw) == _label_key(like) else raw
    if isinstance(like, tuple) and isinstance(raw, str) and all(map(_is_number, like)):
        return _text(raw, read_point, len(like), notation)
    if (
        isinstance(like, frozenset)
        and isinstance(raw, str)
        and all(map(_is_number, like))
    ):
        values = _text(raw, read_solutions, notation)
        if any(v.free_symbols for v in values):
            raise _Unreadable("want numbers")
        return values
    if isinstance(raw, str) and _is_point_set(like):
        points = _text(raw, read_points, len(next(iter(like))), notation)
        if isinstance(like, frozenset):
            return frozenset(tuple(p) for p in points)
        return points
    if isinstance(like, (tuple, list, frozenset)):
        if not isinstance(raw, list) or len(raw) > MAX_ITEMS:
            raise _Unreadable(f"want an array of at most {MAX_ITEMS}")
        if isinstance(like, frozenset):
            if not like:
                raise _Unreadable("the empty set has no items to read")
            some = next(iter(like))
            return frozenset(_read(r, some, notation) for r in raw)
        if len(raw) != len(like):
            raise _Unreadable(f"want {len(like)} items")
        return type(like)(_read(r, x, notation) for r, x in zip(raw, like))
    if isinstance(like, dict):
        if not isinstance(raw, dict) or set(raw) != set(like):
            raise _Unreadable(f"want an object with {sorted(like)}")
        return {k: _read(raw[k], like[k], notation) for k in like}
    if isinstance(like, sympy.Set):
        if not isinstance(raw, str):
            raise _Unreadable("want an interval as text, such as x ∈ (−3 ; −1]")
        return _text(raw, read_interval, notation)
    if isinstance(like, (int, float, sympy.Expr)):
        if isinstance(raw, bool) or not isinstance(raw, (str, int, float)):
            raise _Unreadable("want a string or a number")
        try:
            value = read_value(raw, decimal_comma=notation.decimal_comma)
        except UnreadableValueError as e:
            raise _Unreadable(str(e)) from e
        if _is_number(like) and value.free_symbols:
            raise _Unreadable("want a number")
        return value
    raise _Unreadable(f"no reader for a {type(like).__name__}")


def checked(problem_id: str, seed: int, values: Any, *, reveal: bool = False) -> dict:
    """A verdict for every move result of ``problem_id`` at ``seed``, given the
    student's ``values`` by result name. Raises ``ProblemNotFoundError``,
    ``NoModelError``, ``SeedOutOfScopeError`` and ``CheckRequestError``."""
    if seed < 1:
        raise CheckRequestError("seeds start at 1")
    if not isinstance(values, dict):
        raise CheckRequestError("'values' is an object: result name to value")
    instance = _engine().instantiate(problem_id, seed=seed)
    f = family(problem_id)
    predicate = PREDICATES.get(problem_id)
    if predicate is not None and (reasons := predicate(instance)):
        raise SeedOutOfScopeError(f"{problem_id} seed {seed}: {'; '.join(reasons)}")
    model = f.model(instance.params)
    expected = model.results()
    notation = notation_for(syllabus_of(problem_id))
    if unknown := set(values) - set(expected):
        raise CheckRequestError(
            f"{problem_id} has no results named {sorted(unknown)[:10]}; "
            "GET /api/models/{problem_id} names them"
        )
    submitted, unreadable = {}, {}
    for name, raw in values.items():
        try:
            submitted[name] = _read(raw, expected[name], notation)
        except _Unreadable as e:
            unreadable[name] = str(e)
        except ValueOverLimitError as e:
            raise CheckRequestError(f"{name!r}: {e}") from e
    ids = op_ids()
    verdicts = []
    for v in check(model, f.ops, submitted):
        verdict = {
            "ask": v.ask,
            "op": ids[id(f.ops[v.op])],
            "name": v.name,
            "status": "unreadable" if v.name in unreadable else v.status,
        }
        if v.name in unreadable:
            verdict["why"] = unreadable[v.name]
        if reveal:
            verdict["expected"] = value_json(v.expected)
            verdict["followed"] = None if v.followed is None else value_json(v.followed)
        verdicts.append(verdict)
    return {
        "problem_id": problem_id,
        "seed": seed,
        "notation": notation.name,
        "verdicts": verdicts,
    }
