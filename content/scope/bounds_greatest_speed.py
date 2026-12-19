"""In-scope predicates (F1) for the problems in
``content.problems.bounds_greatest_speed``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

from content.problems.bounds_greatest_speed import bounds_greatest_speed
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(bounds_greatest_speed)
def bounds_greatest_speed_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a walk's distance to the nearest 100 m and its time to the
    nearest minute. The tutee finds the greatest possible average speed. In scope
    when the distance is 2.0 to 15.0 km to 1 decimal place and the minutes a whole
    number giving a pace of 3 to 6 km/h — checked in fractions, independently of
    the generator."""
    p = instance.params
    tenths = Fraction(str(p["distance"])) * 10
    minutes = p["minutes"]
    if tenths.denominator != 1:
        return [f"distance {p['distance']} km not to 1 decimal place"]
    if not isinstance(minutes, int) or isinstance(minutes, bool):
        return [f"time {minutes!r} not a whole number of minutes"]
    reasons: list[str] = []
    if not 20 <= tenths <= 150:
        reasons.append(f"distance {p['distance']} km outside 2.0 to 15.0")
    pace = tenths / 10 / Fraction(minutes, 60)
    if not 3 <= pace <= 6:
        reasons.append(f"pace {float(pace):.2f} km/h outside 3 to 6")
    return reasons
