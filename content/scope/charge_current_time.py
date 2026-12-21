"""In-scope predicate (F1) for ``content.problems.charge_current_time``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

from content.problems.charge_current_time import charge_current_time
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(charge_current_time)
def charge_current_time_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a lamp's current and a time in seconds. The tutee finds the
    charge. In scope when the current has two significant figures and is 0.10
    to 9.9 A, and the time is 10 to 600 s in whole seconds — checked
    independently of the generator."""
    p = instance.params
    reasons = []
    i = Fraction(str(p["current"]))
    two_figures = (i * 100).denominator == 1 if i < 1 else (i * 10).denominator == 1
    if not (Fraction(1, 10) <= i <= Fraction(99, 10) and two_figures):
        reasons.append(f"current {p['current']} A, not 0.10 to 9.9 to 2 sf")
    if not isinstance(p["t"], int) or not 10 <= p["t"] <= 600:
        reasons.append(f"time {p['t']!r} s, not 10 to 600")
    return reasons
