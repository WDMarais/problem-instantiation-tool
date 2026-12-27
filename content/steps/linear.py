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

KEPT, REVERSED = "kept", "reversed"  # what dividing does to the inequality signs


class EmptyRangeError(ValueError):
    """lower < x < upper with lower not below upper: no x satisfies it."""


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


def excluded(first, second) -> frozenset:
    """The x-values that make a denominator (each linear in x) 0."""
    return frozenset(solve(d, 0) for d in (first, second))


def clear_fractions(num_1, den_1, num_2, den_2) -> sympy.Expr:
    """num_1/den_1 + num_2/den_2 times den_1·den_2, each bracket left as it is."""
    return exact(num_1) * exact(den_2) + exact(num_2) * exact(den_1)


def expand_quadratic(expr) -> tuple[sympy.Expr, sympy.Expr]:
    """x-multiples of brackets multiplied out and gathered: the x² and x
    coefficients. There is no constant, since every term has the factor x."""
    poly = sympy.Poly(exact(expr), X)
    if poly.degree() > 2 or poly.eval(0) != 0:
        raise NotLinearError(f"{expr} is not ax² + bx")
    return poly.coeff_monomial(X**2), poly.coeff_monomial(X)


def cancel_squares(square, x_coeff, right) -> tuple[sympy.Expr, sympy.Expr]:
    """square·x² + x_coeff·x = right, with the same x² term taken from both sides:
    the x coefficient and the constant left on the right."""
    poly = sympy.Poly(exact(right), X)
    if poly.coeff_monomial(X**2) != square:
        raise NotLinearError(f"{square}x² does not cancel in {right}")
    return exact(x_coeff), poly.eval(0)


def divide_parts(coeff, first, second) -> tuple[sympy.Expr, sympy.Expr, str]:
    """first < coeff·x < second divided through: the two outer parts in the order
    they stand, and whether the signs are kept or (a negative divisor) reversed."""
    signs = REVERSED if exact(coeff) < 0 else KEPT
    return divide(coeff, first), divide(coeff, second), signs


def between(first, second, signs: str) -> tuple[sympy.Expr, sympy.Expr]:
    """first < x < second, or first > x > second when the signs are reversed,
    written smaller end first: lower < x < upper."""
    lower, upper = (second, first) if signs == REVERSED else (first, second)
    if not exact(lower) < exact(upper):
        raise EmptyRangeError(f"{lower} < x < {upper}")
    return lower, upper


OPS: dict[str, Op] = {
    "solve": lambda left, right: (solve(left, right),),
    "expand": expand,
    "add_constants": lambda a, b: (exact(a) + exact(b),),
    "gather": gather,
    "divide": lambda coeff, rest: (divide(coeff, rest),),
    "make_subject": lambda coeff, rest: (divide(coeff, rest),),
    "excluded": lambda first, second: (excluded(first, second),),
    "clear_fractions": lambda num_1, den_1, num_2, den_2: (
        clear_fractions(num_1, den_1, num_2, den_2),
    ),
    "expand_quadratic": expand_quadratic,
    "cancel_squares": cancel_squares,
    "subtract_from_parts": lambda b, first, second: (
        exact(first) - exact(b),
        exact(second) - exact(b),
    ),
    "divide_parts": divide_parts,
    "between": between,
}
