"""In-scope predicates (F1) for the problems in
``content.problems.geo_sigma_upper_limit``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.geo_sigma_upper_limit import geo_sigma_upper_limit
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(geo_sigma_upper_limit)
def geo_sigma_upper_limit_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: three terms of a geometric series, then Σ_{p=1}^{k} c·baseᵖ = S.
    The tutee writes Tₙ, then sums the Σ's series and finds k. In scope when the
    terms have a whole ratio of at least 2, the Σ adds the same series (c·base is
    the first term, base the ratio), exactly one whole k ≥ 6 gives S, and S fits a
    ten-digit display — checked independently of the generator, by adding the
    Σ's terms one at a time."""
    p = instance.params
    reasons: list[str] = []
    t1, t2, t3 = (sympy.Rational(p[k]) for k in ("t1", "t2", "t3"))
    if t1 == 0 or t2 * t2 != t1 * t3:
        return [f"{t1}; {t2}; {t3} is not geometric"]
    ratio = t2 / t1
    if not (ratio.is_integer and ratio >= 2):
        reasons.append(f"ratio {ratio} is not a whole number of at least 2")
    c, base, total = sympy.Rational(p["c"]), sympy.Rational(p["base"]), p["S"]
    if c * base != t1 or base != ratio:
        reasons.append(f"the sum of {c}({base})^p is not the series {t1}; {t2}; …")
    if not 0 < total <= 10**10 - 1:
        reasons.append(f"S = {total} does not fit a ten-digit display")
        return reasons
    running, k = sympy.Integer(0), 0
    while running < total and k < 200:
        k += 1
        running += c * base**k
    if running != total:
        reasons.append(f"no whole k makes the sum {total}")
    elif k < 6:
        reasons.append(f"k = {k} terms can be added by hand")
    return reasons
