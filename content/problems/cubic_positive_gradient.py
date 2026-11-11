"""
Calculus — ``cubic_positive_gradient`` (2023 Nov P1 7.3, 3 marks).

Printed: a cubic f(x) = ax³ + bx² + cx. Asked: for which x the tangent to f has a
positive gradient (f′(x) > 0) or, on half the draws, a negative one (f′(x) < 0).

**The method is the model.** f′(x) = 3ax² + 2bx + c; its zeros are the critical
values; and the sign of 3a decides the region, as in ``quadratic_inequality``:
f′ opening down is positive *between* its zeros, opening up *outside* them.

**The draw.** a from −3 to 3 (not 0), b from −3 to 3 (the source has none), c from
−12 to 12 (the source's 8 sits inside). The critical values are whatever f′ gives:
integers, fractions or surds (the source's ±2/√3), always exact; the memo prints
them rationalised. Draws where f′ has fewer than two zeros (b² ≤ 3ac) are redrawn:
the gradient then never changes sign, which is a different question with no
critical values to find.

Engine-graded: f′, the critical values and the set (3 of 3).
"""

from __future__ import annotations

import random
from collections import defaultdict

import sympy

from content.steps import cubic
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = cubic.OPS
_x = sympy.Symbol("x")

_A = [a for a in range(-3, 4) if a != 0]
_B = range(-3, 4)
_C = range(-12, 13)
# relation → the gradient's sign in words
RELATIONS = {">": "positive", "<": "negative"}


def _asks(r) -> tuple[Ask, ...]:
    """The one ask, each move's results read from ``r`` by name (``None`` while the
    generator replays them)."""
    return (
        Ask(
            "gradient",
            (
                Move("derivative", {"f": "f"}, {"derivative": r["derivative"]}),
                Move(
                    "zeros",
                    {"f": "derivative"},
                    {"critical_values": r["critical_values"]},
                ),
                Move(
                    "sign_set",
                    {"f": "derivative", "relation": "relation"},
                    {"solution_set": r["solution_set"]},
                ),
            ),
            answers=("derivative", "critical_values", "solution_set"),
        ),
    )


def _givens(p: dict) -> dict:
    return {"f": p["f"], "relation": p["relation"]}


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model: f and the sign asked for."""
    return ProblemModel(
        problem_id="cubic_positive_gradient",
        givens=_givens(params),
        asks=_asks(params),
    )


def _gen(rng: random.Random) -> dict:
    while True:
        a, b, c = rng.choice(_A), rng.choice(_B), rng.choice(_C)
        if b * b > 3 * a * c:  # f′ has two zeros
            break
    drawn = {
        "a": a,
        "b": b,
        "c": c,
        "f": a * _x**3 + b * _x**2 + c * _x,
        "relation": rng.choice(sorted(RELATIONS)),
    }
    blank = ProblemModel(
        "cubic_positive_gradient",
        _givens(drawn),
        _asks(defaultdict(lambda: None)),  # results come from the replay
    )
    return {**drawn, **replay(blank, OPS)}


cubic_positive_gradient = Problem(
    id="cubic_positive_gradient",
    type_id="cubic_positive_gradient",
    name="Where a cubic's tangent has a positive or negative gradient: f′ against 0",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {"kind": "symbolic_equality", "marks_possible": 1, "param_key": "derivative"},
        {"kind": "set_equality", "marks_possible": 1, "param_key": "critical_values"},
        {"kind": "set_solution", "marks_possible": 1, "param_key": "solution_set"},
    ],
    corpus_anchor=CorpusAnchor(paper="2023 Nov P1", question="7.3", marks=3),
)
