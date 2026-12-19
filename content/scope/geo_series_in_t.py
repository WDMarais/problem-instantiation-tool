"""In-scope predicates (F1) for the problems in
``content.problems.geo_series_in_t``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.geo_series_in_t import geo_series_in_t
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(geo_series_in_t)
def geo_series_in_t_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: (t + u₁) + (t + u₂) + (t + u₃) + … as an infinite geometric series,
    a value of t to show, and n. The tutee shows t, finds r and Tₙ as a single
    power b^x, then S∞. In scope when exactly one t makes the terms geometric and
    it is the printed one, the ratio has a sum to infinity, the first three terms
    are whole, and Tₙ is positive (else no b^x with b > 0 writes it) — checked
    independently of the generator, by multiplying out Tₙ term by term."""
    p = instance.params
    t = sympy.Symbol("t")
    u1, u2, u3 = p["u"]
    roots = sympy.solve(sympy.Eq((t + u2) ** 2, (t + u1) * (t + u3)), t)
    if roots != [p["t"]]:
        return [f"t = {roots} make the terms geometric, not only {p['t']}"]
    first, second = p["t"] + u1, p["t"] + u2
    if first == 0:
        return ["the first term is 0: no ratio"]
    r = sympy.Rational(second, first)
    reasons: list[str] = []
    if not 0 < abs(r) < 1:
        reasons.append(f"r = {r} has no sum to infinity")
    term = sympy.Integer(first)
    for _ in range(p["n"] - 1):
        term *= r
    if term <= 0:
        reasons.append(f"T_{p['n']} = {term} is not b^x for any b > 0")
    for key, want in (("r", r), ("term", term), ("s_inf", first / (1 - r))):
        if p[key] != want:
            reasons.append(f"stored {key} = {p[key]} ≠ {want}")
    return reasons
