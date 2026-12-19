"""In-scope predicates (F1) for the problems in
``content.problems.arith_sigma_lower_limit``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.arith_sigma_lower_limit import arith_sigma_lower_limit
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(arith_sigma_lower_limit)
def arith_sigma_lower_limit_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: Σ_{p=k}^{N} (αp + β) = S, and two term numbers i < j. The tutee
    writes T_j − T_i, then n, the last term and k from Sₙ. In scope when exactly
    one whole lower limit gives S (the quadratic's other root is not whole) and
    the series from it has a j-th term — checked independently of the generator,
    by adding terms down from N one at a time."""
    p = instance.params
    alpha, beta, upper, total = p["alpha"], p["beta"], p["upper"], p["S"]
    hits, running = [], 0
    for low in range(upper, upper - 5000, -1):
        running += alpha * low + beta
        if running == total:
            hits.append(low)
    if len(hits) != 1:
        return [f"lower limits {hits} give {total}, not one"]
    (k,) = hits
    terms = [alpha * q + beta for q in range(k, upper + 1)]
    reasons: list[str] = []
    if p["j"] > len(terms):
        reasons.append(f"the series has {len(terms)} terms, no T_{p['j']}")
    else:
        diff = terms[p["j"] - 1] - terms[p["i"] - 1]
        if p["diff"] != diff:
            reasons.append(f"stored diff = {p['diff']} ≠ {diff}")
    if p["k"] != k:
        reasons.append(f"stored k = {p['k']} ≠ {k}")
    if p["last"] != terms[-1]:
        reasons.append(f"stored last = {p['last']} ≠ {terms[-1]}")
    return reasons
