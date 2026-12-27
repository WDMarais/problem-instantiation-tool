"""
Steps on a parabola, as an op catalogue (``OPS``) the problem models' moves name
(``problem_instantiation_tool.model``).

f is an expression in x. The paper writes it in whichever form the step needs:
factored a(x − x₁)(x − x₂) from the x-intercepts, vertex form a(x − p)² + q from
the turning point, or expanded ax² + bx + c. Those are the same f, so moves that
produce different forms can still be compared. An expansion is the exception: its
results are the three coefficients, since as an expression the brackets it came from
would equal it (``content.steps.terms``). An op takes a move's resolved
inputs as keyword arguments and returns one value per result. Several parabola
and quadratic families share this catalogue, so a move means the same thing in
each of them.
"""

from __future__ import annotations

import sympy

from content.steps.terms import coefficients
from problem_instantiation_tool.model import Op


class NotOneSolutionError(ValueError):
    """``solve_equal`` was given two expressions that are not equal at exactly one
    x (f′ = m for an f that is not a parabola, or no x at all)."""


_x = sympy.Symbol("x")


def _factored(a, roots) -> sympy.Expr:
    r1, r2 = roots
    return a * (_x - r1) * (_x - r2)


def _vertex_form(a, vertex) -> sympy.Expr:
    p, q = vertex
    return a * (_x - p) ** 2 + q


def _turning_x(f) -> sympy.Expr:
    (x0,) = sympy.solve(sympy.diff(f, _x), _x)
    return x0


def _no_real_roots(f, extreme) -> sympy.Set:
    # f + k has no real roots when the shift keeps the whole curve off the x-axis:
    # below it for a parabola opening down (its maximum + k < 0), above it for one
    # opening up (its minimum + k > 0)
    if sympy.Poly(f, _x).LC() < 0:
        return sympy.Interval.open(sympy.S.NegativeInfinity, -extreme)
    return sympy.Interval.open(-extreme, sympy.S.Infinity)


def _range(f, extreme) -> sympy.Set:
    # the turning point is the top of a parabola opening down, the bottom of one
    # opening up
    if sympy.Poly(f, _x).LC() < 0:
        return sympy.Interval(sympy.S.NegativeInfinity, extreme)
    return sympy.Interval(extreme, sympy.S.Infinity)


def _where(left, right, relation: str) -> sympy.Set:
    # the x for which left ≥ right (ge) or left ≤ right (le)
    gap = sympy.sympify(left) - sympy.sympify(right)
    holds = gap >= 0 if relation == "ge" else gap <= 0
    return sympy.solveset(holds, _x, sympy.S.Reals)


def _solve_equal(left, right) -> sympy.Expr:
    roots = sympy.solve(sympy.sympify(left) - sympy.sympify(right), _x)
    if len(roots) != 1:
        raise NotOneSolutionError(f"{left} = {right} has roots {roots}")
    return roots[0]


def _monotone(f, axis, which: str) -> sympy.Set:
    left = sympy.Interval.open(sympy.S.NegativeInfinity, axis)
    right = sympy.Interval.open(axis, sympy.S.Infinity)
    rises_left = sympy.Poly(f, _x).LC() < 0  # opening down: up to the turning point
    return left if (which == "increasing") == rises_left else right


def _k_meets_twice(f, gradient) -> sympy.Set:
    # f = mx + k has two roots where its discriminant is positive
    k = sympy.Symbol("k")
    a, b, c = sympy.Poly(f - gradient * _x - k, _x).all_coeffs()
    return sympy.solveset(b**2 - 4 * a * c > 0, k, sympy.S.Reals)


# What each move's op computes, so a move can be re-run on a student's own earlier
# values (follow-through) and the stored results checked against the maths.
OPS: dict[str, Op] = {
    # working back to f from features read off a sketch: a form with a still
    # unknown, then one more point on the curve pins a
    "a_from_roots_and_point": lambda roots, point: (
        sympy.Rational(point[1]) / _factored(1, roots).subs(_x, point[0]),
    ),
    "a_from_vertex_and_point": lambda vertex, point: (
        sympy.Rational(point[1] - vertex[1]) / (point[0] - vertex[0]) ** 2,
    ),
    "write_factored": lambda a, roots: (_factored(a, roots),),
    "write_vertex_form": lambda a, vertex: (_vertex_form(a, vertex),),
    # one op per form multiplied out: two brackets, or a bracket squared
    "expand_factored": lambda f: coefficients(f, _x, 2),
    "expand_vertex_form": lambda f: coefficients(f, _x, 2),
    # the turning point read off f in any form, and what it decides
    "turning_x": lambda f: (_turning_x(f),),
    "extreme_value": lambda f: (f.subs(_x, _turning_x(f)),),
    "shift_no_real_roots": lambda f, extreme: (_no_real_roots(f, extreme),),
    # reflecting in the line y = c sends y to 2c − y
    "reflect_in_horizontal": lambda f, c: (sympy.expand(2 * c - f),),
    # reading f: its roots, a value, its range
    "solve_zero": lambda f: (frozenset(sympy.solve(f, _x)),),
    "evaluate": lambda expr, x: (sympy.sympify(expr).subs(_x, x),),
    "range_from_extreme": lambda f, extreme: (_range(f, extreme),),
    # which root a named point is, read off the figure by where it sits
    "pick_root": lambda roots, side: ((min if side == "left" else max)(roots),),
    # f with a line (an expression in x: g(x) = mx + c)
    "gradient_between": lambda x1, y1, x2, y2: (sympy.Rational(y2 - y1) / (x2 - x1),),
    "write_line": lambda gradient, const: (gradient * _x + const,),
    "where": lambda left, right, relation: (_where(left, right, relation),),
    "gap": lambda f, g, relation: (sympy.expand(f - g if relation == "ge" else g - f),),
    "derivative": lambda f: (sympy.diff(f, _x),),
    "solve_equal": lambda left, right: (_solve_equal(left, right),),
    "intercept_through": lambda point, gradient: (point[1] - gradient * point[0],),
    "k_meets_twice": lambda f, gradient: (_k_meets_twice(f, gradient),),
    # where f rises or falls: either side of the axis, by which way f opens
    "monotone_set": lambda f, axis, which: (_monotone(f, axis, which),),
    # y = k cuts f twice on one side of the y-axis when k lies strictly between
    # f(0) and the turning value
    "open_between": lambda ends: (sympy.Interval.open(*sorted(ends)),),
}
