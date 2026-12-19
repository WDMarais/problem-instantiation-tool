"""In-scope predicates (F1) for the problems in
``content.problems.circle_common_tangent``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.circle_common_tangent import circle_common_tangent
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(circle_common_tangent)
def circle_common_tangent_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the small circle x² + y² = r² about O, D(p; y_D) on it with its
    quadrant, E the midpoint of DF, and the large circle's centre G(t; 0). The
    tutee picks p by the quadrant, doubles E − D for F, takes DF through D and E,
    finds t where the perpendicular to DF at F meets the x-axis, writes the large
    circle from GF², and slides the small circle to touch it inside. In scope
    when D is on the small circle off both axes, DF is the tangent at D (⊥ OD),
    neither upright nor level, t is a whole number, DF passes between O and G,
    the large radius is more than the small one (else no inside touching) and at
    most five times it (the diagram) — checked independently of the generator."""
    p = instance.params
    n, (dx, dy), (ex, ey) = p["small_r_sq"], (p["p"], p["D_y"]), (p["E_x"], p["E_y"])
    reasons: list[str] = []
    if dx * dx + dy * dy != n:
        reasons.append(f"D({dx}; {dy}) is not on x² + y² = {n}")
    if dx == 0 or dy == 0:
        reasons.append("D is on an axis: no quadrant picks p")
    fx, fy = 2 * ex - dx, 2 * ey - dy
    if (fx - dx) * dx + (fy - dy) * dy != 0:
        reasons.append("DF is not perpendicular to OD: not the tangent at D")
    if fx == dx or fy == dy:
        reasons.append("DF is upright or level")
        return reasons
    m = sympy.Rational(fy - dy, fx - dx)
    t = fx + fy * m  # (0 − y_F)/(t − x_F) = −1/m
    if not t.is_integer:
        reasons.append(f"t = {t} is not a whole number")

    def side(x, y):  # which side of DF a point is on
        return (y - dy) - m * (x - dx)

    if side(0, 0) * side(t, 0) >= 0:
        reasons.append("DF does not pass between O and G")
    big = (fx - t) ** 2 + fy**2
    if not n < big <= 25 * n:
        reasons.append(f"R² = {big} is not between r² = {n} and 25r²")
    return reasons
