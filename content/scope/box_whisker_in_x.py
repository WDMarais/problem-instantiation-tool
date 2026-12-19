"""In-scope predicates (F1) for the problems in
``content.problems.box_whisker_in_x``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.box_whisker_in_x import box_whisker_in_x
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(box_whisker_in_x)
def box_whisker_in_x_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the minimum, quartiles and median as expressions in x, the
    maximum as a number, and the IQR. The tutee solves Q₃ − Q₁ = IQR for x and
    substitutes. In scope when that equation has one solution, a whole number,
    and at it the five values are whole percentages, in order, inside 0–100."""
    p = instance.params
    x = sympy.Symbol("x")
    exprs = {k: (c * x + e) / d for k, (c, e, d) in p["coeffs"].items()}
    reasons: list[str] = []
    sols = sympy.solve(sympy.Eq(exprs["q3"] - exprs["q1"], p["iqr"]), x)
    if len(sols) != 1 or not sols[0].is_integer:
        reasons.append(f"Q₃ − Q₁ = {p['iqr']} does not give one whole x: {sols}")
        return reasons
    five = [exprs[k].subs(x, sols[0]) for k in ("min", "q1", "median", "q3")]
    five.append(p["maximum"])
    if not all(sympy.sympify(v).is_integer for v in five):
        reasons.append(f"the five values {five} are not all whole percentages")
    elif not (0 <= five[0] and five[-1] <= 100):
        reasons.append(f"the five values {five} leave 0–100")
    elif any(b <= a for a, b in zip(five, five[1:])):
        reasons.append(f"the five values {five} are not in order")
    return reasons
