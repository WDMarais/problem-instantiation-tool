"""In-scope predicates (F1) for the problems in
``content.problems.circle_diameter_tangent``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.circle_diameter_tangent import circle_diameter_tangent
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(circle_diameter_tangent)
def circle_diameter_tangent_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the circle (x − a)² + (y − b)² = r², the line y = mx + c that
    cuts it at T and V (which has the smaller x), the diameter TMR, the tangent
    at R, the points A and C of a second circle on diameter AC, and the sign of
    k. The tutee solves the line into the circle for T and V, takes R = 2M − T,
    the tangent ⊥ TR, then subtracts the circles for their common chord. In
    scope when the line cuts the circle at two whole-number points off the
    diameter, TR and the tangent each have a gradient, the second circle cuts
    the first at two points, and the chord has a y = mx + c form."""
    p = instance.params
    x = sympy.Symbol("x")
    a, b, r, m, c = p["a"], p["b"], p["r"], p["line_m"], p["line_c"]
    reasons: list[str] = []
    roots = sorted(sympy.solve((x - a) ** 2 + (m * x + c - b) ** 2 - r**2, x))
    if len(roots) != 2 or not all(rt.is_integer for rt in roots):
        reasons.append(f"y = {m}x + {c} does not cut the circle at two whole x")
        return reasons
    tx = roots[0] if p["t_left"] else roots[1]
    ty = m * tx + c
    if tx == a or ty == b:
        reasons.append(f"T({tx}; {ty}) is level with M: TR or the tangent is upright")
    if m * a + c == b:
        reasons.append("the line passes through M, so V is R")
    chord_y = 2 * b - p["A"][1] - p["C"][1]
    if chord_y == 0:
        reasons.append("the common chord is vertical")
    (ax, ay), (cx, cy) = p["A"], p["C"]
    nx, ny = sympy.Rational(ax + cx, 2), sympy.Rational(ay + cy, 2)
    rho = sympy.sqrt(sympy.Rational((ax - cx) ** 2 + (ay - cy) ** 2, 4))
    d = sympy.sqrt((nx - a) ** 2 + (ny - b) ** 2)
    if not abs(r - rho) < d < r + rho:
        reasons.append("the circle on AC does not cut the first circle twice")
    if p["k_sign"] not in (1, -1):
        reasons.append(f"k_sign {p['k_sign']} is not ±1")
    return reasons
