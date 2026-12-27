"""
Steps for solving a linear equation or inequality in x, as an op catalogue (``OPS``)
the problem models' moves name.

Values are exact. A letter other than x (a literal equation's q) is a constant.
"""

from __future__ import annotations

import sympy

from content.steps.exact import exact
from problem_instantiation_tool.model import Op

X = sympy.Symbol("x")


class NotLinearError(ValueError):
    """The equation is not linear in x: it has no x term left, or a higher power."""


def solve(left, right) -> sympy.Expr:
    """The x with left = right, both sides linear in x."""
    poly = sympy.Poly(exact(left) - exact(right), X)
    if poly.degree() != 1:
        raise NotLinearError(f"{left} = {right}")
    coeff, const = poly.all_coeffs()
    return -const / coeff


OPS: dict[str, Op] = {
    "solve": lambda left, right: (solve(left, right),),
}
