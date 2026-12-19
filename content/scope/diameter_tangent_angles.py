"""In-scope predicates (F1) for the problems in
``content.problems.diameter_tangent_angles``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.diameter_tangent_angles import diameter_tangent_angles
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(diameter_tangent_angles)
def diameter_tangent_angles_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a circle with centre O, the diameter PF, the tangent at F, M on it
    with MO cutting the circle at L, the chord PL, and P̂ in whole degrees. The
    tutee finds Ô₂ = LÔF and M̂ with reasons. In scope when the figure is the
    geometry the text states and the answers are the drawn angles: PF is a
    diameter, OL produced meets the tangent at F on L's side with L between M and
    O, M is on the page (within 2,5 radii of O) and clear of L (0,3 radii), and P̂,
    Ô₂ and M̂ as drawn are the given and the two answers — checked from the
    positions alone, rebuilding M by intersection, independently of the
    generator."""
    p = instance.params
    reasons: list[str] = []
    theta = p["theta"]
    if not isinstance(theta, int):
        reasons.append(f"the given {theta!r} is not a whole number of degrees")
        return reasons
    pt = {
        k: (math.cos(math.radians(v)), math.sin(math.radians(v)))
        for k, v in p["pos"].items()
    }
    pt["O"] = (0.0, 0.0)
    (fx, fy), (lx, ly) = pt["F"], pt["L"]
    if not math.isclose(math.dist(pt["P"], pt["F"]), 2.0):
        reasons.append("PF is not a diameter")
        return reasons
    # M = t·L on the line OL, with (M − F)·F = 0 (the tangent at F is ⟂ OF)
    along = lx * fx + ly * fy
    if along <= 1e-9:
        reasons.append("OL produced never meets the tangent at F on L's side")
        return reasons
    t = 1.0 / along  # OM in radii (F is a unit vector)
    pt["M"] = (t * lx, t * ly)
    if t > 2.5:
        reasons.append(f"M is {t:.2f} radii from O, off the page")
    if t - 1 < 0.3:
        reasons.append(f"M is {t - 1:.2f} radii from L, too close for the letters")

    def angle(v: str, x: str, y: str) -> float:
        (vx, vy), (ax, ay), (bx, by) = pt[v], pt[x], pt[y]
        u = math.atan2(ay - vy, ax - vx) - math.atan2(by - vy, bx - vx)
        return abs(math.degrees(math.atan2(math.sin(u), math.cos(u))))

    drawn = {
        "theta": angle("P", "L", "F"),
        "answer_central": angle("O", "L", "F"),
        "answer_tangent": angle("M", "O", "F"),
    }
    for key, want in drawn.items():
        got = float(p[key])
        if not math.isclose(got, want, abs_tol=1e-6):
            reasons.append(f"{key} is {got:g}° but the drawing has {want:.3f}°")
    if not math.isclose(angle("F", "M", "O"), 90, abs_tol=1e-6):
        reasons.append("MF is not the tangent at F")
    return reasons
