"""In-scope predicate (F1) for ``content.problems.order_of_operations_sum``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.order_of_operations_sum import order_of_operations_sum
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(order_of_operations_sum)
def order_of_operations_sum_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a + b × c. The tutee works it out. In scope when a, b and c are
    single digits from 2 to 9
    — checked independently of the generator."""
    digits = [instance.params[k] for k in "abc"]
    if not all(isinstance(d, int) and 2 <= d <= 9 for d in digits):
        return [f"{digits} are not all digits from 2 to 9"]
    return []
