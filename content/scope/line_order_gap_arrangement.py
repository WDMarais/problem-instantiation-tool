"""In-scope predicates (F1) for the problems in
``content.problems.line_order_gap_arrangement``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

import sympy

from content.problems.line_order_gap_arrangement import line_order_gap_arrangement
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(line_order_gap_arrangement)
def line_order_gap_arrangement_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: n competitors finish with no ties; A and B named. The tutee
    counts the orders with B straight after A, and the chance that m or more finish
    between A and B, A first. In scope when n ≥ 3 and 1 ≤ m ≤ n − 2, and the
    stored answers agree with a count of the ordered place pairs (i, j), j − i > m,
    out of n(n − 1), which never mentions rows or (n − 2)! — checked independently
    of the generator."""
    p = instance.params
    n, m = p["n"], p["m"]
    reasons = []
    if not (isinstance(n, int) and n >= 3):
        return [f"n = {n} is not a line of at least 3"]
    if not (isinstance(m, int) and 1 <= m <= n - 2):
        return [f"m = {m} is not between 1 and {n - 2}: no room, or nothing between"]
    total = math.factorial(n)
    block = math.factorial(n - 1)
    pairs = sum(1 for i in range(n) for j in range(i + m + 1, n))
    chance = sympy.Rational(pairs, n * (n - 1))
    if p["block"] != block:
        reasons.append(f"stored block count {p['block']} ≠ (n − 1)! = {block}")
    if p["event"] != chance * total:
        reasons.append(f"stored n(E) {p['event']} ≠ {chance * total}")
    if p["p_at_least"] != chance:
        reasons.append(f"stored probability {p['p_at_least']} ≠ {chance}")
    return reasons
