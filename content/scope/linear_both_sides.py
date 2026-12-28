"""In-scope predicate (F1) for ``content.problems.linear_both_sides``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.linear_both_sides import linear_both_sides
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(linear_both_sides)
def linear_both_sides_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: ax + b = cx + d. The tutee collects and divides. In scope when all
    four are nonzero whole numbers, a is at most 9, c is positive and at least 2 below
    a, so a division is left, and b and d are at most 15 in size
    — checked independently of the generator."""
    a, b, c, d = (instance.params[k] for k in "abcd")
    if not all(isinstance(v, int) and v != 0 for v in (a, b, c, d)):
        return [f"{a!r}, {b!r}, {c!r}, {d!r}: not all nonzero whole numbers"]
    reasons = []
    if a > 9 or c < 1:
        reasons.append(f"{a}x and {c}x are outside 1x to 9x")
    if a - c < 2:
        reasons.append(f"{a}x - {c}x leaves nothing to divide by")
    if max(abs(b), abs(d)) > 15:
        reasons.append(f"{b} or {d} is past 15")
    return reasons
