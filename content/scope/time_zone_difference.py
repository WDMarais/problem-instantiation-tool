"""In-scope predicate (F1) for ``content.problems.time_zone_difference``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.time_zone_difference import time_zone_difference
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

_MIDNIGHT = 1440


@in_scope_of(time_zone_difference)
def time_zone_difference_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a flight's local departure and arrival, with their days, and its
    length. The tutee finds the time difference and its direction. In scope when the
    plane lands on the next day, the flight is 2 to 15 hours, and the difference left
    over is not 0 and is one two places can have, in quarter hours
    — checked independently of the generator."""
    p = instance.params
    leaves, lands, flight = p["leaves"], p["lands"], p["flight"]
    if not all(isinstance(v, int) for v in (leaves, lands, flight)):
        return [f"{leaves!r}, {lands!r}, {flight!r}: not all whole minutes"]
    reasons = []
    if p["start"] == p["end"]:
        reasons.append(f"it flies from {p['start']} to itself")
    if not 0 <= leaves < _MIDNIGHT <= lands < 2 * _MIDNIGHT:
        reasons.append(f"{leaves} to {lands} does not land on the next day")
    if not 120 <= flight <= 900:
        reasons.append(f"a flight of {flight} minutes is not 2 to 15 hours")
    if any(v % 5 for v in (leaves, lands, flight)):
        reasons.append("a time is not in steps of 5 minutes")
    left_over = lands - leaves - flight
    if left_over == 0:
        reasons.append("the two places keep the same time: neither ahead nor behind")
    if left_over % 15 or abs(left_over) > 12 * 60:
        reasons.append(f"{left_over} minutes is no difference two places have")
    return reasons
