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
    # f = ±b^x + q flattens out towards y = q, the term without x
    "asymptote_of": lambda f: (sympy.sympify(f).as_independent(_x)[0],),
    "image_of": lambda f, domain: (image_of(f, domain),),
    "real_root": lambda f: (real_root(f),),
    "log_inverse": lambda f: (log_inverse(f),),
    # the gap between two graphs at one x, whichever is on top
    "vertical_distance": lambda y1, y2: (abs(y1 - y2),),
}


class NotOneRootError(ValueError):
    """``real_root`` was given an f that is 0 at no real x, or at more than one."""


def real_root(f) -> sympy.Expr:
    """The one real x where f = 0 (over the complex numbers b^x = c has more)."""
    roots = sympy.solveset(sympy.sympify(f), _x, sympy.S.Reals)
    if not isinstance(roots, sympy.FiniteSet) or len(roots) != 1:
        raise NotOneRootError(f"{f} = 0 has real roots {roots}")
    (root,) = roots
    return root


def log_inverse(f) -> sympy.Expr:
    """f = b^x: swapping gives x = b^y, so y = log_b x. (``inverse`` solves over the
    complex numbers, where x = (1/4)^y has a second branch.)"""
    f = sympy.sympify(f)
    if not (isinstance(f, sympy.Pow) and f.exp == _x and not f.base.has(_x)):
        raise NoInverseError(f"{f} is not b^x")
    return sympy.log(_x) / sympy.log(f.base)


def image_of(f, domain: sympy.Interval) -> sympy.Interval:
    """The values a monotone f takes on an interval: its ends map to the image's
    ends, each closed where the domain's end is, swapped when f decreases."""
    f = sympy.sympify(f)
    lo, hi = f.subs(_x, domain.inf), f.subs(_x, domain.sup)
    if lo <= hi:
        return sympy.Interval(lo, hi, domain.left_open, domain.right_open)
    return sympy.Interval(hi, lo, domain.right_open, domain.left_open)
