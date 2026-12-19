"""In-scope predicates (F1) for the problems in
``content.problems.arith_series_term_sum_sigma``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.arith_series_term_sum_sigma import arith_series_term_sum_sigma
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(arith_series_term_sum_sigma)
def arith_series_term_sum_sigma_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the first three terms of a series, a value v, and a Σ from n = m
    to N of a linear term. The tutee checks the series is arithmetic, solves
    Tₙ = v, finds Sₙ, and evaluates the Σ as S_N − S_(m−1). In scope when the
    three terms step by the same d, v is a whole term of the series, the Σ's
    term is the series' own and it runs from part-way to that term, and Sₙ
    simplifies to two terms with whole coefficients."""
    p = instance.params
    reasons: list[str] = []
    t1, t2, t3 = p["terms"]
    d = t2 - t1
    if t3 - t2 != d or d == 0:
        reasons.append(f"{t1}; {t2}; {t3} is not an arithmetic series")
        return reasons
    big_n = sympy.Rational(p["value"] - t1, d) + 1
    if not (big_n.is_integer and big_n >= 1):
        reasons.append(f"{p['value']} is not a term: n = {big_n}")
        return reasons
    if p["n_term"] != big_n or not 1 < p["m"] < big_n:
        reasons.append(
            f"the Σ from {p['m']} to {p['n_term']} does not end at T_{big_n}"
        )
    if d % 2:
        reasons.append(f"d = {d} is odd: Sₙ has halves")
    if 2 * t1 == d:
        reasons.append(f"a = d/2 = {t1}: Sₙ has no n term")
    return reasons
