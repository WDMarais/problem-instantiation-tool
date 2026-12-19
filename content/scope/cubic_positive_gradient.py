"""In-scope predicates (F1) for the problems in
``content.problems.cubic_positive_gradient``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.cubic_positive_gradient import cubic_positive_gradient
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(cubic_positive_gradient)
def cubic_positive_gradient_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a cubic f(x) = ax³ + bx² + cx. The tutee finds where f′(x) > 0
    (or < 0): f′, its zeros, then the region from f′'s shape. In scope when f is a
    cubic in x, the relation is strict (< or >), and f′ has two distinct real zeros
    (its discriminant 4b² − 12ac is positive), so the answer is an interval or a pair
    of rays with two critical values — checked independently of the generator."""
    g = instance.params
    x = sympy.Symbol("x")
    reasons = []
    if g["relation"] not in ("<", ">"):
        reasons.append(f"relation {g['relation']!r} is not a strict < or >")
    f = sympy.expand(g["f"])
    if f.free_symbols != {x} or not f.is_polynomial(x):
        return reasons + [f"f = {f} is not a polynomial in x"]
    poly = sympy.Poly(f, x)
    if poly.degree() != 3:
        return reasons + [f"f = {f} is not a cubic"]
    a, b, c = (poly.coeff_monomial(x**k) for k in (3, 2, 1))
    if 4 * b**2 - 12 * a * c <= 0:
        reasons.append(f"f′ of {f} has fewer than two real zeros")
    return reasons
