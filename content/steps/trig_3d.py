"""
Moves on a vertical mast over a horizontal triangle: a side of the triangle from
its area, the mast's height from that side and an angle, and the triangle's angle
back from numbers. Lengths and areas are letters (p, q) until the last move; the
angle comes out of a calculator, rounded to two decimals as the memo rounds it.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

import sympy

# plain symbols, as a typed answer parses ("2*q/(p*sin(alpha))"): a symbol with
# assumptions is a different symbol to sympy, and would never compare equal
P, Q = sympy.symbols("p q")
ALPHA = sympy.Symbol("alpha")
BETA = sympy.Symbol("beta")

# where the given angle β sits: at the ground point (a depression from the top, or
# an elevation from the ground, the same angle), or at the top of the mast
AT = ("depression", "elevation", "top")


class NoSuchAngleError(ValueError):
    """sin α is not in (0; 1), so no triangle has the numbers given."""


class UnknownAngleSiteError(ValueError):
    """The given angle's site is not one of ``AT``."""


def area_side(area, side, angle) -> sympy.Expr:
    """The other side about the angle, from area = ½·side·other·sin angle."""
    return 2 * area / (side * sympy.sin(angle))


def mast_height(base, at: str, angle) -> sympy.Expr:
    """The mast from the ground side and β: base·tan β when β is at the ground
    point, base / tan β when it is at the top."""
    if at in ("depression", "elevation"):
        return base * sympy.tan(angle)
    if at == "top":
        return base / sympy.tan(angle)
    raise UnknownAngleSiteError(at)


def sin_from_height(height, h, p, q, beta_deg) -> sympy.Expr:
    """sin α from height = h with the numbers in: the height is k / sin α, so
    sin α = k / h. β goes in as degrees."""
    k = sympy.simplify(height * sympy.sin(ALPHA))
    k = k.subs({P: p, Q: q, BETA: sympy.rad(beta_deg)})
    return k / h


def angle_from_sin(value, acute: bool) -> sympy.Rational:
    """α in degrees from sin α, acute or obtuse, to two decimals (half up)."""
    v = float(value)
    if not 0 < v < 1:
        raise NoSuchAngleError(v)
    first = sympy.deg(sympy.asin(sympy.Float(v, 30)))
    deg = first if acute else 180 - first
    q = Decimal(str(sympy.N(deg, 20))).quantize(Decimal("0.01"), ROUND_HALF_UP)
    return sympy.Rational(str(q))


# ── a point on a building: the foot's distance, a cosine-rule quadratic, then up ──
# Every length is rounded to two decimals as the memo rounds it, and the next move
# works from the rounded value, as the memo does.

# how the angle at the worker W ties it to the ground point: the obtuse angle
# between the building's top and the ground point (the source's), or the angle of
# elevation of W from the ground point
AT_W = ("obtuse_at_w", "elevation_of_w")


class NoPositiveRootError(ValueError):
    """The cosine-rule quadratic has no positive root, or two (ambiguous)."""


class PointOffBuildingError(ValueError):
    """The worker's height is not strictly between the foot and the top."""


def r2(x) -> sympy.Rational:
    """x to two decimals, half up, as an exact rational."""
    q = Decimal(str(sympy.N(x, 20))).quantize(Decimal("0.01"), ROUND_HALF_UP)
    return sympy.Rational(str(q))


def _rad(deg) -> sympy.Expr:
    return sympy.pi * sympy.Rational(deg) / 180


def base_from_elevation(height, elevation) -> sympy.Rational:
    """The ground distance to the foot: height / tan(elevation), to 2dp."""
    return r2(height / sympy.tan(_rad(elevation)))


def cosine_quadratic(adjacent, opposite, angle) -> tuple:
    """x² + b x + c = 0 for the unknown side x from opposite² = x² + adjacent²
    − 2·x·adjacent·cos(angle): b = −2·adjacent·cos(angle) and c = adjacent²
    − opposite², each to 2dp (c is exact when adjacent is whole)."""
    b = r2(-2 * adjacent * sympy.cos(_rad(angle)))
    c = r2(sympy.Rational(adjacent) ** 2 - sympy.Rational(opposite) ** 2)
    return b, c


def positive_root(b, c) -> sympy.Rational:
    """The one positive root of x² + b x + c = 0, to 2dp."""
    disc = b * b - 4 * c
    roots = [(-b + s * sympy.sqrt(disc)) / 2 for s in (1, -1)] if disc > 0 else []
    pos = [r for r in roots if float(r) > 0]
    if len(pos) != 1:
        raise NoPositiveRootError((b, c))
    return r2(pos[0])


def angle_in_right_triangle(at: str, given) -> sympy.Rational:
    """The angle at W in the vertical right triangle: 180° − the obtuse angle, or
    the elevation itself (an angle at the ground point)."""
    if at == "obtuse_at_w":
        return 180 - sympy.Rational(given)
    if at == "elevation_of_w":
        return sympy.Rational(given)
    raise UnknownAngleSiteError(at)


def rise_to_point(base, at: str, angle) -> sympy.Rational:
    """The worker's height above the foot, to 2dp: base / tan(angle at W), or
    base·tan(elevation of W)."""
    if at == "obtuse_at_w":
        return r2(base / sympy.tan(_rad(angle)))
    if at == "elevation_of_w":
        return r2(base * sympy.tan(_rad(angle)))
    raise UnknownAngleSiteError(at)


def below_top(height, rise) -> sympy.Rational:
    """The worker's distance below the top."""
    if not 0 < rise < height:
        raise PointOffBuildingError((height, rise))
    return sympy.Rational(height) - rise


OPS = {
    "base_from_elevation": lambda height, elevation: (
        base_from_elevation(height, elevation),
    ),
    "cosine_quadratic": lambda adjacent, opposite, angle: cosine_quadratic(
        adjacent, opposite, angle
    ),
    "positive_root": lambda b, c: (positive_root(b, c),),
    "angle_in_right_triangle": lambda at, given: (angle_in_right_triangle(at, given),),
    "rise_to_point": lambda base, at, angle: (rise_to_point(base, at, angle),),
    "below_top": lambda height, rise: (below_top(height, rise),),
    "area_side": lambda area, side, angle: (area_side(area, side, angle),),
    "mast_height": lambda base, at, angle: (mast_height(base, at, angle),),
    "sin_from_height": lambda height, h, p, q, beta_deg: (
        sin_from_height(height, h, p, q, beta_deg),
    ),
    "angle_from_sin": lambda value, acute: (angle_from_sin(value, acute),),
}
