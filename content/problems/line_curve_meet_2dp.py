"""
Algebra — ``line_curve_meet_2dp`` (2025 Specimen P4 24).

Printed: a straight line y = mx + k and a curve y = x² + px + q, which meet at
two points A and B (A the one further left). The tutee finds both points'
coordinates to 2 decimal places: equate the two, solve the quadratic
x² + (p − m)x + (q − k) = 0 by the formula, then put each x into the line.

Marked as the source's scheme: B6 for both points to 2 dp, B4 for the two x
values alone. So each x is 2 marks and each y 1, every one a rounded_equality
step at 2 dp (a more accurate value passes too, as the source's B5 range
suggests, but a value rounded too early does not).

The draw: m −3 to 3, k −5 to 5, p −5 to 5, q −9 to 9, whole numbers as the
source's. Rejected: a discriminant of 0 or less, where the line touches the
curve or misses it, so there are not two points. A perfect-square discriminant
(exact roots) is kept at its natural rate: still well posed, the memo writing
the value exactly.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

M_VALUES = range(-3, 4)
K_VALUES = range(-5, 6)
P_VALUES = range(-5, 6)
Q_VALUES = range(-9, 10)


def answers(m: int, k: int, p: int, q: int) -> dict:
    """The equated quadratic x² + bx + c = 0, its discriminant and the two
    points, exactly (surds), A the one with the smaller x."""
    b, c = p - m, q - k
    disc = b * b - 4 * c
    root = sympy.sqrt(disc)
    xa, xb = (-b - root) / 2, (-b + root) / 2
    return {
        "b": b,
        "c": c,
        "disc": disc,
        "xa": xa,
        "ya": sympy.expand(m * xa + k),
        "xb": xb,
        "yb": sympy.expand(m * xb + k),
    }


def well_posed(m: int, k: int, p: int, q: int) -> bool:
    """Whether the line crosses the curve at two points."""
    return (p - m) ** 2 - 4 * (q - k) > 0


def _gen(rng: random.Random) -> dict:
    while True:
        m, k = rng.choice(M_VALUES), rng.choice(K_VALUES)
        p, q = rng.choice(P_VALUES), rng.choice(Q_VALUES)
        if well_posed(m, k, p, q):
            return {"m": m, "k": k, "p": p, "q": q} | answers(m, k, p, q)


def _step(key: str, marks: int) -> dict:
    return {
        "kind": "rounded_equality",
        "marks_possible": marks,
        "param_key": key,
        "dp": 2,
    }


line_curve_meet_2dp = Problem(
    id="line_curve_meet_2dp",
    type_id="line_curve_meet_2dp",
    name="Where a line meets a parabola, to 2 decimal places",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[_step("xa", 2), _step("ya", 1), _step("xb", 2), _step("yb", 1)],
    corpus_anchor=CorpusAnchor(paper="2025 Specimen P4", question="24", marks=6),
)
