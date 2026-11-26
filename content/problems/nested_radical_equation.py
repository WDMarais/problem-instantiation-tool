"""
Algebra — ``nested_radical_equation`` (2025 November P1 1.1.5, 5 marks).

Printed: √(a√(1/x) + q) = 1/√x, to solve for x. Two radicals, so two squarings,
and the second only once the inner radical stands alone.

**The method** (the memo's first). Square: a√(1/x) + q = 1/x. Isolate:
a√(1/x) = 1/x − q. Square again: a²/x = 1/x² − 2q/x + q², so
q²x² − (2q + a²)x + 1 = 0, which factorises as (r²x − 1)(s²x − 1) = 0. Then
x = 1/r², and x = 1/s² is rejected: there a√(1/x) = as > 0 but 1/x − q = −as.
(The memo's other route puts k = 1/√x: √(ak + q) = k, k² − ak − q = 0,
(k − r)(k + s) = 0, and k = −s is rejected since 1/√x > 0.)

**The draw (backward, from k's two roots).** r from 2 to 9 and s from 1 to
r − 1, so a = r − s ≥ 1 and q = rs. With k's roots r and −s every number on the
card and in the memo is whole but the answer 1/r², a fraction as the source's
1/4. Nothing is rejected: s < r keeps a ≥ 1 (a = 0 is a different, one-radical
equation) and the root 1/s² is always extraneous. The source: r = 2, s = 1
(a = 1, q = 2): 4x² − 5x + 1 = 0, x = 1/4.

Engine-graded: x, with the selection (1), a decimal to 4 places (the default
0,005 would take 1/49 for 1/64). Hand-marked: the first squaring, the
isolation, the second squaring and the standard form (4).
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

ROOTS = range(2, 10)


def solve(r: int, s: int) -> dict:
    """The equation whose k = 1/√x roots are r and −s, with every answer."""
    a, q = r - s, r * s
    return {
        "r": r,
        "s": s,
        "a": a,
        "q": q,
        "x2": q * q,
        "x1": -(2 * q + a * a),
        "rejected": sympy.Rational(1, s * s),
        "x": sympy.Rational(1, r * r),
    }


def _gen(rng: random.Random) -> dict:
    r = rng.choice(ROOTS)
    return solve(r, rng.randint(1, r - 1))


def source_params() -> dict:
    """The source's equation (2025 Nov P1 1.1.5): a = 1, q = 2."""
    return solve(2, 1)


nested_radical_equation = Problem(
    id="nested_radical_equation",
    type_id="nested_radical_equation",
    name="A radical inside a radical: square, isolate, square again, reject",
    artifact_type="practice",
    problem_spec=_gen,
    # one answer mark of the 5; the squarings, the isolation and the standard
    # form by hand
    verifier_spec=[
        # 1/r² down to 1/81 sit closer than the default decimal tolerance (0,005:
        # 1/49 would pass for 1/64); a decimal must be good to 4 places
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "x",
            "tolerance": 1e-4,
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2025 November P1", question="1.1.5", marks=5),
)
