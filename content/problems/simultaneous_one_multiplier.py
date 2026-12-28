"""
``simultaneous_one_multiplier`` (Cambridge 0580 2025 Specimen P1 23, 3 marks): two
linear equations in x and y where one letter's coefficient in one equation is a
multiple of its coefficient in the other; solve them.

The method: multiply the equation with the smaller coefficient so the two match, add or
subtract to eliminate that letter, solve, and substitute back.

**Marks** (the source's M1 A2; A1 for one right value; SC1 for two values that satisfy
one of the equations), engine-graded as one ``named_values`` step: both values right
earn all three, one right value or a pair that fits one equation earns one. The M1
alone, with both values wrong, can't be seen in the answer.

**The draw.** The letter to eliminate is either one (the source: y), with coefficients s
and ks, s from 2 to 5 and k 2 or 3, at most 12 (the source: 5 and 10); the other
letter's are 2 to 9 (the source: 3 and 7). The smaller coefficient is in either
equation. x is always positive in front, y has either sign. x and y are whole, -6 to 6
(the source: 4 and -2). Rejected: equations that are parallel or the same (no single
solution), and x = y = 0, which needs no method.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

X, Y = sympy.symbols("x y")
MULTIPLES = tuple((s, k) for s in range(2, 6) for k in (2, 3) if s * k <= 12)


def _gen(rng: random.Random) -> dict:
    out = rng.choice(["x", "y"])
    small, multiplier = rng.choice(MULTIPLES)
    scaled = rng.randint(1, 2)  # the equation to multiply
    while True:
        gone = [small, small * multiplier]
        if scaled == 2:
            gone.reverse()
        kept = [rng.randint(2, 9), rng.randint(2, 9)]
        xs, ys = (gone, kept) if out == "x" else (kept, gone)
        ys = [rng.choice([-1, 1]) * v for v in ys]
        x, y = rng.randint(-6, 6), rng.randint(-6, 6)
        if xs[0] * ys[1] != xs[1] * ys[0] and (x, y) != (0, 0):
            break
    totals = [a * x + b * y for a, b in zip(xs, ys)]
    first, second = zip(xs, ys, totals)
    return {
        "first": first,  # a, b, c of ax + by = c
        "second": second,
        "out": out,
        "scaled": scaled,
        "multiplier": multiplier,
        "x": x,
        "y": y,
        "solution": (
            (("x", x), ("y", y)),
            tuple(a * X + b * Y - c for a, b, c in (first, second)),
        ),
    }


simultaneous_one_multiplier = Problem(
    id="simultaneous_one_multiplier",
    type_id="simultaneous_one_multiplier",
    name="Simultaneous linear equations: multiply one, then eliminate",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={
        "kind": "named_values",
        "marks_possible": 3,
        "param_key": "solution",
    },
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P1", question="23", marks=3
    ),
)
