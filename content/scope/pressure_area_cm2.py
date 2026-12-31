"""In-scope predicate (F1) for ``content.problems.pressure_area_cm2``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.pressure_area_cm2 import pressure_area_cm2
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(pressure_area_cm2)
def pressure_area_cm2_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a student's weight (N) and the area in contact with the ground
    (cm²). The tutee finds the pressure and its unit. In scope when the area is
    150 to 600 cm² and the weight 300 to 900 N, whole numbers — checked
    independently of the generator."""
    p = instance.params
    reasons = []
    if not isinstance(p["area"], int) or not 150 <= p["area"] <= 600:
        reasons.append(f"area {p['area']!r} cm², not 150 to 600")
    if not isinstance(p["weight"], int) or not 300 <= p["weight"] <= 900:
        reasons.append(f"weight {p['weight']!r} N, not 300 to 900")
    return reasons
