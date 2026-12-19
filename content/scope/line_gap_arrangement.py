"""In-scope predicates (F1) for the problems in
``content.problems.line_gap_arrangement``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.line_gap_arrangement import line_gap_arrangement
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(line_gap_arrangement)
def line_gap_arrangement_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: n people in a line and a pair of them. The tutee counts n! and the
    arrangements with exactly k between the pair. In scope when n is a whole number
    of at least 3 and 0 ≤ k ≤ n − 2, so the pair and the gap fit in the line —
    checked independently of the generator."""
    n, k = instance.params["n"], instance.params["k"]
    reasons = []
    if not (isinstance(n, int) and n >= 3):
        reasons.append(f"n = {n} is not a line of at least 3")
    if not (isinstance(k, int) and k >= 0):
        reasons.append(f"k = {k} is not a whole number of people")
    elif isinstance(n, int) and k + 2 > n:
        reasons.append(f"the pair and {k} between them need {k + 2} places")
    return reasons
