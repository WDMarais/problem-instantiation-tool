"""In-scope predicate (F1) for ``content.problems.speed_time_distance``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.speed_time_distance import speed_time_distance
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# each setting's time (s) and speed (m/s) as (least, most), whole numbers, and
# what may move in it; written apart from the generator's grids
_RANGES = {
    "road": ((5, 30), (5, 30), {"car", "bus", "train"}),
    "cyclist": ((5, 25), (4, 10), {"cyclist"}),
    "sprinter": ((3, 6), (7, 11), {"sprinter"}),
    "cheetah": ((2, 5), (15, 25), {"cheetah"}),
    "aircraft": ((25, 45), (60, 85), {"aircraft"}),
}


@in_scope_of(speed_time_distance)
def speed_time_distance_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a speed-time graph rising straight from rest to v m/s at t s,
    for something in a setting (a road vehicle, a cyclist, a sprinter, a cheetah,
    an aircraft). The tutee finds the distance to t s. In scope when t and v are
    whole numbers in the setting's ranges and the mover is one of its own —
    checked independently of the generator."""
    p = instance.params
    if p["setting"] not in _RANGES:
        return [f"setting {p['setting']!r} is not one of {sorted(_RANGES)}"]
    t_range, v_range, movers = _RANGES[p["setting"]]
    reasons = []
    for name, (least, most) in (("t", t_range), ("v", v_range)):
        n = p[name]
        if not isinstance(n, int) or not least <= n <= most:
            reasons.append(
                f"{p['setting']}: {name} = {n!r}, not a whole number from "
                f"{least} to {most}"
            )
    if p["vehicle"] not in movers:
        reasons.append(f"{p['setting']}: a {p['vehicle']!r} does not move in it")
    return reasons
