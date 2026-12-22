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

import logging
from dataclasses import dataclass, field
from typing import Any, Callable

import sympy

from problem_instantiation_tool.exceptions import ProblemEngineError

log = logging.getLogger(__name__)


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


def _inputs(move: Move, ops: dict[str, Op], env: dict[str, Any]) -> dict[str, Any]:
    if move.op not in ops:
        raise OpError(f"no op {move.op!r} in the catalogue")
    return {k: _resolve(v, env) for k, v in move.inputs.items()}


def _run(move: Move, ops: dict[str, Op], env: dict[str, Any]) -> dict[str, Any]:
    return _results(move, ops[move.op](**_inputs(move, ops, env)))


def _results(move: Move, out: tuple) -> dict[str, Any]:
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


def givens_of(model: ProblemModel) -> dict[str, Any]:
    """The values a student starts from: the shared givens and every ask's own."""
    return _givens(model)


def run_move(move: Move, ops: dict[str, Op], env: dict[str, Any]) -> dict[str, Any]:
    """One move's results as its op computes them from the values in ``env`` (a
    student's own, say), by result name. ``env`` is not changed."""
    return _run(move, ops, env)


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


@dataclass(frozen=True)
class Verdict:
    """How one submitted result fared. ``status`` is ``"correct"`` (equal to the
    model's value), ``"follow_through"`` (wrong, but what the move gives from the
    student's own earlier values: the NSC memos' "CA" mark), ``"wrong"``, or
    ``"missing"`` (not submitted)."""

    ask: str
    op: str
    name: str
    status: str
    expected: Any  # the model's value
    followed: Any  # the move's value from the student's values; None if it can't run


# what an op may raise when a student's earlier value makes it meaningless (a
# transformation it doesn't know, a comparison SymPy can't decide): no follow-through
_CANNOT_FOLLOW = (ValueError, TypeError, ZeroDivisionError)
# what an op raises when a student's value is of a sort it never meets in a draw (a
# fraction as a table key, a surd where it reads a Rational's numerator, a value
# Decimal can't round, a set left empty that it takes the other member of): no
# follow-through either, but logged by op and type, as it may also be a bug in the op
_REFUSED_ODD_VALUE = (
    KeyError,
    AttributeError,
    NotImplementedError,
    ArithmeticError,
    StopIteration,
)


def check(
    model: ProblemModel, ops: dict[str, Op], submitted: dict[str, Any]
) -> list[Verdict]:
    """A verdict for every move result, in order. Each move is re-run on the
    student's own earlier values, so a later value that is right given an earlier
    mistake earns follow-through, not a second penalty. A result the student did
    not submit counts as missing, and later moves read what its move gives from
    the student's own earlier values (the model's value when those were right, or
    when the move can't run on them): a step left unwritten, such as f written out
    from a, p and q, carries an earlier mistake forward rather than mending it."""
    env = _givens(model)
    out = []
    for a in model.asks:
        for m in a.moves:
            inputs = _inputs(m, ops, env)
            try:
                gave = ops[m.op](**inputs)
            except _CANNOT_FOLLOW:
                followed = dict.fromkeys(m.results)
            except _REFUSED_ODD_VALUE as e:
                log.warning(
                    "check: op %s refused a student's value (%s: %s)",
                    m.op,
                    type(e).__name__,
                    e,
                )
                followed = dict.fromkeys(m.results)
            else:
                followed = _results(m, gave)
            for name, expected in m.results.items():
                if name not in submitted:
                    status = "missing"
                    env[name] = expected if followed[name] is None else followed[name]
                else:
                    value = env[name] = submitted[name]
                    if same(value, expected):
                        status = "correct"
                    elif followed[name] is not None and same(value, followed[name]):
                        status = "follow_through"
                    else:
                        status = "wrong"
                out.append(Verdict(a.key, m.op, name, status, expected, followed[name]))
    return out


def same(a: Any, b: Any) -> bool:
    """Whether two model values are equal: tuples and lists (a column, a run of
    points) element-wise, each only to its own kind, dicts (a function
    by its coefficients) key by key, frozensets (a set of values, k = 2 or k = 6)
    as matched values, sympy sets and names as they are, numbers and expressions
    symbolically."""
    if isinstance(a, frozenset) or isinstance(b, frozenset):
        return (
            isinstance(a, frozenset)
            and isinstance(b, frozenset)
            and len(a) == len(b)
            and all(any(same(x, y) for y in b) for x in a)
        )
    if isinstance(a, dict) or isinstance(b, dict):
        return (
            isinstance(a, dict)
            and isinstance(b, dict)
            and a.keys() == b.keys()
            and all(same(a[k], b[k]) for k in a)
        )
    for kind in (tuple, list):
        if isinstance(a, kind) or isinstance(b, kind):
            return (
                isinstance(a, kind)
                and isinstance(b, kind)
                and len(a) == len(b)
                and all(same(x, y) for x, y in zip(a, b))
            )
    if isinstance(a, (str, sympy.Set)) or isinstance(b, (str, sympy.Set)):
        return a == b
    return sympy.simplify(sympy.sympify(a) - sympy.sympify(b)) == 0
