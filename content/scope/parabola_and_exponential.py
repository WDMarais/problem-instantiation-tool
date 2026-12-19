"""In-scope predicates (F1) for the problems in
``content.problems.parabola_and_exponential``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.parabola_and_exponential import DT_LIMIT as _PE_DT_LIMIT
from content.problems.parabola_and_exponential import LIMIT as _PE_LIMIT
from content.problems.parabola_and_exponential import parabola_and_exponential
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(parabola_and_exponential)
def parabola_and_exponential_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: ``g``, f's sign (−b^x + q or b^x + q), DT, and the printed f of
    the inverse part. Re-deriving D from g′ = 0 and b from b^{x_D} = DT, the
    archetype is well-posed only when:

    - g has two distinct whole non-zero roots and a whole turning point D off the
      y-axis (else T is f's y-intercept, where DT = 1 whatever b, and the k
      interval between g(0) and D's y is empty);
    - b is a positive rational other than 1, and the printed f is ±b^x + D's y;
    - the root-sign word ("positive"/"negative") is the side of the y-axis D is on;
    - g(0), D and DT stay on a printable scale.
    """
    p = instance.params
    g, dt = p["g_expr"], p["dt"]
    x = sympy.Symbol("x")
    roots = sympy.solve(g, x)
    if len(roots) != 2 or not all(r.is_integer and r != 0 for r in roots):
        return [f"g = {g}: roots {roots} are not two whole non-zero x"]
    (xd,) = sympy.solve(sympy.diff(g, x), x)
    if not xd.is_integer or xd == 0:
        return [f"g's turning point is at x = {xd}, not a whole x off the y-axis"]
    yd, cy = g.subs(x, xd), g.subs(x, 0)
    reasons: list[str] = []
    bases = [b for b in sympy.solve(sympy.Symbol("b") ** xd - dt) if b.is_positive]
    if len(bases) != 1 or not bases[0].is_rational or bases[0] == 1:
        return [f"b^{xd} = {dt} gives no single rational base other than 1: {bases}"]
    (b,) = bases
    if sympy.simplify(p["f_expr"] - (p["f_sign"] * b**x + yd)) != 0:
        reasons.append(f"f = {p['f_expr']} is not ±{b}^x + {yd}")
    if p["root_sign"] != ("positive" if xd > 0 else "negative"):
        reasons.append(f"'{p['root_sign']} roots' but D is at x = {xd}")
    if max(abs(cy), abs(yd)) > _PE_LIMIT or max(dt.p, dt.q) > _PE_DT_LIMIT:
        reasons.append(f"g(0) = {cy}, D's y = {yd} or DT = {dt} is off the scale")
    return reasons
