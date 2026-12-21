"""In-scope predicate (F1) for ``content.problems.shower_heating``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

from content.problems.shower_heating import shower_heating
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(shower_heating)
def shower_heating_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a shower's flow rate (m³/min, 2 sf), a time in whole minutes
    and the water's temperatures in and out. The tutee shows the mass, then
    finds the energy and the power. In scope when the rate is 0.0020 to 0.0099
    m³/min to 2 sf, the time 2 to 9 minutes, the water enters at 5 to 25 °C and
    leaves at 30 to 50 °C, so it is heated — checked independently of the
    generator."""
    p = instance.params
    reasons = []
    rate = Fraction(str(p["rate"]))
    if (rate * 10_000).denominator != 1 or not 20 <= rate * 10_000 <= 99:
        reasons.append(f"flow rate {p['rate']} is not 0.0020 to 0.0099 to 2 sf")
    if not isinstance(p["minutes"], int) or not 2 <= p["minutes"] <= 9:
        reasons.append(f"{p['minutes']!r} minutes, not 2 to 9")
    if not 5 <= p["t_in"] <= 25:
        reasons.append(f"water in at {p['t_in']} °C, not 5 to 25")
    if not 30 <= p["t_out"] <= 50:
        reasons.append(f"water out at {p['t_out']} °C, not 30 to 50")
    return reasons
