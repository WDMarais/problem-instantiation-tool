"""In-scope predicates (F1) for the problems in
``content.problems.linked_series_first_term``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.linked_series_first_term import linked_series_first_term
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(linked_series_first_term)
def linked_series_first_term_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a geometric ratio r, an arithmetic difference d, a number of
    terms N and a gap, with S_N = S∞ + gap for a shared first term a. The tutee
    writes both sums in a and solves. In scope when the geometric series has a sum
    to infinity, the arithmetic sequence moves, N is too many terms to add by
    hand, and one whole a ≠ 0 fits — checked independently of the generator, by
    adding the arithmetic terms one at a time."""
    p = instance.params
    reasons: list[str] = []
    r, d, big_n, gap = sympy.Rational(p["r"]), p["d"], p["N"], p["gap"]
    if not 0 < abs(r) < 1:
        reasons.append(f"r = {r} has no sum to infinity")
    if d == 0:
        reasons.append("d = 0: the arithmetic sequence is constant")
    if big_n < 10:
        reasons.append(f"N = {big_n} terms can be added by hand")
    if reasons:
        return reasons
    # S_N = N·a + (sum of (i − 1)d), S∞ = a/(1 − r)
    rest = sum((i - 1) * d for i in range(1, big_n + 1))
    coefficient = big_n - 1 / (1 - r)
    if coefficient == 0:
        return ["the a terms cancel: a is not fixed"]
    a = (gap - rest) / coefficient
    if not a.is_integer:
        reasons.append(f"a = {a} is not a whole number")
    elif a == 0:
        reasons.append("a = 0: the geometric sequence is all zeros")
    return reasons
