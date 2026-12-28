"""In-scope predicate (F1) for ``content.problems.negative_index_value``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.negative_index_value import negative_index_value
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(negative_index_value)
def negative_index_value_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: b to the power −n. The tutee gives its value. In scope when b is 2
    to 10, n is 1 to 4 and b multiplied n times stays within 1000
    — checked independently of the generator."""
    b, n = instance.params["b"], instance.params["n"]
    if not isinstance(b, int) or not 2 <= b <= 10:
        return [f"base {b!r} is not a whole number from 2 to 10"]
    if not isinstance(n, int) or not 1 <= n <= 4:
        return [f"index -{n!r} is not from -1 to -4"]
    product = 1
    for _ in range(n):
        product *= b
    if product > 1000:
        return [f"{b} to the power {n} is over 1000"]
    return []
