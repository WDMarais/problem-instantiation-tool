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
from typing import Any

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
