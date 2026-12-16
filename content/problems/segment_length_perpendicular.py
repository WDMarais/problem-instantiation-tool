"""
Coordinate geometry, two points — ``segment_length_perpendicular`` (Cambridge 0580
2025 specimen P4 16, 7 marks).

Printed: A and B, two points with integer coordinates, and a third point P. Two
parts on the one stem:

    length  the length of AB                                                  (3)
    line    the line perpendicular to AB through P, as y = mx + c             (4)

**The method is the model**, on ``content.steps.lines``: the squared distance,
then its root; AB's gradient, its negative reciprocal, the intercept that puts the
line through P, the line.

**The draw.** Coordinates are integers from −10 to 10. AB is neither horizontal
nor vertical, so both it and its perpendicular have a gradient. P is any integer
point; it may lie on AB or be A or B (well-posed, at its natural rate). The
perpendicular's gradient and intercept are exact rationals, as Cambridge accepts
(the source: A(7, 2), B(−5, 8), P(−1, 3) → √180 and y = 2x + 5).

**Accuracy.** The length is stored exact. The paper asks non-exact answers to
3 significant figures, so its step accepts the exact surd or a decimal within
0.5 % of it: every 3 sf rounding passes (half a unit in the third figure is at
most 0.5 % of the value), and a little more, as a static step cannot scale its
band to the value's digits (13.47 passes for √180 = 13.416…).

Engine-graded, all 7, Cambridge's "a correct answer earns full marks" through
``implies_earlier``: the sum of squares (1) and the length (2); AB's gradient,
the perpendicular gradient and the intercept (1 each) and the line (1).
"""

from __future__ import annotations

import random
from collections import defaultdict

from content.steps import lines
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = lines.OPS
COORDS = range(-10, 11)
# covers half a unit in the third significant figure, whatever the value
THREE_SF = 5e-3


def _asks(r) -> tuple[Ask, ...]:
    """The two parts, each move's results read from ``r`` by name (``None`` while
    the generator replays them)."""
    return (
        Ask(
            "length",
            (
                Move("distance_sq", {"p": "A", "q": "B"}, {"d2": r["d2"]}),
                Move("length", {"p": "A", "q": "B"}, {"length": r["length"]}),
            ),
            answers=("d2", "length"),
        ),
        Ask(
            "line",
            (
                Move("gradient", {"p": "A", "q": "B"}, {"m_ab": r["m_ab"]}),
                Move("perpendicular", {"m": "m_ab"}, {"m_perp": r["m_perp"]}),
                Move("intercept", {"m": "m_perp", "point": "P"}, {"c": r["c"]}),
                Move("line", {"m": "m_perp", "c": "c"}, {"line": r["line"]}),
            ),
            answers=("m_ab", "m_perp", "c", "line"),
        ),
    )


def _givens(p: dict) -> dict:
    return {key: p[key] for key in ("A", "B", "P")}


def model(params: dict) -> ProblemModel:
    """The drawn stem as a problem model: three points, one ask per part."""
    return ProblemModel(
        problem_id="segment_length_perpendicular",
        givens=_givens(params),
        asks=_asks(params),
    )


def _point(rng: random.Random) -> tuple[int, int]:
    return rng.choice(COORDS), rng.choice(COORDS)


def _gen(rng: random.Random) -> dict:
    while True:
        a, b = _point(rng), _point(rng)
        if a[0] != b[0] and a[1] != b[1]:
            break  # a vertical or horizontal AB leaves a gradient undefined or 0
    drawn = {"A": a, "B": b, "P": _point(rng)}
    blank = ProblemModel(
        "segment_length_perpendicular",
        _givens(drawn),
        _asks(defaultdict(lambda: None)),
    )
    return {**drawn, **replay(blank, OPS)}


def _step(key: str, part: str, marks: int = 1, **extra) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": marks,
        "param_key": key,
        "part": part,
        **extra,
    }


segment_length_perpendicular = Problem(
    id="segment_length_perpendicular",
    type_id="segment_length_perpendicular",
    name="Two points: the length, then the perpendicular line through a point",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("d2", "length"),
        _step("length", "length", 2, rel_tol=THREE_SF, implies_earlier=True),
        _step("m_ab", "line"),
        _step("m_perp", "line"),
        _step("c", "line"),
        _step("line", "line", implies_earlier=True),
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 specimen P4", question="16", marks=7
    ),
)
