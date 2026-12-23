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

# the rest of each journey, in whole percent (of t for rise, hold and stop, of v
# for top) as (least, most, step); written apart from the generator's SHAPES
_SHAPES = {
    "road": {
        "rise": (30, 90, 10),
        "top": (110, 140, 5),
        "hold": (30, 120, 10),
        "stop": (40, 100, 10),
    },
    "cyclist": {
        "rise": (20, 60, 10),
        "top": (105, 120, 5),
        "hold": (60, 200, 10),
        "stop": (30, 80, 10),
    },
    "sprinter": {
        "rise": (20, 60, 10),
        "top": (105, 125, 5),
        "hold": (50, 150, 10),
        "stop": (60, 150, 10),
    },
    "cheetah": {
        "rise": (10, 40, 10),
        "top": (105, 115, 5),
        "hold": (0, 30, 10),
        "stop": (30, 80, 10),
    },
    "aircraft": {
        "rise": (30, 60, 10),
        "top": (110, 130, 5),
        "hold": (0, 0, 1),
        "stop": (0, 0, 1),
    },
}


def _shape_reasons(p: dict) -> list[str]:
    """The drawn journey: each part on its setting's grid, and the speed-up after
    t no steeper at its start than the straight part (2(top − 100) ≤ rise)."""
    reasons = []
    for name, (least, most, step) in _SHAPES[p["setting"]].items():
        n = p.get(name)
        if not isinstance(n, int) or not least <= n <= most or (n - least) % step:
            reasons.append(
                f"{p['setting']}: {name} = {n!r}, not {least} to {most} in "
                f"steps of {step}"
            )
    if not reasons and 2 * (p["top"] - 100) > p["rise"]:
        reasons.append(
            f"{p['setting']}: a rise to {p['top']} % over {p['rise']} % of t starts "
            "steeper than the straight part"
        )
    return reasons


@in_scope_of(speed_time_distance)
def speed_time_distance_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a speed-time graph rising straight from rest to v m/s at t s,
    for something in a setting (a road vehicle, a cyclist, a sprinter, a cheetah,
    an aircraft), going on to a journey of the setting's own shape. The tutee finds
    the distance to t s. In scope when t and v are whole numbers in the setting's
    ranges, the mover is one of its own and the journey's shape is the setting's
    — checked independently of the generator."""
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
    return reasons + _shape_reasons(p)
