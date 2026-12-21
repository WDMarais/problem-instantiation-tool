"""In-scope predicate (F1) for ``content.problems.vt_graph_distance``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.vt_graph_distance import vt_graph_distance
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(vt_graph_distance)
def vt_graph_distance_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a speed-time graph rising straight from rest to v m/s at t s.
    The tutee finds the distance to t s. In scope when t and v are whole
    numbers from 5 to 30 — checked independently of the generator."""
    p = instance.params
    reasons = []
    for name in ("t", "v"):
        n = p[name]
        if not isinstance(n, int) or not 5 <= n <= 30:
            reasons.append(f"{name} = {n!r}, not a whole number from 5 to 30")
    return reasons
