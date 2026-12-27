"""
Steps for solving a linear equation or inequality in x, as an op catalogue (``OPS``)
the problem models' moves name.

A side is held as its x coefficient and the rest, so an expansion's result is the
numbers in "−6x + 8": given as an expression, the unexpanded bracket is equal to it
and copying the line above would pass. The x terms go to the left, as the memos put
them.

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


def expand(factor, bracket) -> tuple[sympy.Expr, sympy.Expr]:
    """factor·(mx + n) multiplied out: the x coefficient and the constant."""
    poly = sympy.Poly(exact(bracket), X)
    if poly.degree() != 1:
        raise NotLinearError(f"the bracket ({bracket})")
    m, n = poly.all_coeffs()
    return exact(factor) * m, exact(factor) * n


def gather(left_x, left_rest, right_x, right_rest) -> tuple[sympy.Expr, sympy.Expr]:
    """left_x·x + left_rest = right_x·x + right_rest with the x terms on the left and
    the rest on the right: the one x coefficient and the one right-hand side."""
    return exact(left_x) - exact(right_x), exact(right_rest) - exact(left_rest)


def divide(coeff, rest) -> sympy.Expr:
    """x from coeff·x = rest."""
    if exact(coeff) == 0:
        raise NotLinearError(f"0x = {rest}")
    return exact(rest) / exact(coeff)


OPS: dict[str, Op] = {
    "solve": lambda left, right: (solve(left, right),),
    "expand": expand,
    "add_constants": lambda a, b: (exact(a) + exact(b),),
    "gather": gather,
    "divide": lambda coeff, rest: (divide(coeff, rest),),
    "make_subject": lambda coeff, rest: (divide(coeff, rest),),
}
