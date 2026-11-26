"""
Calculus — ``cubic_product_sign_line`` (2025 November P1 Q9, 17 marks).

Printed: f(x) = x³ + bx² + cx + d and its graph, with the x-intercepts A, B, C
and the turning points D (the maximum) and E (the minimum) labelled, without
coordinates. One part gives B's. Then a line y = mx + t with m printed. The
parts:

- **turning_point** (9.1, 4): f′(x) = 3x² + 2bx + c = 0 factorises; E is the
  larger root (f opens up), and f there gives E's y;
- **concave** (9.2, 3): f″(x) = 6x + 2b < 0, so x < −b/3 (the midpoint of the
  turning points);
- **product** (9.3, 4): with B given, f factorises to A and C. f·f″ < 0 where f
  and f″ have opposite signs: f > 0 on (A ; B) and right of C, f″ < 0 left of
  the inflection;
- **line** (9.4, 6): the line meets f three times between its two tangents of
  gradient m. f′(x) = m gives their points of contact, and t = f(x) − mx at each
  gives the bounds.

**The draw (backward, from the roots).** A < 0 < B < C, as the source's figure
has them: A from −9 to −1, B from 1 to 9, C above B and at most 15. f′ = 0 must
factorise over the rationals (its discriminant a square) with E's x whole, as the
source's E(5 ; −36) is; D's x may be a third, as the source's 1/3 is. These are
structural conditions, and only 15 triples meet them (the source's −1, 2, 7
among them). The line's gradient m is negative, as the source's −11 is, so both
points of contact lie between D and E. f′(x) = m must factorise too: its roots
are (−b ± w)/3 with w² = b² − 3c + 3m, so w runs from 1 to W₀ − 1 (W₀² = b² − 3c)
with w² ≡ b² (mod 3). The points of contact are then thirds and t's bounds are in
27ths, as the source's 634/27 is. Each triple has 4 to 11 such m. The inflection
falls either side of B among the draws; the 9.3 answer is found in general (the
draw is cached: there are about 110). The source: roots −1, 2, 7 and
m = −11, so E(5 ; −36), x < 8/3, −1 < x < 2 or 8/3 < x < 7, and 14 < t < 634/27.

Engine-graded: E (2), the concavity set, A and C (2), the f·f″ set (2), both
bounds of t and the t interval (2). The derivatives, equating f′ to 0 or m,
and the f″ < 0 set-up are hand-marked.
"""

from __future__ import annotations

import functools
import math
import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

X = sympy.Symbol("x")
R = sympy.Rational
A_RANGE = range(-9, 0)
B_RANGE = range(1, 10)
C_MAX = 15


def _w0(r1: int, r2: int, r3: int) -> int | None:
    """√(S² − 3P) when it is whole: f′ = 0 then factorises over the rationals."""
    s, p = r1 + r2 + r3, r1 * r2 + r1 * r3 + r2 * r3
    disc = s * s - 3 * p
    root = math.isqrt(disc)
    return root if root * root == disc else None


def gradients(r1: int, r2: int, r3: int) -> tuple[int, ...]:
    """The negative m for which f′(x) = m factorises: 3m = w² − (S² − 3P)."""
    s, p = r1 + r2 + r3, r1 * r2 + r1 * r3 + r2 * r3
    w0 = _w0(r1, r2, r3)
    return tuple(
        (w * w - (s * s - 3 * p)) // 3 for w in range(1, w0) if (w * w - s * s) % 3 == 0
    )


TRIPLES = tuple(
    (r1, r2, r3)
    for r1 in A_RANGE
    for r2 in B_RANGE
    for r3 in range(r2 + 1, C_MAX + 1)
    if (w0 := _w0(r1, r2, r3)) is not None
    and (r1 + r2 + r3 + w0) % 3 == 0
    and gradients(r1, r2, r3)
)


def solve(r1: int, r2: int, r3: int, m: int) -> dict:
    """The cubic with roots r1 < r2 < r3 and the line of gradient m, answered."""
    return dict(_solve(r1, r2, r3, m))


@functools.cache
def _solve(r1: int, r2: int, r3: int, m: int) -> dict:
    """``solve``, cached: there are about 110 draws, and SymPy's inequality solver
    takes half a second on each. Callers get a copy."""
    f = sympy.expand((X - r1) * (X - r2) * (X - r3))
    _, b, c, d = (int(k) for k in sympy.Poly(f, X).all_coeffs())
    fp, fpp = sympy.diff(f, X), sympy.diff(f, X, 2)
    d_x, e_x = sorted(sympy.solve(fp, X))
    inflection = R(-b, 3)
    product = sympy.solve_univariate_inequality(f * fpp < 0, X, relational=False)
    lo_x, hi_x = sorted(sympy.solve(sympy.Eq(fp, m), X))
    g = f - m * X  # t where y = mx + t touches f
    t_low, t_high = g.subs(X, hi_x), g.subs(X, lo_x)
    return {
        "r1": r1,
        "r2": r2,
        "r3": r3,
        "b": b,
        "c": c,
        "d": d,
        "m": m,
        "d_x": d_x,
        "e_x": e_x,
        "e_y": f.subs(X, e_x),
        "inflection": inflection,
        "concave_down": sympy.Interval.open(-sympy.oo, inflection),
        "a_x": r1,
        "c_x": r3,
        "product": product,
        "contact_low": lo_x,
        "contact_high": hi_x,
        "t_low": t_low,
        "t_high": t_high,
        "t_range": sympy.Interval.open(t_low, t_high),
    }


def _gen(rng: random.Random) -> dict:
    roots = rng.choice(TRIPLES)
    return solve(*roots, rng.choice(gradients(*roots)))


def source_params() -> dict:
    """The source's numbers (2025 Nov P1 Q9): roots −1, 2, 7 and m = −11."""
    return solve(-1, 2, 7, -11)


def _step(kind: str, key: str, part: str, marks: int = 1) -> dict:
    return {"kind": kind, "marks_possible": marks, "param_key": key, "part": part}


cubic_product_sign_line = Problem(
    id="cubic_product_sign_line",
    type_id="cubic_product_sign_line",
    name="A cubic from its roots: a turning point, concavity, f·f″ < 0, a line",
    artifact_type="practice",
    problem_spec=_gen,
    # eleven answer marks of the 17; the derivatives and set-ups by hand
    verifier_spec=[
        _step("symbolic_equality", "e_x", "turning_point"),
        _step("symbolic_equality", "e_y", "turning_point"),
        _step("set_solution", "concave_down", "concave"),
        _step("symbolic_equality", "a_x", "product"),
        _step("symbolic_equality", "c_x", "product"),
        # the memo ticks each of the two intervals
        _step("set_solution", "product", "product", marks=2),
        _step("symbolic_equality", "t_low", "line"),
        _step("symbolic_equality", "t_high", "line"),
        _step("set_solution", "t_range", "line", marks=2),
    ],
    corpus_anchor=CorpusAnchor(paper="2025 November P1", question="9", marks=17),
)
