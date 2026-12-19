"""In-scope predicates (F1) for the problems in
``content.problems.map_bearing_back``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.map_bearing_back import map_bearing_back
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(map_bearing_back)
def map_bearing_back_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a map drawn to true size, two villages on it and its scale. The
    tutee finds the actual distance, measures a bearing and works out the bearing
    back. In scope when the scale is a whole 1 to 10 km to the centimetre; the
    line on the map a whole number of millimetres, 60 to 110 (long enough to
    measure, short enough to print across a page); and the bearing a whole 91° to
    170° (Q below and right of P, the line back 10° clear of Q's north line) —
    checked independently of the generator."""
    p = instance.params
    reasons = []
    for name, lo, hi in (("scale", 1, 10), ("map_mm", 60, 110), ("bearing", 91, 170)):
        v = p.get(name)
        if not isinstance(v, int) or isinstance(v, bool):
            reasons.append(f"{name} = {v!r} is not a whole number")
        elif not lo <= v <= hi:
            reasons.append(f"{name} = {v} outside {lo} to {hi}")
    return reasons
