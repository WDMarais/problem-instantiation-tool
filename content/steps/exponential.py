"""
Steps on an exponential f(x) = ±b^x + q, as an op catalogue (``OPS``) the problem
models' moves name (``problem_instantiation_tool.model``).

f is an expression in x, as in ``content.steps.parabola``; a problem that draws a
parabola and an exponential together uses both catalogues, whose op names do not
overlap. The sign of f (−b^x + q below its asymptote, b^x + q above it) is a
given wherever the paper prints f's form. An op takes a move's resolved inputs as
keyword arguments and returns one value per result.
"""

from __future__ import annotations

import functools

import sympy

from problem_instantiation_tool.model import Op

_x = sympy.Symbol("x")
_y = sympy.Symbol("y")


class NoInverseError(ValueError):
    """``inverse`` was given an f whose equation x = f(y) does not have exactly one
    solution for y."""


def _range(sign: int, asymptote) -> sympy.Set:
    if sign < 0:
        return sympy.Interval.open(sympy.S.NegativeInfinity, asymptote)
    return sympy.Interval.open(asymptote, sympy.S.Infinity)


def _base(sign: int, q, point) -> sympy.Expr:
    # sign·b^x₀ + q = y₀, so b^x₀ = (y₀ − q)/sign, and the base is the positive root
    x0, y0 = point
    return (sympy.Rational(y0 - q) / sign) ** sympy.Rational(1, x0)


@functools.lru_cache(maxsize=256)  # solve is slow, and few h recur
def _inverse(f) -> sympy.Expr:
    roots = sympy.solve(sympy.Eq(_x, f.subs(_x, _y)), _y)
    if len(roots) != 1:
        raise NoInverseError(f"x = {f.subs(_x, _y)} has solutions {roots}")
    # the inverse of b^x lives on x > 0, where log(1/x) is −log x
    return sympy.expand_log(roots[0], force=True)


# What each move's op computes, so a move can be re-run on a student's own earlier
# values (follow-through) and the stored results checked against the maths.
OPS: dict[str, Op] = {
    "exp_range": lambda sign, asymptote: (_range(sign, asymptote),),
    # a horizontal asymptote through a point is the line at that point's y
    "asymptote_through": lambda point: (point[1],),
    # the point on f a distance d from the asymptote, on the side f is on
    "off_asymptote": lambda q, sign, distance: (q + sign * distance,),
    "base_from_point": lambda sign, q, point: (_base(sign, q, point),),
    "combine": lambda f, scale, shift: (sympy.expand(scale * f + shift),),
    "inverse": lambda f: (_inverse(f),),
    "swap": lambda point: ((point[1], point[0]),),
}
