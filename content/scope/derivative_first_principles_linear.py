"""In-scope predicates (F1) for the problems in
``content.problems.derivative_first_principles_linear``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.derivative_first_principles_linear import (
    derivative_first_principles_linear,
)
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(derivative_first_principles_linear)
def derivative_first_principles_linear_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a line f(x) = bx + c, asked for f′(x) from first principles. In
    scope when f is a genuine line (b ≠ 0: a constant function makes the
    difference quotient 0/h, a different ask) and the graded numerator and
    derivative are what the definition gives — the limit taken fresh with sympy
    from the printed coefficients, not read from the draw."""
    p = instance.params
    b, c = p["b"], p["c"]
    reasons: list[str] = []
    if b == 0:
        reasons.append("b = 0: f is constant, not a line")
        return reasons
    x, h = sympy.symbols("x h")
    f = sympy.Lambda(x, b * x + c)
    numerator = sympy.expand(f(x + h) - f(x))
    if sympy.simplify(numerator - p["difference"]) != 0:
        reasons.append(f"f(x+h) − f(x) = {numerator}, stored {p['difference']}")
    limit = sympy.limit(numerator / h, h, 0)
    if sympy.simplify(limit - p["derivative"]) != 0:
        reasons.append(f"the limit is {limit}, stored {p['derivative']}")
    return reasons
