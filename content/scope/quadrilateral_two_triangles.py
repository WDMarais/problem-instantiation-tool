"""In-scope predicates (F1) for the problems in
``content.problems.quadrilateral_two_triangles``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.quadrilateral_two_triangles import quadrilateral_two_triangles
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(quadrilateral_two_triangles)
def quadrilateral_two_triangles_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the quadrilateral ABCD of two triangles on AC, with AB, BC
    (right-angled at B), AD and angle DAC. The tutee finds angle BAC, BD and the
    distance from D to AC. In scope when the three sides are whole centimetres 5
    to 20 and the angle a whole number of degrees 20 to 80, and angle BAD (BAC +
    DAC) is under 180°, so BD crosses a quadrilateral rather than a reflex corner
    at A — checked in floats, independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    sides = {k: p[k] for k in ("ab", "bc", "ad")}
    if not all(isinstance(v, int) and not isinstance(v, bool) for v in sides.values()):
        return [f"sides {sides} are not whole centimetres"]
    if not isinstance(p["dac"], int):
        return [f"angle DAC = {p['dac']!r} is not a whole number of degrees"]
    for k, v in sides.items():
        if not 5 <= v <= 20:
            reasons.append(f"{k.upper()} = {v} cm outside 5 to 20")
    if not 20 <= p["dac"] <= 80:
        reasons.append(f"angle DAC = {p['dac']}° outside 20° to 80°")
    bad = math.degrees(math.atan(p["bc"] / p["ab"])) + p["dac"]
    if bad >= 180:
        reasons.append(f"angle BAD = {bad:.1f}°: A is a reflex corner")
    return reasons
