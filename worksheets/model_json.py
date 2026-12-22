"""
A drawn problem's model as JSON: the givens, then each ask's moves (op, inputs,
results). Served at ``GET /api/models/{problem_id}?seed=``.

The address is the one ``/api/grade`` uses: the engine's draw at ``seed``, refused
if the type's own scope check refuses it (``SeedOutOfScopeError``). The model is
the problem as data (``problem_instantiation_tool.model``); this module only writes
it out.

Every value is an object with a ``kind``:

- ``number``, ``expression`` and ``set`` carry ``latex``, ``text`` and ``symbols``.
  ``text`` is SymPy's own notation, which ``sympy.parse_expr`` reads back:
  ``x**2 - 3*x``, ``sqrt(2)/2``, ``Interval.open(-3, -1)``, ``Union(...)``,
  ``FiniteSet(90, 270)``; a number or polynomial in it is also what ``/api/grade``
  reads. ``symbols`` names its unknowns: declare them when parsing
  (``local_dict``), since SymPy reads some names as its own (``S``, ``beta``,
  ``E``). A decimal is written as Python writes a float, so it reads back
  exactly.
- ``label`` (a name the model uses as a value: a relation such as ``ge``, a case
  such as ``larger``) and ``truth`` carry ``value``; ``blank`` is a cell with no
  value.
- ``tuple`` and ``list`` carry ``items``; ``record`` carries ``fields``.

A move's input either names a value (``{"ref": "a"}``, or ``{"refs": [...]}`` for
several), meaning a given or an earlier result by that name, or brings a value of
its own (``{"value": ...}``). Its ``op`` is the op's id in ``GET /api/ops``. A value
of a type not listed here raises ``ModelJsonError``: a new type is added here on
purpose, not passed through as whatever ``str`` makes of it.
"""

from __future__ import annotations

from typing import Any

import sympy
from sympy.printing.str import StrPrinter

from content.model_catalogue import family
from content.op_catalogue import op_ids
from content.scope_predicates import PREDICATES
from problem_instantiation_tool.exceptions import ProblemEngineError
from problem_instantiation_tool.model import Ask, Move, OpError, ProblemModel
from worksheets.grading import GradeRequestError, SeedOutOfScopeError
from worksheets.variants import _engine


class ModelJsonError(ProblemEngineError):
    """A model holds a value of a type this module does not know how to write."""


class _Text(StrPrinter):
    """SymPy's string form, with a finite set written as a call (``{1, 2}`` would
    read back as a Python set) and a decimal as Python writes a float."""

    def _print_FiniteSet(self, s: sympy.FiniteSet) -> str:
        return f"FiniteSet({', '.join(self._print(a) for a in s.args)})"

    def _print_Float(self, f: sympy.Float) -> str:
        return repr(float(f))  # a model's decimals are machine floats

    def _print_Interval(self, i: sympy.Interval) -> str:
        # SymPy's own writes the ends with str(), past _print_Float
        a, b, left_open, right_open = i.args
        how = {(0, 0): "", (1, 1): ".open", (1, 0): ".Lopen", (0, 1): ".Ropen"}
        m = how[bool(left_open), bool(right_open)]
        return f"Interval{m}({self._print(a)}, {self._print(b)})"


_TEXT = _Text()


def _maths(kind: str, v: Any) -> dict:
    symbols = getattr(sympy.sympify(v), "free_symbols", set())
    return {
        "kind": kind,
        "latex": sympy.latex(v, full_prec=False),
        "text": _TEXT.doprint(v),
        "symbols": sorted(str(x) for x in symbols),
    }


def value_json(v: Any) -> dict:
    """One model value as JSON (the kinds are in the module docstring)."""
    if v is None:
        return {"kind": "blank"}
    if isinstance(v, bool):  # before int: a bool is an int
        return {"kind": "truth", "value": v}
    if isinstance(v, str):
        return {"kind": "label", "value": v}
    if isinstance(v, (int, float)):
        return _maths("number", v)
    if isinstance(v, frozenset):
        return _maths("set", sympy.FiniteSet(*v))
    if isinstance(v, sympy.Set):
        return _maths("set", v)
    if isinstance(v, sympy.Expr):
        return _maths("number" if v.is_number else "expression", v)
    if isinstance(v, tuple):
        return {"kind": "tuple", "items": [value_json(x) for x in v]}
    if isinstance(v, list):
        return {"kind": "list", "items": [value_json(x) for x in v]}
    if isinstance(v, dict):
        return {"kind": "record", "fields": {k: value_json(x) for k, x in v.items()}}
    raise ModelJsonError(f"no JSON form for a {type(v).__name__}: {v!r}")


def _input_json(v: Any) -> dict:
    if isinstance(v, str):
        return {"ref": v}
    if isinstance(v, tuple) and v and all(isinstance(x, str) for x in v):
        return {"refs": list(v)}
    return {"value": value_json(v)}


def _move_json(move: Move, ops: dict) -> dict:
    if move.op not in ops:
        raise OpError(f"no op {move.op!r} in the catalogue")
    return {
        "op": op_ids()[id(ops[move.op])],
        "inputs": {k: _input_json(v) for k, v in move.inputs.items()},
        "results": {k: value_json(v) for k, v in move.results.items()},
    }


def _ask_json(ask: Ask, ops: dict) -> dict:
    return {
        "key": ask.key,
        "givens": {k: value_json(v) for k, v in ask.givens.items()},
        "moves": [_move_json(m, ops) for m in ask.moves],
        "answers": list(ask.answers),
    }


def model_json(model: ProblemModel, ops: dict) -> dict:
    """``model`` as JSON, its moves' ops named by their ``/api/ops`` ids."""
    return {
        "givens": {k: value_json(v) for k, v in model.givens.items()},
        "asks": [_ask_json(a, ops) for a in model.asks],
    }


def drawn_model(problem_id: str, seed: int) -> dict:
    """The model of ``problem_id`` at ``seed`` as JSON. Raises
    ``ProblemNotFoundError`` for an unknown type, ``NoModelError`` for a type with
    no model, ``GradeRequestError`` for a seed below 1 and ``SeedOutOfScopeError``
    for a seed that serves no variant."""
    if seed < 1:
        raise GradeRequestError("seeds start at 1")
    instance = _engine().instantiate(problem_id, seed=seed)
    f = family(problem_id)
    predicate = PREDICATES.get(problem_id)
    if predicate is not None and (reasons := predicate(instance)):
        raise SeedOutOfScopeError(f"{problem_id} seed {seed}: {'; '.join(reasons)}")
    model = f.model(instance.params)
    return {"problem_id": problem_id, "seed": seed, **model_json(model, f.ops)}
