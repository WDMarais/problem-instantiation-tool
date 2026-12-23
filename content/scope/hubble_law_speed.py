"""In-scope predicate (F1) for ``content.problems.hubble_law_speed``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

from content.problems.hubble_law_speed import hubble_law_speed
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# each setting's powers of ten for a distance to 2 sf (mantissa 1.0 to 9.9),
# written apart from the generator's grids
_EXPONENTS = {
    "light-years": (6, 7, 8, 9),
    "metres": (22, 23, 24, 25),
    "megaparsecs": (1, 2),
}


@in_scope_of(hubble_law_speed)
def hubble_law_speed_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a galaxy's distance to 2 sf in light-years, metres or
    megaparsecs. The tutee finds its speed by Hubble's law. In scope when the
    setting is one of the three, the mantissa 1.0 to 9.9 with two figures, and
    the power of ten the setting's (10⁶ to 10⁹ light-years, 10²² to 10²⁵ m, 10
    to 990 Mpc) — checked independently of the generator."""
    p = instance.params
    if p["setting"] not in _EXPONENTS:
        return [f"setting {p['setting']!r} is not one of {sorted(_EXPONENTS)}"]
    mantissa = Fraction(str(p["mantissa"]))
    reasons = []
    if (mantissa * 10).denominator != 1 or not 1 <= mantissa <= Fraction(99, 10):
        reasons.append(f"mantissa {p['mantissa']}, not 1.0 to 9.9 to 2 sf")
    if p["exponent"] not in _EXPONENTS[p["setting"]]:
        reasons.append(f"{p['setting']}: 10^{p['exponent']}, not its range")
    return reasons
