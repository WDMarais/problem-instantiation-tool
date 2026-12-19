"""In-scope predicates (F1) for the problems in
``content.problems.derivative_split_quotient``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.derivative_split_quotient import derivative_split_quotient
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(derivative_split_quotient)
def derivative_split_quotient_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: y = (a·x^p + b·x^q)/x^m, asked for dy/dx. In scope when the
    numerator has two distinct nonzero terms (else there is nothing to split) over
    a genuine power of x (m ≥ 1), and the stored derivative is the quotient's
    derivative — differentiated fresh, as a quotient, with sympy."""
    p = instance.params
    a, b, m = p["a"], p["b"], p["m"]
    reasons: list[str] = []
    if a == 0 or b == 0 or p["p"] == p["q"]:
        reasons.append("the numerator is a single term: nothing to split")
    if m < 1:
        reasons.append(f"m = {m}: the denominator is not a power of x")
    if reasons:
        return reasons
    x = sympy.Symbol("x")
    y = (a * x ** p["p"] + b * x ** p["q"]) / x**m
    if sympy.simplify(sympy.diff(y, x) - p["derivative"]) != 0:
        reasons.append(f"dy/dx is {sympy.diff(y, x)}, stored {p['derivative']}")
    return reasons
