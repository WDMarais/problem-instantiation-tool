"""In-scope predicates (F1) for the problems in
``content.problems.cubic_product_sign_line``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.cubic_product_sign_line import cubic_product_sign_line
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(cubic_product_sign_line)
def cubic_product_sign_line_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f(x) = x³ + bx² + cx + d drawn with its x-intercepts A, B, C and
    turning points D, E, B's coordinates given, and a line y = mx + t with m
    printed. The tutee finds E, where f is concave down, where f·f″ < 0 and the t
    for which the line meets f three times. In scope when B is a root and the
    other two are whole with A < 0 < B < C (the figure's order), f′ = 0 has
    rational roots with E's x whole, and f′(x) = m has two distinct rational roots
    (so the two tangents of gradient m exist and t's bounds are exact); the stored
    answers are recomputed — the f·f″ set by testing signs between its zeros —
    checked independently of the generator."""
    g = instance.params
    x = sympy.Symbol("x")
    b, c, d, root_b, m = g["b"], g["c"], g["d"], g["r2"], g["m"]
    f = x**3 + b * x**2 + c * x + d
    if f.subs(x, root_b) != 0:
        return [f"B({root_b} ; 0) is not on f = {f}"]
    quotient, rem = sympy.div(f, x - root_b, x)
    others = sympy.roots(sympy.Poly(quotient, x))
    if rem != 0 or len(others) != 2 or not all(r.is_integer for r in others):
        return [f"f / (x − {root_b}) = {quotient} has no two whole roots"]
    left, right = sorted(others)
    reasons = []
    if not left < 0 < root_b < right:
        reasons.append(f"the roots {left}, {root_b}, {right} are not A < 0 < B < C")
    fp, fpp = sympy.diff(f, x), sympy.diff(f, x, 2)
    stationary = sorted(sympy.roots(sympy.Poly(fp, x)))
    if len(stationary) != 2 or not all(r.is_rational for r in stationary):
        return reasons + [f"f′ = {fp} has no two rational roots"]
    e_x = stationary[1]  # f opens up: the larger root is the minimum
    if not e_x.is_integer:
        reasons.append(f"E's x {e_x} is not whole")
    contacts = sorted(sympy.roots(sympy.Poly(fp - m, x)))
    if m >= 0 or len(contacts) != 2 or not all(r.is_rational for r in contacts):
        return reasons + [f"f′(x) = {m} has no two rational roots with m < 0"]
    inflection = -sympy.Rational(b, 3)
    # f·f″ < 0, by its sign between consecutive zeros
    cuts = sorted({left, root_b, right, inflection})
    edges = [-sympy.oo, *cuts, sympy.oo]
    probes = [cuts[0] - 1, *((u + v) / 2 for u, v in zip(cuts, cuts[1:])), cuts[-1] + 1]
    negative = [
        sympy.Interval.open(lo, hi)
        for lo, hi, at in zip(edges, edges[1:], probes)
        if (f * fpp).subs(x, at) < 0
    ]
    g_line = f - m * x
    t_values = sorted(g_line.subs(x, r) for r in contacts)
    expected = {
        "e_x": e_x,
        "e_y": f.subs(x, e_x),
        "concave_down": sympy.Interval.open(-sympy.oo, inflection),
        "a_x": left,
        "c_x": right,
        "product": sympy.Union(*negative),
        "t_low": t_values[0],
        "t_high": t_values[1],
        "t_range": sympy.Interval.open(*t_values),
    }
    for key, want in expected.items():
        if g[key] != want:
            reasons.append(f"stored {key} {g[key]} is not {want}")
    return reasons
