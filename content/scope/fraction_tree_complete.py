"""In-scope predicates (F1) for the problems in
``content.problems.fraction_tree_complete``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.fraction_tree_complete import fraction_tree_complete
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(fraction_tree_complete)
def fraction_tree_complete_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a period of n days and three fractions — a first event, and a
    second event after it happens and after it does not. The tutee finds the
    expected count, completes the tree and adds the two paths to the second event.
    In scope when each fraction is strictly between 0 and 1 with a denominator of
    at most 10 (each branch can happen), and n is a whole 10 to 120 days with
    n times the first chance whole (a count of days) — checked independently of
    the generator."""
    g = instance.params
    reasons = []
    for key in ("p", "q1", "q2"):
        v = sympy.nsimplify(g.get(key))
        if not (v.is_Rational and 0 < v < 1 and v.q <= 10):
            reasons.append(f"{key} = {v!r} is not a fraction in (0, 1) over 2..10")
    n = g.get("n")
    if not (isinstance(n, int) and 10 <= n <= 120):
        reasons.append(f"n = {n!r} is not a whole 10..120 days")
    elif not reasons and (n * sympy.nsimplify(g["p"])).q != 1:
        reasons.append(f"{n} × p = {n * g['p']} is not a whole count of days")
    return reasons
