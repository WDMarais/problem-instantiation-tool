"""In-scope predicates (F1) for the problems in
``content.problems.parabola_hyperbola``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.parabola_hyperbola import C_LIMIT as _PH_C_LIMIT
from content.problems.parabola_hyperbola import Q_LIMIT as _PH_Q_LIMIT
from content.problems.parabola_hyperbola import parabola_hyperbola
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(parabola_hyperbola)
def parabola_hyperbola_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: f, h's gradient m and the quadrant R is named in. Re-deriving B
    from f′ = 0, d from B on g and the tangent from mx² + kx − d = 0 with Δ = 0,
    the archetype is well-posed only when:

    - f has two distinct whole x-intercepts and a turning point B off both axes
      (B on the y-axis would make d = 0, and on the x-axis there are no two
      intercepts);
    - m has the sign opposite to d's, so some lines y = mx + k miss g, and −4md
      is a square, so the bound on k is whole;
    - the tangent touching g right of the y-axis does so at a whole x, in the
      quadrant named (first when d > 0, fourth when d < 0);
    - B and f(0) stay on a printable scale.
    """
    p = instance.params
    f, m = p["f_expr"], p["m"]
    x = sympy.Symbol("x")
    roots = sympy.solve(f, x)
    if len(roots) != 2 or not all(r.is_integer for r in roots):
        return [f"f = {f}: roots {roots} are not two whole x"]
    (bx,) = sympy.solve(sympy.diff(f, x), x)
    by = f.subs(x, bx)
    if bx == 0 or by == 0 or not (bx.is_integer and by.is_integer):
        return [f"B = ({bx}; {by}) is not a whole point off both axes"]
    d = bx * by
    reasons: list[str] = []
    if m * d >= 0:
        return [f"m = {m} and d = {d}: every line y = mx + k meets g"]
    bound = sympy.sqrt(-4 * m * d)
    if not bound.is_integer:
        reasons.append(f"the bound on k, √{-4 * m * d}, is not whole")
    rx = sympy.sqrt(sympy.Rational(-d, m))
    if not rx.is_integer:
        reasons.append(f"the tangent touches g at x = {rx}, not a whole x")
    if p["quadrant"] != ("first" if d > 0 else "fourth"):
        reasons.append(f"R named in the {p['quadrant']} quadrant but d = {d}")
    if abs(by) > _PH_Q_LIMIT or abs(f.subs(x, 0)) > _PH_C_LIMIT:
        reasons.append(f"B's y = {by} or f(0) = {f.subs(x, 0)} is off the scale")
    return reasons
