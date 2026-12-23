"""In-scope predicate (F1) for ``content.problems.resultant_force_acceleration``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

from content.problems.resultant_force_acceleration import resultant_force_acceleration
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# each setting's mass (kg) and upward force (N) as (least, most, step), written
# apart from the generator's grids
_RANGES = {
    "rocket": ((10_000, 99_000, 1000), (100_000, 990_000, 10_000)),
    "model rocket": (("0.08", "0.25", "0.01"), ("5", "12", "0.5")),
    "lift": ((1000, 1200, 20), (10_000, 13_000, 100)),
    "helicopter": ((1100, 1500, 50), (11_000, 17_000, 500)),
}
_G = Fraction(98, 10)  # N/kg


def _on(x, least, most, step) -> bool:
    x = Fraction(str(x))
    least, most, step = Fraction(least), Fraction(most), Fraction(step)
    return least <= x <= most and ((x - least) / step).denominator == 1


@in_scope_of(resultant_force_acceleration)
def resultant_force_acceleration_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a mass (kg) and an upward force (N) on something leaving the
    ground (a rocket, a model rocket, a lift, a helicopter), and g = 9.8 N/kg.
    The tutee finds the initial acceleration. In scope when both givens are on
    the setting's grid and the force exceeds the weight (else nothing lifts off)
    — checked independently of the generator."""
    p = instance.params
    if p["setting"] not in _RANGES:
        return [f"setting {p['setting']!r} is not one of {sorted(_RANGES)}"]
    m_range, f_range = _RANGES[p["setting"]]
    reasons = []
    if not _on(p["m"], *m_range):
        reasons.append(f"{p['setting']}: mass {p['m']} kg, not on {m_range}")
    if not _on(p["force"], *f_range):
        reasons.append(f"{p['setting']}: force {p['force']} N, not on {f_range}")
    if not reasons:
        weight = Fraction(str(p["m"])) * _G
        if Fraction(str(p["force"])) <= weight:
            reasons.append(
                f"{p['setting']}: force {p['force']} N does not exceed the weight "
                f"{float(weight)} N"
            )
    return reasons
