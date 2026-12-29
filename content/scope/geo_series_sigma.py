"""In-scope predicate (F1) for ``content.problems.geo_series_sigma``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.geo_series_sigma import geo_series_sigma
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(geo_series_sigma)
def geo_series_sigma_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: Σ from k = low to high of c·base^(k − shift). The tutee finds a, r
    and n and sums. In scope when the terms, written out one by one, are at least four,
    none 0, and not all the same size (r ≠ 0, ±1: the formula has something to do), the
    first two are whole, and the sum's denominator is at most 16."""
    p = instance.params
    ks = range(p["low"], p["high"] + 1)
    if len(ks) < 4:
        return [f"{len(ks)} terms: nothing to sum by formula"]
    if p["low"] < p["shift"]:
        return [f"a negative exponent at k = {p['low']}"]
    c, base = sympy.Rational(p["c"]), sympy.Rational(p["base"])
    terms = [c * base ** (k - p["shift"]) for k in ks]
    reasons = []
    if 0 in terms or abs(terms[0]) == abs(terms[1]):
        reasons.append(f"the terms {terms[0]}; {terms[1]} have ratio 0, 1 or -1")
    if not (terms[0].is_integer and terms[1].is_integer):
        reasons.append(f"a fraction among the first terms {terms[0]}; {terms[1]}")
    if sum(terms).q > 16:
        reasons.append(f"the sum {sum(terms)} has a denominator past 16")
    return reasons
