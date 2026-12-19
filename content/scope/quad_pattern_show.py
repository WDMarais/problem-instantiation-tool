"""In-scope predicates (F1) for the problems in
``content.problems.quad_pattern_show``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.quad_pattern_show import quad_pattern_show
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(quad_pattern_show)
def quad_pattern_show_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: T₁, T₂ − T₁ and T₃ − T₂ of a quadratic pattern, then three
    claims: Tₚ = v, Tₙ = an² + bn + c, and that the pattern is increasing (or
    decreasing) for all n ∈ ℕ. In scope when the pattern really is quadratic, Tₚ is
    past what the stem prints, both printed results agree with the terms walked out
    one difference at a time, and the monotone claim is true and shown by the
    memo's method: the terms move one way, and Tₙ′ already has that sign at n = 1."""
    p = instance.params
    t1, f1, s, k = p["t1"], p["f1"], p["s_drawn"], p["p"]
    if s == 0:
        return ["the first differences are constant: the pattern is linear"]
    reasons = []
    if k < 4:
        reasons.append(f"T_{k} is printed or one step from it: nothing to show")
    terms, diff = [t1], f1
    for _ in range(max(k, 30)):
        terms.append(terms[-1] + diff)
        diff += s
    if terms[k - 1] != p["claimed_T_p"]:
        reasons.append(
            f"T_{k} = {p['claimed_T_p']} printed, but the terms give {terms[k - 1]}"
        )
    n = sympy.Symbol("n")
    general = p["claimed_general"]
    off = [i for i in range(1, 31) if general.subs(n, i) != terms[i - 1]]
    if off:
        reasons.append(f"the printed T_n misses the pattern at n = {off[0]}")
    steps = {(b > a) - (b < a) for a, b in zip(terms, terms[1:])}
    if len(steps) != 1 or 0 in steps:
        reasons.append("the pattern is not monotone for all n")
    slope_at_1 = sympy.diff(general, n).subs(n, 1)
    if slope_at_1 * s <= 0:
        reasons.append(
            f"T_n' at n = 1 is {slope_at_1}: the memo's derivative argument fails"
        )
    return reasons
