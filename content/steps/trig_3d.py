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


OPS = {
    "area_side": lambda area, side, angle: (area_side(area, side, angle),),
    "mast_height": lambda base, at, angle: (mast_height(base, at, angle),),
    "sin_from_height": lambda height, h, p, q, beta_deg: (
        sin_from_height(height, h, p, q, beta_deg),
    ),
    "angle_from_sin": lambda value, acute: (angle_from_sin(value, acute),),
}
