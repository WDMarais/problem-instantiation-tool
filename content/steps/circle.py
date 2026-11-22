"""
Steps on a circle (analytical geometry), as an op catalogue (``OPS``) the problem
models' moves name (``problem_instantiation_tool.model``).

A circle's equation is the "= 0" side as an expression in x and y: the general
form x² + y² + Dx + Ey + F, or (x − a)² + (y − b)² − r² from its centre and
radius. Those are the same circle, so moves that produce different forms can
still be compared. Points are ``(x, y)`` pairs. The straight-line steps a circle
question also takes (a radius's gradient, the tangent perpendicular to it) are
``content.steps.lines``; the op names of the two catalogues do not overlap, so a
model uses ``{**lines.OPS, **circle.OPS}``.
"""

from __future__ import annotations

import math

import sympy

from problem_instantiation_tool.model import Op

_x, _y = sympy.symbols("x y")


class NotACircleError(ValueError):
    """``complete_square`` was given an equation that is not x² + y² + Dx + Ey + F
    with a positive radius squared."""


def _complete_square(equation) -> tuple:
    poly = sympy.Poly(sympy.expand(equation), _x, _y)
    if poly.coeff_monomial(_x**2) != 1 or poly.coeff_monomial(_y**2) != 1:
        raise NotACircleError(f"{equation}: x² and y² do not both have coefficient 1")
    if poly.coeff_monomial(_x * _y) != 0:
        raise NotACircleError(f"{equation}: an xy term")
    d, e = poly.coeff_monomial(_x), poly.coeff_monomial(_y)
    f = poly.coeff_monomial(1)
    h, k = -d / sympy.Integer(2), -e / sympy.Integer(2)
    radius_sq = h**2 + k**2 - f
    if radius_sq <= 0:
        raise NotACircleError(f"{equation}: radius squared {radius_sq}")
    return h, k, radius_sq


class OnTheCircleError(ValueError):
    """``inside_or_outside`` was given a point exactly on the circle, so neither
    answer is right."""


def _inside_or_outside(distance, radius) -> str:
    gap = sympy.sympify(distance) - sympy.sympify(radius)
    if gap == 0:
        raise OnTheCircleError(f"distance {distance} equals the radius {radius}")
    return "outside" if gap > 0 else "inside"


def _base_angle(apex, p, q) -> float:
    # ∠ at p (or q) in the isosceles triangle apex-p-t, with t on the ray from the
    # apex through q at the same distance as p: (180° − ∠p·apex·q) / 2, to 2 dp
    ux, uy = p[0] - apex[0], p[1] - apex[1]
    wx, wy = q[0] - apex[0], q[1] - apex[1]
    cos_apex = (ux * wx + uy * wy) / (math.hypot(ux, uy) * math.hypot(wx, wy))
    angle_apex = math.degrees(math.acos(max(-1.0, min(1.0, cos_apex))))
    return round((180.0 - angle_apex) / 2.0, 2)


class NotTwoPointsError(ValueError):
    """A line or second circle was meant to cross a circle at two points with a
    y = mx + c line through them, and does not (it misses, touches, or the line
    is vertical)."""


def _meets_line(circle, m, c) -> frozenset:
    xs = sympy.solve(sympy.expand(circle.subs(_y, m * _x + c)), _x)
    if len(xs) != 2 or not all(x.is_real for x in xs):
        raise NotTwoPointsError(f"y = {m}x + {c} meets {circle} = 0 at x in {xs}")
    return frozenset(xs)


def _common_chord(circle, a, c) -> tuple:
    # the circle on diameter AC is (x − x_A)(x − x_C) + (y − y_A)(y − y_C) = 0;
    # the two equations' difference is the line through both crossing points
    other = (_x - a[0]) * (_x - c[0]) + (_y - a[1]) * (_y - c[1])
    diff = sympy.Poly(sympy.expand(circle - other), _x, _y)
    py, px = diff.coeff_monomial(_y), diff.coeff_monomial(_x)
    if py == 0:
        raise NotTwoPointsError(f"the chord of {circle} and {other} is vertical")
    return -px / py, -diff.coeff_monomial(1) / py


