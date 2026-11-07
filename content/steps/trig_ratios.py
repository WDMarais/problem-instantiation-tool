"""
Moves on one angle's ratios: the quadrant from an interval and a sign, the other
ratio by Pythagoras, the double angles, and reduction of an angle past 360°. All
values are exact (SymPy rationals and surds); angles are whole degrees.
"""

from __future__ import annotations

import sympy


class QuadrantNotFixedError(ValueError):
    """The interval holds no quadrant, or more than one, where the given ratio has
    the given sign, so the sign does not pin the angle down."""


class NotAQuarterTurnError(ValueError):
    """A reduction's base angle is not a whole number of quarter turns."""


# quadrant → (sign of cos, sign of sin); quadrant k spans (90(k−1)°; 90k°)
SIGNS = {1: (1, 1), 2: (-1, 1), 3: (-1, -1), 4: (1, -1)}


def quadrant(fn: str, value, lo: int, hi: int) -> int:
    """The one quadrant in (lo°; hi°) where fn (sin or cos) has value's sign; an
    interval past 360° counts its quadrants round again."""
    sign = 1 if value > 0 else -1
    found = set()
    for start in range(lo, hi, 90):
        q = (start // 90) % 4 + 1
        c, s = SIGNS[q]
        if (s if fn == "sin" else c) == sign:
            found.add(q)
    if len(found) != 1:
        raise QuadrantNotFixedError(f"{fn} = {value} on ({lo}°; {hi}°)")
    return found.pop()


def other_ratio(fn: str, value, quad: int) -> sympy.Expr:
    """sin from cos or cos from sin: ±√(1 − value²), signed by the quadrant."""
    c, s = SIGNS[quad]
    sign = s if fn == "cos" else c
    return sign * sympy.sqrt(1 - sympy.nsimplify(value) ** 2)


def sin_double(s, c) -> sympy.Expr:
    """sin 2θ = 2 sin θ cos θ."""
    return sympy.nsimplify(2 * s * c)


def cos_double(s, c) -> sympy.Expr:
    """cos 2θ = cos²θ − sin²θ."""
    return sympy.nsimplify(c**2 - s**2)


def drop_turns(base: int) -> int:
    """The base angle less whole turns: in [0°; 360°)."""
    return base % 360


def reduce_quarter(fn: str, base: int, sign: int, s, c) -> sympy.Expr:
    """fn(base° + sign·θ) for a base that is a whole number of quarter turns, by
    the compound-angle expansion with the base's exact sin and cos."""
    if base % 90:
        raise NotAQuarterTurnError(f"{base}°")
    rad = sympy.pi * sympy.Rational(base, 180)
    cb, sb = sympy.cos(rad), sympy.sin(rad)
    sx, cx = sign * s, c  # sin(sign·θ), cos(sign·θ)
    if fn == "sin":
        return sympy.nsimplify(sb * cx + cb * sx)
    return sympy.nsimplify(cb * cx - sb * sx)


def radius(x: int, y: int) -> sympy.Expr:
    """r = √(x² + y²) for a point (x; y) on the terminal arm."""
    return sympy.sqrt(x**2 + y**2)


def point_ratio(fn: str, x: int, y: int, r) -> sympy.Expr:
    """sin = y/r, cos = x/r for a point on the terminal arm."""
    return sympy.nsimplify((y if fn == "sin" else x) / sympy.nsimplify(r))


def compound(fn: str, op: int, sa, ca, sb, cb) -> sympy.Expr:
    """fn(A + op·B): sin(A ± B) = sin A cos B ± cos A sin B, cos(A ± B) =
    cos A cos B ∓ sin A sin B."""
    if fn == "sin":
        return sympy.nsimplify(sa * cb + op * ca * sb)
    return sympy.nsimplify(ca * cb - op * sa * sb)


OPS = {
    "quadrant": lambda fn, value, lo, hi: (quadrant(fn, value, lo, hi),),
    "other_ratio": lambda fn, value, quad: (other_ratio(fn, value, quad),),
    "sin_double": lambda s, c: (sin_double(s, c),),
    "cos_double": lambda s, c: (cos_double(s, c),),
    "drop_turns": lambda base: (drop_turns(base),),
    "radius": lambda x, y: (radius(x, y),),
    "point_ratio": lambda fn, x, y, r: (point_ratio(fn, x, y, r),),
    "compound": lambda fn, op, sa, ca, sb, cb: (compound(fn, op, sa, ca, sb, cb),),
    "reduce_quarter": lambda fn, base, sign, s, c: (
        reduce_quarter(fn, base, sign, s, c),
    ),
}
