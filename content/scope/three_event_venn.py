"""In-scope predicates (F1) for the problems in
``content.problems.three_event_venn``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.three_event_venn import three_event_venn
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(three_event_venn)
def three_event_venn_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: N, P(A and B and C), n(B and C), n(A and B, not C), n(B), A and C
    never without B, A and B independent, and only C = none. The tutee recovers
    n(A) from independence and then every region; in scope when each comes out a
    whole number of people, none is negative, at least one person is in none (the
    stem says so), and independence holds for the n(A) it gives."""
    p = instance.params
    n, n_b = p["n_total"], p["n_b"]
    reasons: list[str] = []
    abc = p["p_abc"] * n
    if not abc.is_integer or abc < 1:
        reasons.append(f"P(A and B and C) × N = {abc} is not a whole count of people")
        return reasons
    n_ab = p["ab_only"] + abc
    n_a = sympy.Rational(n_ab * n, n_b)
    if not n_a.is_integer:
        reasons.append(f"independence gives n(A) = {n_a}, not a whole count")
        return reasons
    if n_a * n_b != n_ab * n:
        reasons.append("A and B are not independent for the n(A) recovered")
    regions = {
        "only A": n_a - n_ab,
        "only B and C": p["n_bc"] - abc,
        "only B": n_b - n_ab - (p["n_bc"] - abc),
    }
    rest = n - (n_a + n_b - n_ab)  # outside A and B: only C + none
    for name, k in regions.items():
        if k < 0:
            reasons.append(f"{name} = {k} is negative")
    if rest % 2:
        reasons.append(
            f"only C + none = {rest} is odd: the halving gives no whole count"
        )
    elif rest // 2 < 1:
        reasons.append(f"none = {rest // 2}, but the stem says someone is in none")
    return reasons
