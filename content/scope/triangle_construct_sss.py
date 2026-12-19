"""In-scope predicates (F1) for the problems in
``content.problems.triangle_construct_sss``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.triangle_construct_sss import triangle_construct_sss
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(triangle_construct_sss)
def triangle_construct_sss_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: one side of a triangle, PQ, printed to size, and the other two
    sides' lengths. The tutee constructs the triangle. In scope when all three
    are whole centimetres, PQ 6 to 10 and QR and PR 5 to 12, and each is shorter
    than the other two together (a triangle, not a line) — checked independently
    of the generator."""
    p = instance.params
    reasons = []
    for name, lo, hi in (("pq", 6, 10), ("qr", 5, 12), ("pr", 5, 12)):
        v = p.get(name)
        if not isinstance(v, int) or isinstance(v, bool):
            reasons.append(f"{name} = {v!r} is not a whole number")
        elif not lo <= v <= hi:
            reasons.append(f"{name} = {v} outside {lo} to {hi} cm")
    if reasons:
        return reasons
    sides = sorted((p["pq"], p["qr"], p["pr"]))
    if sides[2] >= sides[0] + sides[1]:
        reasons.append(f"sides {sides} make no triangle: the longest is too long")
    return reasons
