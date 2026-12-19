"""In-scope predicates (F1) for the problems in
``content.problems.arithmetic_series``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.arithmetic_series import arithmetic_series
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(arithmetic_series)
def arithmetic_series_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: an arithmetic series (its first three terms, or a and d in
    words), a term count k, a value v and an extension to N terms with S_N. The
    tutee finds Tₖ, Sₖ, which term is v and the added terms' sum. In scope when
    the series really is arithmetic and not constant, v is a later-than-first
    term that is not Tₖ, N > k, and the printed S_N is the sum of the first N
    terms — checked by adding terms one at a time, not by the formula."""
    p = instance.params
    a, d = p["a"], p["d_drawn"]
    reasons = []
    if d == 0:
        reasons.append("d = 0: a constant series")
        return reasons
    k, v, big_n = p["k"], p["value"], p["N"]
    if k < 2:
        reasons.append(f"k = {k}: no series to sum")
    gap = v - a
    if gap % d != 0 or gap // d < 0:
        reasons.append(f"{v} is not a term of the series")
    elif gap // d + 1 == k:
        reasons.append(f"{v} is T_{k}: the which-term part repeats the term part")
    if big_n <= k:
        reasons.append(f"N = {big_n} adds no terms to the {k}")
    total, term = 0, a
    for _ in range(big_n):
        total += term
        term += d
    if total != p["S_N"]:
        reasons.append(
            f"S_N = {p['S_N']} printed, but the {big_n} terms sum to {total}"
        )
    return reasons
