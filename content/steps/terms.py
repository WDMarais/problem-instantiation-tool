"""
A polynomial as its coefficients, for the step ops whose result is an expansion.

An expansion is held as its numbers, not as an expression: ``same`` compares
expressions by value, so the unexpanded brackets equal their expansion, and copying
the line above would pass.
"""

from __future__ import annotations

import sympy


class NotAPolynomialError(ValueError):
    """The expression is not a polynomial in the letter, or is past the degree the
    step's results have room for."""


def coefficients(f, letter: sympy.Symbol, degree: int) -> tuple[sympy.Expr, ...]:
    """f multiplied out: its coefficients from ``letter**degree`` down to the
    constant, 0 for a term that isn't there."""
    f = sympy.sympify(f)
    if not f.is_polynomial(letter):
        raise NotAPolynomialError(f"{f} in {letter}")
    poly = sympy.Poly(f, letter)
    if poly.degree() > degree:
        raise NotAPolynomialError(f"{f} is past {letter}^{degree}")
    return tuple(poly.coeff_monomial(letter**n) for n in range(degree, -1, -1))


def polynomial(terms, letter: sympy.Symbol) -> sympy.Expr:
    """The expression with those coefficients, the highest power first."""
    powers = range(len(terms) - 1, -1, -1)
    return sum((c * letter**n for c, n in zip(terms, powers)), sympy.S.Zero)
