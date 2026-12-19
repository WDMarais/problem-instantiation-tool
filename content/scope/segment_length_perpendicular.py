"""In-scope predicates (F1) for the problems in
``content.problems.segment_length_perpendicular``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.segment_length_perpendicular import segment_length_perpendicular
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(segment_length_perpendicular)
def segment_length_perpendicular_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: points A, B and P. The tutee finds AB's length and the line
    perpendicular to AB through P. In scope when every coordinate is an integer
    from −10 to 10 and AB is neither vertical nor horizontal (so AB and its
    perpendicular both have a gradient) — checked independently of the
    generator."""
    g = instance.params
    reasons = []
    for key in ("A", "B", "P"):
        pt = g.get(key)
        ok = isinstance(pt, (tuple, list)) and len(pt) == 2
        if not (ok and all(isinstance(v, int) and -10 <= v <= 10 for v in pt)):
            reasons.append(f"{key} = {pt!r} is not an integer point in −10..10")
    if not reasons:
        (ax, ay), (bx, by) = g["A"], g["B"]
        if ax == bx:
            reasons.append("AB is vertical: it has no gradient")
        if ay == by:
            reasons.append("AB is horizontal: its perpendicular has no gradient")
    return reasons
