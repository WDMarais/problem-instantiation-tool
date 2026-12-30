"""
Steps on points and straight lines (analytical geometry).

A point is an ``(x, y)`` pair of ints or SymPy Rationals. Results keep the inputs'
arithmetic: two int points give an int squared distance, not a SymPy Integer, so a
generator that stored an int before still stores one.

Each step raises a named error on a figure it cannot answer (a vertical line has no
gradient, parallel lines no angle between them) rather than returning something
quietly wrong. Guaranteeing the figure avoids those is the construction's job.
"""

from __future__ import annotations

import math

import sympy

from problem_instantiation_tool.model import Op


class DegenerateLineError(ValueError):
    """The step needs a line the given points or gradients do not make: two equal
    points, a vertical line where a gradient is needed, or parallel lines where an
    angle between them is."""


def gradient(p, q) -> sympy.Rational:
    """The gradient of the line through ``p`` and ``q``."""
    (x1, y1), (x2, y2) = p, q
    if x1 == x2:
        raise DegenerateLineError(f"{p} and {q} lie on a vertical line: no gradient")
    return sympy.Rational(y2 - y1, x2 - x1)


def distance_sq(p, q):
    """The squared distance from ``p`` to ``q``."""
    (x1, y1), (x2, y2) = p, q
    return (x2 - x1) ** 2 + (y2 - y1) ** 2


def length(p, q) -> sympy.Expr:
    """The distance from ``p`` to ``q``, exact (surd form where it is one)."""
    return sympy.sqrt(distance_sq(p, q))


def midpoint(p, q) -> tuple[sympy.Rational, sympy.Rational]:
    (x1, y1), (x2, y2) = p, q
    return sympy.Rational(x1 + x2, 2), sympy.Rational(y1 + y2, 2)


def intercept(m, p) -> sympy.Rational:
    """c in y = mx + c for the line with gradient ``m`` through ``p``."""
    x, y = p
    return y - m * x


def x_intercept(m, c) -> sympy.Rational:
    """Where y = mx + c cuts the x-axis."""
    if m == 0:
        raise DegenerateLineError(f"y = {c} is horizontal: it never cuts the x-axis")
    return -sympy.Rational(c) / m


def perpendicular(m) -> sympy.Rational:
    """The gradient perpendicular to ``m``."""
    if m == 0:
        raise DegenerateLineError("the perpendicular to a horizontal line is vertical")
    return -1 / m


def inclination(m) -> float:
    """The angle of inclination of a line with gradient ``m``, in degrees, in
    [0°; 180°): the angle it makes with the positive x-axis."""
    theta = math.degrees(math.atan(float(m)))
    return theta + 180 if theta < 0 else theta


def acute_angle(m1, m2) -> float:
    """The acute (or right) angle between lines with gradients ``m1`` and ``m2``,
    in degrees, through their inclinations."""
    if m1 == m2:
        raise DegenerateLineError(f"gradients {m1} and {m2}: the lines are parallel")
    return acute_between(inclination(m1), inclination(m2))


def acute_between(theta1: float, theta2: float) -> float:
    """The acute (or right) angle between lines inclined at ``theta1`` and
    ``theta2`` degrees. Taking the inclinations as printed (rounded) keeps a memo's
    subtraction true to its own figures."""
    raw = abs(theta1 - theta2)
    return raw if raw <= 90 else 180 - raw


def meet(m1, c1, m2, c2) -> tuple[sympy.Rational, sympy.Rational]:
    """Where y = m1·x + c1 meets y = m2·x + c2: equate the right-hand sides."""
    if m1 == m2:
        raise DegenerateLineError(f"gradients {m1} and {m2}: the lines never meet")
    x = sympy.Rational(c2 - c1) / (m1 - m2)
    return x, m1 * x + c1


_x = sympy.Symbol("x")

# The same steps as an op catalogue (``OPS``) the problem models' moves name
# (``problem_instantiation_tool.model``): a move's resolved inputs come in as
# keyword arguments, one value per result goes out. A line in a model is the
# expression mx + c in x, as in ``content.steps.parabola``.
OPS: dict[str, Op] = {
    "gradient": lambda p, q: (gradient(p, q),),
    "perpendicular": lambda m: (perpendicular(m),),
    "intercept": lambda m, point: (intercept(m, point),),
    "line": lambda m, c: (m * _x + c,),
    "distance_sq": lambda p, q: (distance_sq(p, q),),
    "midpoint": lambda p, q: (midpoint(p, q),),
    "length": lambda p, q: (length(p, q),),
    # where y = mx + c cuts the x-axis, as a point
    "x_intercept": lambda m, c: ((x_intercept(m, c), 0),),
    "y_at": lambda m, c, x: (m * x + c,),
    # where the line with gradient m through a point meets the x-axis: its x, and
    # the point (x; 0)
    "meets_x_axis": lambda m, point: (
        (x0 := x_intercept(m, intercept(m, point))),
        (x0, 0),
    ),
    # the other end of a segment from its midpoint and one end: 2·mid − end
    "other_end": lambda mid, end: (2 * mid[0] - end[0], 2 * mid[1] - end[1]),
    # the fourth vertex of a parallelogram, opposite ``corner``: p + q − corner
    "opposite_vertex": lambda corner, p, q: (
        p[0] + q[0] - corner[0],
        p[1] + q[1] - corner[1],
    ),
    # a line's inclination, to 2 dp as a memo prints it, and the acute angle
    # between two lines from those printed inclinations
    "inclination": lambda m: (round(inclination(m), 2),),
    "angle_between_inclinations": lambda theta1, theta2: (
        round(acute_between(theta1, theta2), 2),
    ),
    # the midpoint as its two coordinates, each graded on its own
    "midpoint_coords": lambda p, q: midpoint(p, q),
    # a right-angled triangle's area from its two legs: ½ × leg × leg
    "right_triangle_area": lambda leg1, leg2: (leg1 * leg2 / 2,),
    # any triangle's area from a side and the height onto it: ½ × base × height
    "triangle_area": lambda base, height: (sympy.expand(base * height / 2),),
    # the angle at the centre, twice the angle at the circumference on the same
    # arc, from that angle as printed (2 dp)
    "angle_at_centre": lambda inscribed: (round(2 * inscribed, 2),),
    # where two lines y = mx + c meet, as its two coordinates
    "meet_coords": lambda m1, c1, m2, c2: meet(m1, c1, m2, c2),
    # two coordinates as one point
    "point": lambda x, y: ((x, y),),
    # a point's two coordinates, each its own result
    "coords": lambda point: (point[0], point[1]),
    # the point on y = mx + c at x, as its two coordinates
    "on_line_at": lambda m, c, x: (x, m * x + c),
    # a parallelogram's area: a side times the perpendicular height onto it
    "base_times_height": lambda base, height: (sympy.expand(base * height),),
}
