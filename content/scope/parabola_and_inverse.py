"""In-scope predicate (F1) for ``content.problems.parabola_and_inverse``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.parabola_and_inverse import parabola_and_inverse
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

_EDGE = 16  # how far up or down the figure goes
_SIDE = 4  # and how far left or right


@in_scope_of(parabola_and_inverse)
def parabola_and_inverse_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a point P on y = ax², and the half of the real line f is defined on.
    In scope when P gives one a that is whole or one over a whole number, P is on that
    half, and the figure holds it."""
    p = instance.params
    x, y = (sympy.sympify(v) for v in p["P"])
    if x == 0:
        return ["every a fits (0; 0)" if y == 0 else "P is on the y-axis"]
    if y == 0:
        return ["P is on the x-axis, so f is flat"]
    reasons = []
    if not (x.is_Integer and y.is_Integer):
        reasons.append(f"P({x}; {y}) is not at whole numbers")
    low, high = p["domain"].inf, p["domain"].sup
    if (low, high) not in ((0, sympy.oo), (-sympy.oo, 0)):
        reasons.append(f"{p['domain']} is not one side of the turning point")
    elif x not in p["domain"]:
        reasons.append("P is not on the half drawn")
    if abs(y) > _EDGE or abs(x) > _SIDE:
        reasons.append("P is off the figure")
    a = y / x**2
    if not (a.is_Integer or (1 / a).is_Integer):
        reasons.append(f"a = {a}")
    elif max(abs(a), abs(1 / a)) > 4:
        reasons.append(f"a = {a} is too steep or too flat")
    return reasons
