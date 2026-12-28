"""In-scope predicate (F1) for ``content.problems.ratio_simplest_form``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.ratio_simplest_form import ratio_simplest_form
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


def _common_factor(a: int, b: int) -> int:
    while b:
        a, b = b, a % b
    return a


@in_scope_of(ratio_simplest_form)
def ratio_simplest_form_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: two whole numbers as a ratio. The tutee cancels it. In scope when
    the highest common factor is 4 to 40 with no prime but 2, 3 and 5, and what is
    left on each side is a single digit
    — checked independently of the generator."""
    first, second = instance.params["first"], instance.params["second"]
    if not all(isinstance(v, int) and v > 0 for v in (first, second)):
        return [f"{first!r} : {second!r} is not two positive whole numbers"]
    factor = _common_factor(first, second)
    reasons = []
    if max(first, second) > 9 * factor:
        reasons.append(f"{first} : {second} does not cancel to single digits")
    if not 4 <= factor <= 40:
        reasons.append(f"common factor {factor} is outside 4 to 40")
    rest = factor
    for prime in (2, 3, 5):
        while rest % prime == 0:
            rest //= prime
    if rest != 1:
        reasons.append(f"common factor {factor} needs a prime past 5")
    return reasons
