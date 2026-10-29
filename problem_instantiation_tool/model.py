"""
The problem model: what a drawn problem *is*, apart from how it is shown.

A template today writes the question, its LaTeX and its memo straight out as
strings, so the method exists only as prose. A ``ProblemModel`` holds the same
instance as data: the givens the student is shown, and for each ask the method as a
list of ``Move`` (a named operation, the values it reads, the values it yields).
Representations read the model: the exam-paper card first, later an interactive
figure or step-by-step answer entry. Nothing here holds text or LaTeX; the names of
operations and relations are identifiers a representation maps to words.

Values are ints, SymPy objects or tuples of them. A move's ``results`` are named, and
an ask's ``answers`` name the results that are graded: they are the ``param_key`` of
the problem's verifier steps tagged with the ask's key.

Pilot: ``hyperbola_properties`` (docs: the problem-representation split).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

import sympy

from problem_instantiation_tool.exceptions import ProblemEngineError


class ModelLookupError(ProblemEngineError):
    """A representation asked a model for an ask or a value it does not hold: an
    ask key no ask carries, a name no given or move result defines, or a name two
    moves both define (so which one is meant would be a guess)."""


@dataclass(frozen=True)
class Move:
    """One step of the method: the operation ``op``, the values it reads and the
    values it yields. A string input names a given, a named point or an earlier
    result (a tuple of strings names several); any other input is a value the move
    brings in itself (``x = 0`` for a y-intercept)."""

    op: str
    inputs: dict[str, Any] = field(default_factory=dict)
    results: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Ask:
    """One thing asked of the student. ``key`` is the part tag its verifier steps
    carry; ``givens`` are what this ask adds to the shared givens (the relation in
    "f(x) ≤ 0", the function h); ``answers`` name the graded results."""

    key: str
    moves: tuple[Move, ...]
    answers: tuple[str, ...]
    givens: dict[str, Any] = field(default_factory=dict)

    def result(self, name: str) -> Any:
        """The value one of this ask's moves yields as ``name``."""
        found = [m.results[name] for m in self.moves if name in m.results]
        if len(found) != 1:
            raise ModelLookupError(
                f"ask {self.key!r}: {len(found)} moves yield {name!r}, expected one"
            )
        return found[0]


@dataclass(frozen=True)
class ProblemModel:
    """A drawn instance as data: the shared ``givens`` and the ``asks`` in the
    order the problem asks them."""

    problem_id: str
    givens: dict[str, Any]
    asks: tuple[Ask, ...]

    def ask(self, key: str) -> Ask:
        for a in self.asks:
            if a.key == key:
                return a
        raise ModelLookupError(
            f"{self.problem_id}: no ask {key!r} (asks: {[a.key for a in self.asks]})"
        )

    def answers(self) -> dict[str, Any]:
        """Every graded value, by name, across the asks."""
        return {n: a.result(n) for a in self.asks for n in a.answers}

    def results(self) -> dict[str, Any]:
        """Every move's results, by name, across the asks."""
        return {n: v for a in self.asks for m in a.moves for n, v in m.results.items()}


# An op computes a move's results from its resolved inputs: called with the move's
# inputs as keyword arguments, it returns one value per result, in the order the
# move names them.
Op = Callable[..., tuple]


class OpError(ProblemEngineError):
    """A move names an op its problem's catalogue lacks, or an op returned a
    different number of values than the move has results."""


def _resolve(value: Any, env: dict[str, Any]) -> Any:
    if isinstance(value, str):
        if value not in env:
            raise ModelLookupError(f"no value named {value!r} yet")
        return env[value]
    if isinstance(value, tuple) and all(isinstance(v, str) for v in value):
        return tuple(_resolve(v, env) for v in value)
    return value


def _run(move: Move, ops: dict[str, Op], env: dict[str, Any]) -> dict[str, Any]:
    if move.op not in ops:
        raise OpError(f"no op {move.op!r} in the catalogue")
    out = ops[move.op](**{k: _resolve(v, env) for k, v in move.inputs.items()})
    if len(out) != len(move.results):
        raise OpError(
            f"op {move.op!r} gave {len(out)} values for results {list(move.results)}"
        )
    return dict(zip(move.results, out))


def _givens(model: ProblemModel) -> dict[str, Any]:
    env = dict(model.givens)
    for a in model.asks:
        env.update(a.givens)
    return env


def replay(model: ProblemModel, ops: dict[str, Op]) -> dict[str, Any]:
    """Every move's results as its op computes them from the givens, in order. A
    problem whose replay disagrees with its stored results has an op and a
    generator that disagree about the maths."""
    env = _givens(model)
    out: dict[str, Any] = {}
    for a in model.asks:
        for m in a.moves:
            got = _run(m, ops, env)
            env.update(got)
            out.update(got)
    return out


def same(a: Any, b: Any) -> bool:
    """Whether two model values are equal: tuples element-wise, sets and names
    as they are, numbers and expressions symbolically."""
    if isinstance(a, tuple) or isinstance(b, tuple):
        return (
            isinstance(a, tuple)
            and isinstance(b, tuple)
            and len(a) == len(b)
            and all(same(x, y) for x, y in zip(a, b))
        )
    if isinstance(a, (str, sympy.Set)) or isinstance(b, (str, sympy.Set)):
        return a == b
    return sympy.simplify(sympy.sympify(a) - sympy.sympify(b)) == 0
