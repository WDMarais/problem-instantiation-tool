"""In-scope predicates (F1) for the problems in
``content.problems.cyclic_quad_equal_chords``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.cyclic_quad_equal_chords import cyclic_quad_equal_chords
from content.scope import in_scope_of
from content.scope._shared import angle_at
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

    if not math.isclose(angle_at(pt, "B", "E", "D"), b, abs_tol=1e-6):
        reasons.append(
            f"the drawn angle EBD is {angle_at(pt, 'B', 'E', 'D'):.3f}°, not {b}°"
        )
    if not math.isclose(angle_at(pt, "C", "B", "D"), c, abs_tol=1e-6):
        reasons.append(
            f"the drawn angle BCD is {angle_at(pt, 'C', 'B', 'D'):.3f}°, not {c}°"
        )
    if not math.isclose(math.dist(pt["E"], pt["D"]), math.dist(pt["D"], pt["C"])):
        reasons.append("ED and DC are not equal on the drawing")
    return reasons
