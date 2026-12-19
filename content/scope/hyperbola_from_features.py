"""In-scope predicates (F1) for the problems in
``content.problems.hyperbola_from_features``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.hyperbola_from_features import hyperbola_from_features
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

_HFF_MAX_DENOM = 4


@in_scope_of(hyperbola_from_features)
def hyperbola_from_features_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f(x) = a/(x + p) + q undefined at x = k, an axis of symmetry
    y = ±x + c, the y-intercept y₀, and the ask f ≤ 0 or f ≥ 0. Re-derive p, q and a
    by solving those facts as equations, then solve the inequality with sympy's
    ``solveset`` and cross-check the stored answers.

    Independent of the construction, which draws a, p, q first and builds the
    interval from the q-sign mirror; ``solveset`` knows nothing of that rule, so
    a union of rays or a flipped endpoint would show up here."""
    pr = instance.params
    x, pp, qq, aa = sympy.symbols("x p q a")
    reasons: list[str] = []
    (p,) = sympy.solve(pr["excluded_x"] + pp, pp)  # x + p = 0 at x = k
    slope = 1 if pr["line"] == "rising" else -1
    (q,) = sympy.solve(qq - (slope * -p + pr["line_const"]), qq)  # M on the axis
    (a,) = sympy.solve(aa / p + q - pr["y_intercept"], aa)  # f(0) = y₀
    for name, got in (("p", p), ("q", q), ("a", a)):
        if got != pr[name]:
            reasons.append(f"stored {name} {pr[name]} ≠ re-derived {got}")
    if not (a.is_integer and a != 0):
        reasons.append(f"a = {a} is not a non-zero integer")
        return reasons
    f = a / (x + p) + q
    rel = sympy.Le if pr["ask"] == "le" else sympy.Ge
    region = sympy.solveset(rel(f, 0), x, sympy.S.Reals)
    if not (
        isinstance(region, sympy.Interval)
        and region.start.is_finite
        and region.end.is_finite
    ):
        reasons.append(f"f(x) {pr['ask']} 0 is {region}, not one bounded interval")
        return reasons
    if region != pr["solution_set"]:
        reasons.append(f"stored {pr['solution_set']} ≠ solved {region}")
    (cx,) = sympy.solve(f, x)
    if cx == 0:
        reasons.append("the x-intercept is the y-intercept: C and D coincide")
    if cx.q > _HFF_MAX_DENOM:
        reasons.append(f"x-intercept {cx} has a denominator over {_HFF_MAX_DENOM}")
    return reasons
