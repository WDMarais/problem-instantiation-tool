"""
Functions — ``log_inverse_shifted_range`` (2025 November P1 Q4, 10 marks).

Printed: f(x) = log_{1/n} x and its graph, falling through its x-intercept A,
with the point (P ; t) on f, P printed and t not. Then h, which is f⁻¹
translated d units to the right. The parts:

- **t** (4.1, 1): t = log_{1/n} P, and P = n^k, so t = −k;
- **intercept** (4.2, 1): A(1 ; 0), since log_b 1 = 0 for any base;
- **inverse** (4.3, 2): swap x and y, x = log_{1/n} y, so y = (1/n)^x;
- **asymptote** (4.4, 1): y = 0, the inverse of f's x = 0;
- **sketch** (4.5, 3): f⁻¹ falling through (0 ; 1) towards y = 0, with one
  other point, e.g. (−1 ; n);
- **shifted_range** (4.6, 2): h(x) = (1/n)^(x − d), and h(d − j) = n^j. h falls,
  so for x > d − j the y-values are 0 < y < n^j.

**The draw.** n is 2 to 6 (the source's 3), so the base is a unit fraction and f
falls, as the source's does. A whole base would make f rise, and that is another
problem. P = n^k with k from 1 to 3 and P at most 36: the graph's window has to
reach P, and beyond 36 the curve's fall near the y-axis flattens into the axis.
So t is a whole number, as the source's −1 is. d is 1 to 6 (the source's 5) and
the bound x > d − j sits j = 0, 1 or 2 units left of d (the source's 1). j = 0
gives 0 < y < 1, and a bound of 0 or below is well-posed and kept. Nothing is
rejected. The source: n = 3, P = 3 (t = −1), d = 5 and x > 4, so 0 < y < 3.

Engine-graded: t, A, f⁻¹'s equation, the asymptote and h's range (2). The swap
and the sketch are hand-marked.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

X = sympy.Symbol("x")
BASES = range(2, 7)
SHIFTS = range(1, 7)
LEFT_OF_SHIFT = (0, 1, 2)
P_LIMIT = 36

# (n, k): P = n^k on the graph's window
POINTS = tuple((n, k) for n in BASES for k in range(1, 4) if n**k <= P_LIMIT)


def solve(n: int, k: int, d: int, j: int) -> dict:
    """f = log_{1/n} x through (n^k ; t), h = f⁻¹ moved d right, x > d − j."""
    top = n**j
    return {
        "n": n,
        "k": k,
        "P": n**k,
        "d": d,
        "j": j,
        "x_from": d - j,
        "t": -k,
        "A": (1, 0),
        "inverse": sympy.Rational(1, n) ** X,
        "asymptote": 0,
        "top": top,
        "shifted_range": sympy.Interval.open(0, top),
    }


def _gen(rng: random.Random) -> dict:
    n, k = rng.choice(POINTS)
    return solve(n, k, rng.choice(SHIFTS), rng.choice(LEFT_OF_SHIFT))


def source_params() -> dict:
    """The source's numbers (2025 Nov P1 Q4): base 1/3, (3 ; t), h 5 right,
    x > 4."""
    return solve(3, 1, 5, 1)


def _step(kind: str, key: str, part: str, marks: int = 1, **pad: str) -> dict:
    return {
        "kind": kind,
        "marks_possible": marks,
        "param_key": key,
        "part": part,
        **pad,
    }


log_inverse_shifted_range = Problem(
    id="log_inverse_shifted_range",
    type_id="log_inverse_shifted_range",
    name="A log with a unit-fraction base: a point, its inverse, a shifted range",
    artifact_type="practice",
    problem_spec=_gen,
    # six answer marks of the 10; the swap and the sketch by hand
    verifier_spec=[
        _step("symbolic_equality", "t", "t", pad="number"),
        _step("symbolic_equality", "A", "intercept", pad="point"),
        _step(
            "symbolic_equality",
            "inverse",
            "inverse",
            pad="expression",
            asks="$y$",
            letters="x",
        ),
        _step("symbolic_equality", "asymptote", "asymptote", pad="number", asks="$y$"),
        # the memo's two ticks are both on the interval
        _step(
            "set_solution",
            "shifted_range",
            "shifted_range",
            marks=2,
            pad="interval",
            letters="y",
        ),
    ],
    corpus_anchor=CorpusAnchor(paper="2025 November P1", question="4", marks=10),
)
