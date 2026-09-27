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
