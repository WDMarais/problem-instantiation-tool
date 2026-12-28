"""In-scope predicate (F1) for ``content.problems.simultaneous_one_multiplier``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

from content.problems.simultaneous_one_multiplier import simultaneous_one_multiplier
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


def _one_multiplier(p: int, q: int) -> bool:
    small, large = sorted((abs(p), abs(q)))
    return small >= 2 and large % small == 0 and large // small in (2, 3)


@in_scope_of(simultaneous_one_multiplier)
def simultaneous_one_multiplier_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: two equations ax + by = c. The tutee multiplies one of them and
    eliminates. In scope when a letter's coefficients are 2 or 3 times each other, none
    is past 12 in size or under 2, x leads with a positive one, and the solution is one
    pair of whole numbers from -6 to 6, not both 0
    — checked independently of the generator."""
    rows = [tuple(instance.params[k]) for k in ("first", "second")]
    if not all(isinstance(v, int) for row in rows for v in row):
        return [f"{rows!r}: not all whole numbers"]
    (a, b, c), (d, e, f) = rows
    reasons = []
    if min(a, d) < 2 or min(abs(b), abs(e)) < 2 or max(a, d, abs(b), abs(e)) > 12:
        reasons.append(f"{rows}: a coefficient is outside 2 to 12, or x is negative")
    if not (_one_multiplier(a, d) or _one_multiplier(b, e)):
        reasons.append(f"{rows}: no letter goes after multiplying one equation")
    det = a * e - b * d
    if det == 0:
        return [*reasons, f"{rows}: parallel or the same, so no single solution"]
    x, y = Fraction(c * e - b * f, det), Fraction(a * f - c * d, det)
    if x.denominator != 1 or y.denominator != 1:
        reasons.append(f"x = {x}, y = {y}: not whole")
    if max(abs(x), abs(y)) > 6 or x == y == 0:
        reasons.append(f"x = {x}, y = {y}: past 6, or both 0")
    return reasons
