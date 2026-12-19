"""In-scope predicates (F1) for the problems in
``content.problems.speed_time_decelerate``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.speed_time_decelerate import speed_time_decelerate
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(speed_time_decelerate)
def speed_time_decelerate_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a speed-time graph, v m/s from 0 to t1 s, then a straight line
    to rest at t2 s. The tutee finds the deceleration and the distance. In scope
    when v is an integer 4 to 20, t1 5 to 20, t2 - t1 2 to 8, and v(t2 - t1) is
    even so the distance is whole (the source's kind of number) — checked
    independently of the generator."""
    p = instance.params
    reasons: list[str] = []
    v, t1, t2 = p["v"], p["t1"], p["t2"]
    if not all(isinstance(n, int) for n in (v, t1, t2)):
        reasons.append(f"v, t1, t2 = {v!r}, {t1!r}, {t2!r} are not integers")
        return reasons
    if not 4 <= v <= 20:
        reasons.append(f"speed {v} outside 4 to 20")
    if not 5 <= t1 <= 20:
        reasons.append(f"constant speed for {t1} s, not 5 to 20")
    if not 2 <= t2 - t1 <= 8:
        reasons.append(f"slowing for {t2 - t1} s, not 2 to 8")
    elif v * (t2 - t1) % 2:
        reasons.append("the triangle's area is a half: the distance is not whole")
    return reasons
