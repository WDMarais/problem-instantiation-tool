"""In-scope predicate (F1) for ``content.problems.rocket_resultant_acceleration``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.rocket_resultant_acceleration import rocket_resultant_acceleration
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(rocket_resultant_acceleration)
def rocket_resultant_acceleration_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a rocket's mass (kg) and its engines' force (N), each to 2 sf
    in standard form, and g = 9.8 N/kg. The tutee finds the initial
    acceleration. In scope when the mass is 1.0 to 9.9 × 10⁴ kg and the force
    1.0 to 9.9 × 10⁵ N, each with two figures, and the force exceeds the weight
    (else the rocket does not lift off) — checked independently of the
    generator."""
    p = instance.params
    m, force = p["m"], p["force"]
    reasons = []
    if not (isinstance(m, int) and m % 100 == 0 and 10_000 <= m <= 99_000):
        reasons.append(f"mass {m!r} kg is not 1.0 to 9.9 × 10⁴ to 2 sf")
    if not (isinstance(force, int) and force % 10_000 == 0):
        reasons.append(f"force {force!r} N is not to 2 sf of 10⁵")
    elif not 100_000 <= force <= 990_000:
        reasons.append(f"force {force} N is not 1.0 to 9.9 × 10⁵")
    if not reasons and force * 10 <= m * 98:
        reasons.append(f"force {force} N does not exceed the weight {m * 98 / 10} N")
    return reasons
