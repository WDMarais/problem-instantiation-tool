"""In-scope predicate (F1) for ``content.problems.space_timescale_match``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.space_timescale_match import space_timescale_match
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# how long each event takes, written again from the physics (the Earth's day and
# year, the Moon's month, 1.5e11 m / 3.0e8 m/s = 500 s for the light), not read
# from the generator
_TAKES = {
    "spin": "24 hours",
    "orbit": "365 days",
    "moon": "1 month",
    "light": "8.3 minutes",
}


@in_scope_of(space_timescale_match)
def space_timescale_match_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: one matched pair, then three events, each with the four times
    to pick from. The tutee picks each event's time. In scope when the four events
    are all there once, every row offers the same four times, and each row accepts
    exactly its event's time, checked independently of the generator."""
    p = instance.params
    problems = []
    events = [p.get("given"), *p.get("rows", [])]
    if sorted(map(str, events)) != sorted(_TAKES):
        return [f"the four events once each, got {events}"]
    blanks = p.get("blanks", [])
    if len(blanks) != 3:
        return [f"three to match, got {len(blanks)}"]
    for key, blank in zip(p["rows"], blanks):
        if sorted(blank["options"]) != sorted(_TAKES.values()):
            problems.append(f"{key}: offers {blank['options']}, not the four times")
        if blank.get("multi"):
            problems.append(f"{key}: one time per event")
        if list(blank["accepted"]) != [_TAKES[key]]:
            problems.append(f"{key}: accepts {blank['accepted']}, takes {_TAKES[key]}")
    if len({tuple(b["options"]) for b in blanks}) != 1:
        problems.append("the times are in a different order on different rows")
    return problems
