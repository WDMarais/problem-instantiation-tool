"""In-scope predicates (F1) for the problems in
``content.problems.perpendicular_foot``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.perpendicular_foot import perpendicular_foot
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

_PERP_FOOT_BOUND = 6  # perpendicular_foot places the foot on the lattice in [−6, 6]


@in_scope_of(perpendicular_foot)
def perpendicular_foot_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a line L: A·x + B·y + C = 0 and a point P(px, py). The foot of the
    perpendicular is F = P − t·(A, B) with t = (A·px + B·py + C)/(A² + B²). Re-derive t
    from the shown coefficients and demand a genuinely oblique L (A, B ≠ 0, else the
    taught −A/B gradient step is undefined) and a foot that lands on the integer lattice
    within band — a naive draw (P not stepped along the normal) leaves an off-lattice
    foot the tutee cannot reach cleanly."""
    p = instance.params
    A, B, C = p["A"], p["B"], p["C"]
    px, py = p["px"], p["py"]
    reasons: list[str] = []

    if A == 0 or B == 0:
        reasons.append(
            f"line A={A}, B={B} is not oblique: the −A/B gradient method is undefined"
        )
        return reasons

    denom = A * A + B * B
    num = A * px + B * py + C
    if num % denom != 0:
        reasons.append(
            f"foot lands off the lattice: t = ({num})/({denom}) is not an integer"
        )
        return reasons
    fx, fy = px - (num // denom) * A, py - (num // denom) * B
    if abs(fx) > _PERP_FOOT_BOUND or abs(fy) > _PERP_FOOT_BOUND:
        reasons.append(f"foot ({fx}, {fy}) exceeds magnitude band {_PERP_FOOT_BOUND}")
    if fx != p["foot_x"] or fy != p["foot_y"]:
        reasons.append(
            f"recovered foot ({fx}, {fy}) disagrees with stored "
            f"({p['foot_x']}, {p['foot_y']})"
        )
    return reasons
