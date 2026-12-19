"""In-scope predicates (F1) for the problems in
``content.problems.circle_perpendicular_tangents``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

import sympy

from content.problems.circle_perpendicular_tangents import circle_perpendicular_tangents
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(circle_perpendicular_tangents)
def circle_perpendicular_tangents_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the centre M, P on the circle, R(d; y_R) with the sign of d, and
    the diameter PL. The tutee doubles M − P for L, takes the tangent at P ⊥ MP,
    shows the equation from r² = MP², solves y = y_R in it for d, subtracts the
    inclinations of LP and LR for L̂, and shows the tangents at P and R are
    perpendicular. In scope when R is on the circle, MR ⊥ MP (else PT ⊥ RT is
    false), y = y_R meets the circle at one x of each sign (so the sign picks d),
    MP, LP and LR are neither upright nor level, L is off the x-axis, and the
    x-intercepts of LP and LR lie within 3r of M (the diagram)."""
    p = instance.params
    (a, b), (px, py) = (p["a"], p["b"]), (p["P_x"], p["P_y"])
    d, ry = p["d_shown"], p["R_y"]
    reasons: list[str] = []
    r_sq = (px - a) ** 2 + (py - b) ** 2
    if (d - a) ** 2 + (ry - b) ** 2 != r_sq:
        reasons.append(f"R({d}; {ry}) is not on the circle")
    if (px - a) * (d - a) + (py - b) * (ry - b) != 0:
        reasons.append("MR is not perpendicular to MP: the tangents are not")
    gap = r_sq - (ry - b) ** 2
    root = math.isqrt(gap) if gap >= 0 else -1
    if root * root != gap or not (a - root) * (a + root) < 0:
        reasons.append(f"y = {ry} does not meet the circle once each side of x = 0")
    if (d > 0) != (d == a + root):
        reasons.append("the printed sign of d does not pick R")
    lx, ly = 2 * a - px, 2 * b - py
    for name, (qx, qy) in (("P", (px, py)), ("R", (d, ry))):
        if qx == lx or qy == ly:
            reasons.append(f"L{name} is upright or level")
            continue
        grad = sympy.Rational(qy - ly, qx - lx)
        x0 = lx - ly / grad
        if (x0 - a) ** 2 + b**2 > 9 * r_sq:
            reasons.append(f"L{name} cuts the x-axis more than 3r from M")
    if px == a or py == b:
        reasons.append("MP is upright or level: no tangent gradient")
    if ly == 0:
        reasons.append("L is on the x-axis")
    return reasons
