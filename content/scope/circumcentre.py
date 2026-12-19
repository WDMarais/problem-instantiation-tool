"""In-scope predicates (F1) for the problems in
``content.problems.circumcentre``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.circumcentre import circumcentre
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

_CIRCUMCENTRE_BOUND = 6  # circumcentre places the centre on the lattice in [−6, 6]


@in_scope_of(circumcentre)
def circumcentre_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: three points A, B, C. The circumcentre P solves the two perpendicular
    bisectors from |PA|² = |PB|² and |PB|² = |PC|² — a 2×2 linear system whose x² and y²
    terms cancel. Re-solve it from the shown coordinates and demand non-collinear points
    (non-zero determinant) and an integer centre in band — a naive lattice triangle
    generally has a *rational* (off-lattice) circumcentre, which this rejects."""
    p = instance.params
    ax, ay = p["ax"], p["ay"]
    bx, by = p["bx"], p["by"]
    cx, cy = p["cx"], p["cy"]
    reasons: list[str] = []

    a1, b1 = 2 * (bx - ax), 2 * (by - ay)
    c1 = (bx * bx + by * by) - (ax * ax + ay * ay)
    a2, b2 = 2 * (cx - bx), 2 * (cy - by)
    c2 = (cx * cx + cy * cy) - (bx * bx + by * by)

    det = a1 * b2 - b1 * a2
    if det == 0:
        reasons.append("points A, B, C are collinear: no unique circumcentre")
        return reasons

    hnum = c1 * b2 - b1 * c2
    knum = a1 * c2 - c1 * a2
    if hnum % det != 0 or knum % det != 0:
        reasons.append(
            f"circumcentre ({hnum}/{det}, {knum}/{det}) is not a lattice point"
        )
        return reasons
    h, k = hnum // det, knum // det
    if abs(h) > _CIRCUMCENTRE_BOUND or abs(k) > _CIRCUMCENTRE_BOUND:
        reasons.append(
            f"centre ({h}, {k}) exceeds magnitude band {_CIRCUMCENTRE_BOUND}"
        )
    if h != p["centre_x"] or k != p["centre_y"]:
        reasons.append(
            f"recovered centre ({h}, {k}) disagrees with stored "
            f"({p['centre_x']}, {p['centre_y']})"
        )
    return reasons
