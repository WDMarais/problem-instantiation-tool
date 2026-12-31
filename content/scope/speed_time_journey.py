"""In-scope predicate (F1) for ``content.problems.speed_time_journey``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.speed_time_journey import speed_time_journey
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# what the last section shows by its bend, written again here
_STOPS = {
    "steepening": "increasing deceleration",
    "straight": "constant deceleration",
    "flattening": "decreasing deceleration",
}


@in_scope_of(speed_time_journey)
def speed_time_journey_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a speed-time graph rising straight from rest to (t, v), easing up
    to a top speed, level, then slowing to rest; three sections to describe and the
    distance to t. In scope when t and v are whole numbers from 5 to 30, the
    sections join up in that order, and each row offers four distinct motions and
    accepts only the one its section shows."""
    p = instance.params
    problems = [
        f"{k} = {p[k]!r}, not a whole number from 5 to 30"
        for k in ("t", "v")
        if not isinstance(p[k], int) or not 5 <= p[k] <= 30
    ]
    if len(p["segments"]) != 4:
        return [*problems, f"four sections, got {len(p['segments'])}"]
    up, ease, level, stop = p["segments"]
    if (up["t0"], up["v0"], up["t1"], up["v1"]) != (0, 0, p["t"], p["v"]):
        problems.append("the first section doesn't run from rest to (t, v)")
    for a, b in ((up, ease), (ease, level), (level, stop)):
        if (a["t1"], a["v1"]) != (b["t0"], b["v0"]):
            problems.append("two sections don't join")
    if any(s["t1"] <= s["t0"] for s in p["segments"]):
        problems.append("a section takes no time")
    if up["shape"] != "straight" or level["shape"] != "straight":
        problems.append("the first and third sections are straight")
    if ease["shape"] != "flattening" or not ease["v1"] > ease["v0"]:
        problems.append("the second section eases up to a higher speed")
    if level["v0"] != level["v1"]:
        problems.append("the third section isn't level")
    if stop["v1"] != 0 or stop["shape"] not in _STOPS:
        return [*problems, "the last section doesn't slow to rest"]
    want = ["constant acceleration", "constant speed", _STOPS[stop["shape"]]]
    if len(p["blanks"]) != 3:
        return [*problems, f"three rows, got {len(p['blanks'])}"]
    for motion, blank in zip(want, p["blanks"]):
        options = blank["options"]
        if len(options) != 4 or len(set(options)) != 4 or motion not in options:
            problems.append(f"a row for {motion!r} offers {options}")
        if blank.get("multi") or list(blank["accepted"]) != [motion]:
            problems.append(f"a row accepts {blank['accepted']}, shows {motion!r}")
    return problems
