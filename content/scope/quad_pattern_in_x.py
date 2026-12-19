"""In-scope predicates (F1) for the problems in
``content.problems.quad_pattern_in_x``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.quad_pattern_in_x import quad_pattern_in_x
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(quad_pattern_in_x)
def quad_pattern_in_x_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: four terms, some of the form px + q, and a target K. The tutee
    equates the two second differences to find x, reads off Tₙ, then solves the
    sum of the first n first differences against K as a quadratic inequality. In
    scope when x is the one solution, the pattern with it is quadratic, the
    inequality's other critical value is negative (so "reject it, n > 0" is all
    the choosing there is), and its answer is the first n by counting."""
    p = instance.params
    x, n = sympy.symbols("x n")
    t = [pi * x + qi for pi, qi in zip(p["ps"], p["qs"], strict=True)]
    reasons: list[str] = []
    sols = sympy.solve(sympy.Eq(t[2] - 2 * t[1] + t[0], t[3] - 2 * t[2] + t[1]), x)
    if len(sols) != 1:
        reasons.append(f"equal second differences give x = {sols}, not one value")
        return reasons
    v = [term.subs(x, sols[0]) for term in t]
    a = sympy.Rational(v[2] - 2 * v[1] + v[0], 2)
    if a == 0:
        reasons.append(f"with x = {sols[0]} the pattern {v} is not quadratic")
        return reasons
    first = v[1] - v[0]
    k = p["target"]
    s_n = n / 2 * (2 * first + (n - 1) * 2 * a)
    roots = sorted(sympy.solve(sympy.expand(s_n - k), n), key=float)
    if len(roots) != 2 or not all(r.is_real for r in roots):
        reasons.append(f"the sum never passes {k}")
        return reasons
    if roots[0] >= 0:
        reasons.append(f"the other critical value {roots[0]} is not negative")
    by_inequality = sympy.floor(roots[1]) + 1
    falls = a < 0
    count = 1
    while not (s_n.subs(n, count) < k if falls else s_n.subs(n, count) > k):
        count += 1
        if count > 1000:
            reasons.append(f"no n up to 1000 takes the sum past {k}")
            return reasons
    if count != by_inequality:
        reasons.append(
            f"counting gives n = {count}, the inequality n = {by_inequality}"
        )
    return reasons