class NotInsideError(ValueError):
    """``touch_internally`` was given a circle that is not smaller than the one it
    should touch from inside."""


def _touch_internally(centre_x, big, small) -> tuple:
    gap = sympy.simplify(big - small)
    if not gap > 0:
        raise NotInsideError(f"radius {small} does not fit inside radius {big}")
    return centre_x - gap, centre_x + gap


class NoUniqueHeightError(ValueError):
    """``centre_height`` found no root, or more than one, that makes a real figure:
    the centre above the x-axis, the half-chord and the radius positive."""


def _centre_height(below, k) -> sympy.Integer:
    # the radius to the circle's lowest point (p; below) is q − below, the
    # half-chord AD is q − k and the centre is q above D:
    # (q − below)² = (q − k)² + q²  (Pythagoras in the triangle AMD)
    q = sympy.Symbol("q")
    roots = sympy.solve(sympy.expand((q - below) ** 2 - (q - k) ** 2 - q**2), q)
    real = [r for r in roots if r.is_real and r > 0 and r - k > 0 and r - below > 0]
    if len(real) != 1:
        raise NoUniqueHeightError(f"below={below}, k={k}: roots {roots}")
    return real[0]


OPS: dict[str, Op] = {
    # where a line y = mx + c cuts the circle: the x of each point, then which is
    # which by the side the figure says
    "meets_line": lambda circle, m, c: (_meets_line(circle, m, c),),
    "pick_x": lambda xs, side: ((min if side == "left" else max)(xs),),
    "other_x": lambda xs, x: (next(iter(xs - {x})),),
    # the far end of the diameter through a point: the centre is its midpoint
    "diameter_end": lambda centre, point: (
        2 * centre[0] - point[0],
        2 * centre[1] - point[1],
    ),
    # the line through the two points where the circle meets the circle on AC
    "common_chord": lambda circle, a, c: _common_chord(circle, a, c),
    # (x − a)² + (y − b)² ± k = r² with k > 0: +k takes from r², −k adds to it
    "constant_effect": lambda sign: ("smaller" if sign > 0 else "larger",),
    # a tangent is perpendicular to the radius at its point of contact
    "tangent_radius_angle": lambda: (sympy.Integer(90),),
    "grow_radius": lambda radius, by: (radius + by,),
    # where a point lies against a circle, by its distance from the centre
    "inside_or_outside": lambda distance, radius: (
        _inside_or_outside(distance, radius),
    ),
    # two radii make an isosceles triangle: its base angle from the apex angle
    "isosceles_base_angle": lambda apex, p, q: (_base_angle(apex, p, q),),
    # the centre and radius squared from the general form, completing the square
    # in x and in y
    "complete_square": _complete_square,
    "radius": lambda radius_sq: (sympy.sqrt(radius_sq),),
    # slide a circle along the x-axis until it touches a larger one, centred on
    # the axis at x = centre_x, from inside: the centres are big − small apart,
    # so it ends centred at x = centre_x ∓ (big − small)
    "touch_internally": lambda centre_x, big, small: _touch_internally(
        centre_x, big, small
    ),
    # the circle with this centre and radius squared, as its "= 0" side
    "write_circle": lambda centre, radius_sq: (
        (_x - centre[0]) ** 2 + (_y - centre[1]) ** 2 - radius_sq,
    ),
    # the centre's height q from the lowest point's y and the half-chord q − k
    "centre_height": lambda below, k: (_centre_height(below, k),),
    # the gap between the y-axis and a circle of this radius once its centre has
    # moved ``shift`` along the x-axis (negative: to the left)
    "shift_gap": lambda centre_x, radius, shift: (abs(centre_x + shift) - radius,),
    # the angle at the point where two tangents below the circle meet: the one
    # from the left touch point is inclined at beta, the right one at alpha
    "apex_angle": lambda alpha, beta: (round(beta - alpha, 2),),
}
