"""
Calculus — ``cylinder_rolled_sheet`` (2025 November P1 Q10, 6 marks).

Printed: a rectangular sheet, x by h units with x > h, of perimeter P, rolled
(the two sides of length h joined) into a cylinder open at both ends, of height
h. Asked:

    volume  show that V = (P/2)x²/(4π) − x³/(4π) (printed)                   (3)
    max     the x that maximises the volume                                    (3)

**The method.** 2x + 2h = P, so h = P/2 − x; the side x curls into the circle,
2πr = x, so r = x/(2π); V = πr²h = πx²/(4π²) · (P/2 − x). Then
V′(x) = (2·(P/2)x − 3x²)/(4π) = 0 gives x(P − 3x) = 0, so x = P/3 (x ≠ 0).

**The draw.** s = P/2 from 10 to 60, so P is even from 20 to 120 and the
printed coefficient s is whole, as the source's 25. x = 2s/3, a whole number when
3 | s and a third otherwise; thirds are the source's own (50/3). Nothing is
rejected: x = 2s/3 > s/3 = h always, so the condition x > h holds at the optimum.
The source: P = 50, V = 25x²/(4π) − x³/(4π), x = 50/3.

Engine-graded: V′(x) and x. Hand-marked: the whole show-that (3) and V′ = 0 (1).
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

HALF_PERIMETERS = range(10, 61)

_x = sympy.Symbol("x", positive=True)


def solve(s: int) -> dict:
    """The sheet of half-perimeter s with every answer."""
    volume = sympy.Rational(s, 4) * _x**2 / sympy.pi - _x**3 / (4 * sympy.pi)
    return {
        "s": s,
        "perimeter": 2 * s,
        "volume": volume,
        "derivative": sympy.diff(volume, _x),
        "x_max": sympy.Rational(2 * s, 3),
    }


def _gen(rng: random.Random) -> dict:
    return solve(rng.choice(HALF_PERIMETERS))


def source_params() -> dict:
    """The source's sheet (2025 Nov P1 Q10): perimeter 50."""
    return solve(25)


cylinder_rolled_sheet = Problem(
    id="cylinder_rolled_sheet",
    type_id="cylinder_rolled_sheet",
    name="A sheet rolled into a cylinder: its volume, then the x that maximises it",
    artifact_type="practice",
    problem_spec=_gen,
    # two answer marks of the 6; the show-that and V′ = 0 by hand
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "derivative",
            "part": "max",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "x_max",
            "part": "max",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2025 November P1", question="10", marks=6),
)
