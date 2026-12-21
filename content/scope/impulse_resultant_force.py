"""In-scope predicate (F1) for ``content.problems.impulse_resultant_force``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

from content.problems.impulse_resultant_force import impulse_resultant_force
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(impulse_resultant_force)
def impulse_resultant_force_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a student's mass, landing speed and stopping time. The tutee
    finds the resultant force. In scope when the mass is 40 to 90 kg in whole
    kilograms, the speed 1.0 to 9.9 m/s in tenths and the time 0.10 to 0.99 s
    in hundredths — checked independently of the generator."""
    p = instance.params
    reasons = []
    if not isinstance(p["m"], int) or not 40 <= p["m"] <= 90:
        reasons.append(f"mass {p['m']!r} kg, not 40 to 90")
    v = Fraction(str(p["v"])) * 10
    if v.denominator != 1 or not 10 <= v <= 99:
        reasons.append(f"speed {p['v']} m/s, not 1.0 to 9.9 in tenths")
    t = Fraction(str(p["t"])) * 100
    if t.denominator != 1 or not 10 <= t <= 99:
        reasons.append(f"time {p['t']} s, not 0.10 to 0.99 in hundredths")
    return reasons
