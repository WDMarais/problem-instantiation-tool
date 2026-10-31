"""
Steps on a parabola, as an op catalogue (``OPS``) the problem models' moves name
(``problem_instantiation_tool.model``).

f is an expression in x. The paper writes it in whichever form the step needs:
factored a(x − x₁)(x − x₂) from the x-intercepts, vertex form a(x − p)² + q from
the turning point, or expanded ax² + bx + c. Those are the same f, so moves that
produce different forms can still be compared. An op takes a move's resolved
inputs as keyword arguments and returns one value per result. Several parabola
and quadratic families share this catalogue, so a move means the same thing in
each of them.
"""

from __future__ import annotations

import sympy

from problem_instantiation_tool.model import Op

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
    "expand": lambda f: (sympy.expand(f),),
    # the turning point read off f in any form, and what it decides
    "turning_x": lambda f: (_turning_x(f),),
    "extreme_value": lambda f: (f.subs(_x, _turning_x(f)),),
    "shift_no_real_roots": lambda f, extreme: (_no_real_roots(f, extreme),),
    # reflecting in the line y = c sends y to 2c − y
    "reflect_in_horizontal": lambda f, c: (sympy.expand(2 * c - f),),
}
