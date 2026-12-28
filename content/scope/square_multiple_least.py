"""In-scope predicate (F1) for ``content.problems.square_multiple_least``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.square_multiple_least import square_multiple_least
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(square_multiple_least)
def square_multiple_least_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: k. The tutee finds the smallest square that is a multiple of it. In
    scope when k is a whole number from 2 to 60 with such a square no larger than
    30²
    — checked independently of the generator."""
    k = instance.params["k"]
    if not isinstance(k, int) or not 2 <= k <= 60:
        return [f"k = {k!r} is not a whole number from 2 to 60"]
    if all(root * root % k for root in range(1, 31)):
        return [f"no square up to 900 is a multiple of {k}"]
    return []
