"""
Functions & Graphs — ``parabola_and_line`` (the shared-stem compound, NSC P1
parabola-and-line question).

One parabola ``f(x) = a(x − r)(x − s)`` and one line ``g`` share a stem: A and B are
f's x-intercepts, C its y-intercept, D its turning point, and g passes through B and
C. The tagged papers (2020 Nov, 2021 May and Nov, 2022 May, 2023 May, 2024 May and
Nov) set this question as a run of parts off that one picture:

    intercepts      A and B: factorise, zero product                       (3)
    turning_point   D: the axis of symmetry, then f there                  (3)
    range           y ≤ D's y (a < 0) or y ≥ it (a > 0)                    (1)
    g               g through B and C: gradient, then the equation         (3)
    f_vs_g          where f lies on or above g (or on or below, a > 0)     (2)
    max_distance    the largest vertical distance between them, C to B     (4)
    tangent_point   the point on f where the tangent is parallel to g      (4)
    k_tangent       k for which y = mx + k touches f                       (2)
    k_two_meets     k for which y = mx + k meets f twice                   (3)

The coupling is real, not a shared picture only. With B = (r; 0) and C = (0; ars),
g has gradient ``m = −as``, so ``f − g = a·x·(x − r)``: f and g meet exactly at C
and B, and the gap between them peaks halfway, at ``x = r/2``. The tangent parallel
to g touches f at that same x (a parabola's tangent parallel to a chord sits over
the chord's midpoint), which the memo shows by f′(x) = m rather than by quoting it.

Every answer is an integer or an integer-bounded set: ``r`` is even (so ``r/2`` is
whole) and ``r + s`` is even (so D's x is whole). Twelve marks are engine-graded;
the paper layer splits each part's headline marks into those and hand-marked
method lines.

**F1-gated** (``parabola_and_line_in_scope``): from the presented a, r and s, the
roots are distinct and non-zero (C is not an intercept, g is not the x-axis), not
opposites (D would sit on C), r and r + s are even, and the figures stay on a
printable scale.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_x = sympy.Symbol("x")

_A_CHOICES = (-2, -1, -1, 1, 1, 2)  # a = ±1 twice as often as ±2
_ROOTS = (-8, -6, -4, -2, 2, 4, 6, 8)  # even, so r/2 and (r + s)/2 are whole
LIMIT = 32  # |C| and |D's y| at most this: a graph that prints legibly


def analyse(a: int, r: int, s: int) -> dict | None:
    """Every answer, re-derived from (a, r, s); None when out of scope. Shared by
    the generator and the F1 predicate so they agree by construction."""
    if a == 0 or r == s or 0 in (r, s) or r + s == 0 or r % 2 or (r + s) % 2:
        return None
    f = sympy.expand(a * (_x - r) * (_x - s))
    cy = a * r * s
    dx = (r + s) // 2
    dy = int(f.subs(_x, dx))
    if abs(cy) > LIMIT or abs(dy) > LIMIT:
        return None
    m = -a * s  # g through B(r; 0) and C(0; ars)
    g = sympy.expand(m * _x + cy)
    lo, hi = sorted((0, r))
    tx = r // 2  # f′(x) = m
    ty = int(f.subs(_x, tx))
    k_tangent = ty - m * tx
    return {
        "f_expanded": f,
        "b_coeff": -a * (r + s),
        "c_y": cy,
        "x_roots": frozenset((r, s)),
        "d_x": dx,
        "d_y": dy,
        "range_set": (
            sympy.Interval(-sympy.oo, dy) if a < 0 else sympy.Interval(dy, sympy.oo)
        ),
        "g_slope": m,
        "g_expr": g,
        # a < 0: f is on or above g between C and B; a > 0: on or below
        "f_vs_g_set": sympy.Interval(lo, hi),
        "max_distance": abs(a) * r * r // 4,
        "t_x": tx,
        "t_y": ty,
        "k_tangent": k_tangent,
        "k_two_set": (
            sympy.Interval.open(-sympy.oo, k_tangent)
            if a < 0
            else sympy.Interval.open(k_tangent, sympy.oo)
        ),
    }


def _gen(rng: random.Random) -> dict:
    while True:
        a = rng.choice(_A_CHOICES)
        r, s = rng.choice(_ROOTS), rng.choice(_ROOTS)
        res = analyse(a, r, s)
        if res is not None:
            break
    return {"a": a, "r": r, "s": s, **res}


def _step(kind: str, key: str, part: str) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part}


parabola_and_line = Problem(
    id="parabola_and_line",
    type_id="parabola_and_line",
    name="Parabola and line off one shared stem (NSC P1 functions)",
    artifact_type="practice",
    problem_spec=_gen,
    # Twelve answer-value steps; the paper layer splits each part's headline marks
    # into these and hand-marked method lines.
    verifier_spec=[
        _step("set_equality", "x_roots", "intercepts"),
        _step("symbolic_equality", "d_x", "turning_point"),
        _step("symbolic_equality", "d_y", "turning_point"),
        _step("set_solution", "range_set", "range"),
        _step("symbolic_equality", "g_slope", "g"),
        _step("symbolic_equality", "g_expr", "g"),
        _step("set_solution", "f_vs_g_set", "f_vs_g"),
        _step("symbolic_equality", "max_distance", "max_distance"),
        _step("symbolic_equality", "t_x", "tangent_point"),
        _step("symbolic_equality", "t_y", "tangent_point"),
        _step("symbolic_equality", "k_tangent", "k_tangent"),
        _step("set_solution", "k_two_set", "k_two_meets"),
    ],
    corpus_anchor=CorpusAnchor(
        paper="2024 May/June P1",
        question="6",  # the whole parabola-and-line question
        marks=18,
    ),
)
