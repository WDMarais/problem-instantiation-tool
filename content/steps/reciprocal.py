"""
Steps on a hyperbola g(x) = d/x (its asymptotes the axes), met by a parabola f
and a line h(x) = mx + k, as an op catalogue (``OPS``). f and g are
expressions in x; k is a letter until a step fixes it.
"""

from __future__ import annotations

import sympy

from problem_instantiation_tool.model import Op

_x = sympy.Symbol("x")
K = sympy.Symbol("k")  # plain, as a typed answer parses


class NotOneRootError(ValueError):
    """``double_root`` was given a line that does not touch g at exactly one x."""


def _where_nonpositive(expr) -> sympy.Set:
    """The x for which expr ≤ 0 (expr may have x in a denominator)."""
    return sympy.solveset(sympy.sympify(expr) <= 0, _x, sympy.S.Reals)


def meet_quadratic(gradient, d) -> sympy.Expr:
    """mx + k = d/x, times x: mx² + kx − d = 0, as its left side."""
    return gradient * _x**2 + K * _x - d


def discriminant(quad) -> sympy.Expr:
    a, b, c = sympy.Poly(quad, _x).all_coeffs()
    return sympy.expand(b * b - 4 * a * c)


def double_root(quad, k) -> sympy.Expr:
    roots = sympy.solve(sympy.sympify(quad).subs(K, k), _x)
    if len(roots) != 1:
        raise NotOneRootError(f"{quad} at k = {k}: roots {roots}")
    return roots[0]


def tangent_k(k_set, quadrant: str):
    """The end of the no-meeting interval whose tangent touches g's branch right
    of the y-axis: in the first quadrant (k > 0 when m < 0) or the fourth."""
    lo, hi = k_set.inf, k_set.sup
    return hi if quadrant == "first" else lo


OPS: dict[str, Op] = {
    "k_through": lambda point: (point[0] * point[1],),
    "reciprocal_of": lambda d: (d / _x,),
    "reciprocal_range": lambda: (
        sympy.Union(
            sympy.Interval.open(-sympy.oo, 0), sympy.Interval.open(0, sympy.oo)
        ),
    ),
    "product": lambda left, right: (sympy.sympify(left) * right,),
    "where_nonpositive": lambda expr: (_where_nonpositive(expr),),
    "meet_quadratic": lambda gradient, d: (meet_quadratic(gradient, d),),
    "discriminant": lambda quad: (discriminant(quad),),
    "negative_in_k": lambda expr: (
        sympy.solveset(sympy.sympify(expr) < 0, K, sympy.S.Reals),
    ),
    "tangent_k": lambda k_set, quadrant: (tangent_k(k_set, quadrant),),
    "double_root": lambda quad, k: (double_root(quad, k),),
    "difference": lambda target, value: (target - value,),
}
