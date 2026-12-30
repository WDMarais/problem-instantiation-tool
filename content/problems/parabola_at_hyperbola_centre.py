"""
Functions — ``parabola_at_hyperbola_centre`` (2025 November P1 Q5, 18 marks).

Printed: g(x) = k/(x − p) + q, and f(x) = ax² + bx + c with its coefficients as
letters, drawn together. P, f's turning point, is where g's asymptotes meet (its
coordinates not printed). f and g meet at D, printed. M is f's left x-intercept
and T is g's. The parts:

- **domain** (5.1, 1): x ∈ ℝ, x ≠ p;
- **range** (5.2, 1): f turns at P(p ; q) and opens down, so y ≤ q;
- **g_below** (5.3.1, 2): g(x) ≤ f(x). Left of x = p, g > q ≥ f. Right of it the
  two meet only at D, and g runs up from −∞, so p < x ≤ D's x;
- **below_d** (5.3.2, 2): f(x) < D's y: f is D's height at D and at D's mirror in
  x = p, and it opens down, so x < p − s or x > p + s;
- **show** (5.4, 3): f = a(x − p)² + q through D gives a; expanded, the printed f;
- **mt** (5.5, 6): f = 0 gives M, g = 0 gives T, and MT is the gap between them;
- **tangent** (5.6, 3): f′ at D is the gradient; y = mx + c through D.

**The draw (backward, from the shape).** P is (p ; q) with p from 1 to 6 and q
from 1 to 16, right of the y-axis and above the x-axis as the source's (3 ; 8) is.
k < 0, as the source's −4 is, so g's right branch lies below y = q. D is s units
right of P, s from 1 to 4, on that branch: D = (p + s ; q + k/s), and k = −js with
j from 1 to 16 keeps D's coordinates whole, as the source's (5 ; 6) are. f through
D then has a = k/s³ (the source's −1/2), a fraction in general. f's x-intercepts
are p ± n with n² = q·s³/|k|. That must be a whole square, so that M is whole as
the source's −1 is. Then n > p puts M left of the y-axis and n > s puts D above
the x-axis, both as the source's figure has them. These are structural
conditions, and 110 draws meet them (27 shapes, each shifted by p). T = p + |k|/q
may be a fraction, as the source's 7/2 is. The gradient at D, 2k/s², is a third or
a half in some draws (the source's is −2). The source: p = 3, q = 8, k = −4, s = 2,
so a = −1/2, n = 4, M(−1 ; 0), T(7/2 ; 0), MT = 9/2 and y = −2x + 16.

Engine-graded: the domain, the range, the two x-sets (2 each), M, T, MT and the
tangent. The show-that, and the working towards M, T and the tangent, are
hand-marked.
"""

from __future__ import annotations

import math
import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

X = sympy.Symbol("x")
R = sympy.Rational
P_RANGE = range(1, 7)
Q_RANGE = range(1, 17)
S_RANGE = range(1, 5)
J_RANGE = range(1, 17)


def _n(q: int, k: int, s: int) -> int | None:
    """n, where f's x-intercepts are p ± n, when n² = q·s³/|k| is a whole square."""
    num = q * s**3
    if num % -k:
        return None
    root = math.isqrt(num // -k)
    return root if root * root == num // -k else None


DRAWS = tuple(
    (p, q, -j * s, s)
    for p in P_RANGE
    for q in Q_RANGE
    for s in S_RANGE
    for j in J_RANGE
    if (n := _n(q, -j * s, s)) is not None and n > max(p, s)
)


def solve(p: int, q: int, k: int, s: int) -> dict:
    """f turning at P(p ; q), g = k/(x − p) + q, meeting at D, s right of P."""
    n = _n(q, k, s)
    a = R(k, s**3)
    f = sympy.expand(a * (X - p) ** 2 + q)
    d_x, d_y = p + s, q + R(k, s)
    gradient = 2 * a * s  # f′(D's x)
    m_x, t_x = p - n, p + R(-k, q)
    return {
        "p": p,
        "q": q,
        "k": k,
        "s": s,
        "n": n,
        "a": a,
        "b": f.coeff(X, 1),
        "c": f.coeff(X, 0),
        "f_expr": f,
        "d_x": d_x,
        "d_y": d_y,
        "domain_set": sympy.Union(
            sympy.Interval.open(-sympy.oo, p), sympy.Interval.open(p, sympy.oo)
        ),
        "range_set": sympy.Interval(-sympy.oo, q),
        "g_below_set": sympy.Interval.Lopen(p, d_x),
        "below_d_set": sympy.Union(
            sympy.Interval.open(-sympy.oo, p - s), sympy.Interval.open(d_x, sympy.oo)
        ),
        "m_point": (m_x, 0),
        "t_x": t_x,
        "mt": t_x - m_x,
        "gradient": gradient,
        "tangent_rhs": gradient * X + d_y - gradient * d_x,
    }


def _gen(rng: random.Random) -> dict:
    return solve(*rng.choice(DRAWS))


def source_params() -> dict:
    """The source's numbers (2025 Nov P1 Q5): P(3 ; 8), k = −4, D(5 ; 6)."""
    return solve(3, 8, -4, 2)


def _step(kind: str, key: str, part: str, marks: int = 1, **pad: str) -> dict:
    return {
        "kind": kind,
        "marks_possible": marks,
        "param_key": key,
        "part": part,
        **pad,
    }


parabola_at_hyperbola_centre = Problem(
    id="parabola_at_hyperbola_centre",
    type_id="parabola_at_hyperbola_centre",
    name="A parabola turning where a hyperbola's asymptotes meet",
    artifact_type="practice",
    problem_spec=_gen,
    # ten answer marks of the 18; the show-that and the working by hand
    verifier_spec=[
        _step("set_solution", "domain_set", "domain", pad="interval", letters="x"),
        _step("set_solution", "range_set", "range", pad="interval", letters="y"),
        # the memo's two ticks are both on the interval
        _step(
            "set_solution",
            "g_below_set",
            "g_below",
            marks=2,
            pad="interval",
            letters="x",
        ),
        # one tick for each ray
        _step(
            "set_solution",
            "below_d_set",
            "below_d",
            marks=2,
            pad="interval",
            letters="x",
        ),
        _step("symbolic_equality", "m_point", "mt", pad="point", asks="$M$"),
        _step(
            "symbolic_equality",
            "t_x",
            "mt",
            pad="number",
            asks="the $x$-coordinate of $T$",
        ),
        _step("symbolic_equality", "mt", "mt", pad="number", asks="the length of $MT$"),
        _step(
            "symbolic_equality",
            "tangent_rhs",
            "tangent",
            pad="expression",
            asks="$y$",
            letters="x",
        ),
    ],
    corpus_anchor=CorpusAnchor(paper="2025 November P1", question="5", marks=18),
)
