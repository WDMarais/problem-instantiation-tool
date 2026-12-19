"""In-scope predicates (F1) for the problems in
``content.problems.triangle_area_sine``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.triangle_area_sine import triangle_area_sine
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(triangle_area_sine)
def triangle_area_sine_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: two sides a and b, the angle x between them and the area. The
    tutee finds sin x. In scope when the sides are whole centimetres, 5 to 20,
    and the area a whole number of cm² with 0 < sin x ≤ 1, i.e. 1 ≤ area ≤ ½ab
    — checked independently of the generator."""
    p = instance.params
    reasons = []
    a, b, area = p.get("a"), p.get("b"), p.get("area")
    for name, v in (("a", a), ("b", b), ("area", area)):
        if not isinstance(v, int) or isinstance(v, bool):
            reasons.append(f"{name} = {v!r} is not a whole number")
    if reasons:
        return reasons
    for name, v in (("a", a), ("b", b)):
        if not 5 <= v <= 20:
            reasons.append(f"side {name} = {v} outside 5 to 20 cm")
    if area < 1:
        reasons.append(f"area {area} is not positive")
    if 2 * area > a * b:
        reasons.append(f"area {area} exceeds half of {a} x {b}: sin x > 1")
    return reasons
