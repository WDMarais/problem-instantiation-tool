"""In-scope predicates (F1) for the problems in
``content.problems.cubic_inflection_tangent``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.cubic_inflection_tangent import cubic_inflection_tangent
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(cubic_inflection_tangent)
def cubic_inflection_tangent_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f expanded and as a(x − r)²(x − s). The tutee finds the turning
    points from f′ = 0, the k between their heights, the tangent at f″ = 0 and its
    inclination. In scope when the two forms agree, f′ has two distinct whole
    roots (so two turning points and a nonempty k range), the point of inflection
    is whole, and the tangent there is not flat (else it has no angle to find)."""
    p = instance.params
    x = sympy.Symbol("x")
    f = p["f_expanded"]
    reasons: list[str] = []
    if sympy.expand(p["a"] * (x - p["r"]) ** 2 * (x - p["s"]) - f) != 0:
        reasons.append("the expanded and factorised forms of f differ")
    f1 = sympy.diff(f, x)
    stat = sympy.solve(f1, x)
    if len(stat) != 2 or not all(r.is_integer for r in stat):
        reasons.append(f"f'(x) = 0 has roots {stat}, not two whole numbers")
    (xi,) = sympy.solve(sympy.diff(f, x, 2), x)
    if not xi.is_integer:
        reasons.append(f"the point of inflection's x = {xi} is not whole")
    elif f1.subs(x, xi) == 0:
        reasons.append("the tangent at the point of inflection is flat")
    return reasons
