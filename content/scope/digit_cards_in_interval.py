"""In-scope predicate (F1) for ``content.problems.digit_cards_in_interval``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.digit_cards_in_interval import digit_cards_in_interval
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(digit_cards_in_interval)
def digit_cards_in_interval_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: four digit cards and an interval. The tutee makes one number in it.
    In scope when the digits differ, the interval runs between multiples of 10 inside
    one thousand, neither end can be made from the cards, and two to four numbers fit
    — checked independently of the generator, by trying every number inside."""
    cards, low, high = (instance.params[k] for k in ("cards", "low", "high"))
    if len(cards) != 4 or len(set(cards)) != 4 or not set(cards) <= set(range(10)):
        return [f"{cards!r} is not four different digits"]
    if not all(isinstance(v, int) for v in (low, high)):
        return [f"{low!r} to {high!r}: not whole numbers"]
    digits = "".join(sorted(str(d) for d in cards))
    reasons = []
    if low % 10 or high % 10:
        reasons.append(f"{low} to {high} does not run between multiples of 10")
    if low < 1000 or not low < high <= low // 1000 * 1000 + 1000:
        reasons.append(f"{low} to {high} is not inside one thousand")
    for end in (low, high):
        if "".join(sorted(str(end))) == digits:
            reasons.append(f"the cards make {end} itself, an end of the interval")
    fit = [n for n in range(low + 1, high) if "".join(sorted(str(n))) == digits]
    if not 2 <= len(fit) <= 4:
        reasons.append(f"{len(fit)} numbers fit between {low} and {high}")
    return reasons
