"""In-scope predicates (F1) for the problems in
``content.problems.right_triangle_circumcentre``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.right_triangle_circumcentre import right_triangle_circumcentre
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(right_triangle_circumcentre)
def right_triangle_circumcentre_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the vertices L, S and N, with the right angle at L. The tutee
    finds SL, SN's gradient and inclination θ, LN̂S from the inclinations of LN and
    SN, the line through L parallel to SN, the area from the legs, P as the
    midpoint of the diameter SN, and LP̂S as twice LN̂S. In scope when the vertices
    are lattice points within the diagram's reach of 9, the angle at L is exactly
    90° (else neither the area nor P follows), and LN and SN each have a gradient
    and an inclination that is not 0 (so θ and LN̂S are angles with the x-axis)."""
    p = instance.params
    pts = {name: p[name] for name in ("L", "S", "N")}
    reasons: list[str] = []
    for name, (x, y) in pts.items():
        if not (isinstance(x, int) and isinstance(y, int)):
            reasons.append(f"{name} is not a lattice point")
        elif max(abs(x), abs(y)) > 9:
            reasons.append(f"{name} lies outside the diagram")
    (lx, ly), (sx, sy), (nx, ny) = pts["L"], pts["S"], pts["N"]
    if (lx, ly) in ((sx, sy), (nx, ny)) or (sx, sy) == (nx, ny):
        reasons.append("two vertices coincide")
    elif (sx - lx) * (nx - lx) + (sy - ly) * (ny - ly) != 0:
        reasons.append("the angle at L is not 90°")
    for name, (x1, y1), (x2, y2) in (
        ("LN", (lx, ly), (nx, ny)),
        ("SN", (sx, sy), (nx, ny)),
    ):
        if x1 == x2 or y1 == y2:
            reasons.append(f"{name} is upright or level")
    return reasons
