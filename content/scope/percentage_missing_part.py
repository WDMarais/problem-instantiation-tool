"""In-scope predicate (F1) for ``content.problems.percentage_missing_part``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.percentage_missing_part import percentage_missing_part
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(percentage_missing_part)
def percentage_missing_part_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: two percentages of a whole made of three parts. The tutee finds the
    third. In scope when both are positive, to 1 decimal place, one of them is 50% to
    98%, and they leave something for the third
    — checked independently of the generator."""
    p = instance.params
    known = (p["first"], p["second"])
    reasons = []
    if any((10 * v) % 1 for v in known):
        reasons.append(f"{known} are not both to 1 decimal place")
    if min(known) <= 0:
        reasons.append(f"{known} are not both positive")
    if not 50 <= max(known) <= 98:
        reasons.append(f"the larger of {known} is outside 50% to 98%")
    if sum(known) >= 100:
        reasons.append(f"{known} leave nothing for the third part")
    return reasons
