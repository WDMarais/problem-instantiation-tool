"""In-scope predicates (F1) for the problems in
``content.problems.trig_half_angle_show``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.trig_half_angle_show import trig_half_angle_show
from content.scope import in_scope_of
from content.scope._shared import _CAC_FN
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(trig_half_angle_show)
def trig_half_angle_show_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: F(φ) = ±√((cos 2θ ± 1)/2) to show without a calculator. The
    tutee reduces φ to its reference angle, takes the co-ratio, and roots a
    double-angle identity. In scope when the statement is true (checked
    numerically from the printed numbers), φ is past 90° so the reduction is a
    move, and θ is acute so the root is the positive one — independently of the
    generator."""
    p = instance.params
    reasons = []
    phi, theta = p["phi"], p["theta"]
    if not 90 < phi < 360 or phi % 90 == 0:
        reasons.append(f"φ = {phi}° needs no reduction or lies on an axis")
    if not 0 < theta < 90:
        reasons.append(f"θ = {theta}° is not acute")
    lhs = _CAC_FN[p["fn"]](math.radians(phi))
    c = math.cos(math.radians(2 * theta))
    rhs = p["sign"] * math.sqrt((1 + c) / 2 if p["co"] == "cos" else (1 - c) / 2)
    if not math.isclose(lhs, rhs, abs_tol=1e-12):
        reasons.append(f"{p['fn']} {phi}° = {lhs:.6f}, but the right side is {rhs:.6f}")
    return reasons
