"""In-scope predicates (F1) for the problems in
``content.problems.cubic_graph_positive_roots``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.cubic_graph_analysis import LIMIT as _CG_LIMIT
from content.problems.cubic_graph_positive_roots import cubic_graph_positive_roots
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(cubic_graph_positive_roots)
def cubic_graph_positive_roots_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the drawn f (its expanded form is what is plotted), its two
    turning points and its y-intercept printed on it. Re-deriving from f alone,
    the archetype is well-posed only when:

    - f is a cubic with integer coefficients;
    - f′ has two distinct integer roots, and they are the printed turning points;
    - their sum is even, so the point of inflection is whole;
    - both are right of the y-axis, else no line meets f three times at
      positive x;
    - the printed y-intercept is f(0);
    - both turning points are within the printable scale.
    """
    p = instance.params
    f = p["f_expanded"]
    x = sympy.Symbol("x")
    poly = sympy.Poly(f, x)
    if poly.degree() != 3 or not all(c.is_integer for c in poly.all_coeffs()):
        return [f"f = {f} is not a cubic with integer coefficients"]
    roots = sorted(sympy.solve(sympy.diff(f, x), x))
    if len(roots) != 2 or not all(t.is_integer for t in roots):
        return [f"f′ roots {roots} are not two distinct integers"]
    reasons: list[str] = []
    printed = [(p["t1"], p["y1"]), (p["t2"], p["y2"])]
    if printed != [(t, f.subs(x, t)) for t in roots]:
        reasons.append(f"printed turning points {printed} are not f's")
    if (roots[0] + roots[1]) % 2:
        reasons.append("the turning points' x sum is odd: a half-integer inflection")
    if roots[0] <= 0:
        reasons.append(f"a turning point at x = {roots[0]}, not right of the y-axis")
    if p["d"] != f.subs(x, 0):
        reasons.append(f"printed y-intercept {p['d']} is not f(0) = {f.subs(x, 0)}")
    if any(abs(f.subs(x, t)) > _CG_LIMIT for t in roots):
        reasons.append(f"a turning point beyond ±{_CG_LIMIT}")
    return reasons
