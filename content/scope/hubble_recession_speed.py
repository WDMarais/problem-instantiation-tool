"""In-scope predicate (F1) for ``content.problems.hubble_recession_speed``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

from content.problems.hubble_recession_speed import hubble_recession_speed
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(hubble_recession_speed)
def hubble_recession_speed_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a galaxy's distance in light-years, to 2 sf in standard form.
    The tutee finds its speed by Hubble's law. In scope when the distance is
    1.0 × 10⁶ to 9.9 × 10⁹ light-years with two figures — checked independently
    of the generator."""
    p = instance.params
    mantissa = Fraction(str(p["mantissa"]))
    reasons = []
    if (mantissa * 10).denominator != 1 or not 1 <= mantissa <= Fraction(99, 10):
        reasons.append(f"mantissa {p['mantissa']}, not 1.0 to 9.9 to 2 sf")
    if p["exponent"] not in (6, 7, 8, 9):
        reasons.append(f"10^{p['exponent']} light-years, not 10⁶ to 10⁹")
    return reasons
