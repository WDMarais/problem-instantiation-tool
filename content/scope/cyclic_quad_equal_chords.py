"""In-scope predicates (F1) for the problems in
``content.problems.cyclic_quad_equal_chords``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.cyclic_quad_equal_chords import cyclic_quad_equal_chords
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(cyclic_quad_equal_chords)
def cyclic_quad_equal_chords_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: five points on a circle at drawn positions, two angles given as
    whole degrees, and ED = DC given in the second part. The tutee chases three
    angles off the figure. In scope when the figure is the geometry the text states:
    the five points go round the circle in the order B, C, D, E, A with room between
    neighbours, the given angles are the drawn ones, and ED = DC on the drawing —
    checked from the positions alone, independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    b, c = p["b"], p["c"]
    if not (isinstance(b, int) and isinstance(c, int)):
        reasons.append(f"the givens {b!r}, {c!r} are not whole degrees")
        return reasons
    pos = p["pos"]
    order = "BCDEA"
    # anticlockwise gaps between neighbours, in degrees
    gaps = [(pos[order[(i + 1) % 5]] - pos[order[i]]) % 360 for i in range(5)]
    if not math.isclose(sum(gaps), 360):
        reasons.append(f"the points are not in the order {order} round the circle")
    if min(gaps) < 30:
        reasons.append(f"two neighbouring points are {min(gaps):g}° of arc apart")
    pt = {
        k: (math.cos(math.radians(v)), math.sin(math.radians(v)))
        for k, v in pos.items()
    }

    def angle(v: str, x: str, y: str) -> float:
        (vx, vy), (ax, ay), (bx, by) = pt[v], pt[x], pt[y]
        t = math.atan2(ay - vy, ax - vx) - math.atan2(by - vy, bx - vx)
        return abs(math.degrees(math.atan2(math.sin(t), math.cos(t))))

    if not math.isclose(angle("B", "E", "D"), b, abs_tol=1e-6):
        reasons.append(f"the drawn angle EBD is {angle('B', 'E', 'D'):.3f}°, not {b}°")
    if not math.isclose(angle("C", "B", "D"), c, abs_tol=1e-6):
        reasons.append(f"the drawn angle BCD is {angle('C', 'B', 'D'):.3f}°, not {c}°")
    if not math.isclose(math.dist(pt["E"], pt["D"]), math.dist(pt["D"], pt["C"])):
        reasons.append("ED and DC are not equal on the drawing")
    return reasons
