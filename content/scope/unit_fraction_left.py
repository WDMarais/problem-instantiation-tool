"""In-scope predicate (F1) for ``content.problems.unit_fraction_left``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.unit_fraction_left import unit_fraction_left
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(unit_fraction_left)
def unit_fraction_left_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: an amount in grams and n, 1/n of it used. The tutee finds what is
    left. In scope when n is 3 to 10 and the amount shares into n equal parts of a
    whole number of tens of grams, 20 g to 150 g
    — checked independently of the generator."""
    p = instance.params
    amount, n = p["amount"], p["n"]
    if not isinstance(n, int) or not 3 <= n <= 10:
        return [f"n = {n!r} is not a whole number from 3 to 10"]
    if amount % (10 * n):
        return [f"{amount} g does not share into {n} parts of whole tens"]
    if not 20 * n <= amount <= 150 * n:
        return [f"1/{n} of {amount} g is outside 20 g to 150 g"]
    return []
