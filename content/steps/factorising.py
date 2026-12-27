"""
Steps for factorising a quadratic, as an op catalogue (``OPS``) the problem models'
moves name.

A factorised quadratic is held as its constant ``k`` and its linear factors as a set:
2x² − 10x + 12 is k = 2 and {x − 2, x − 3}, and a repeated factor is in the set once.
Not as one expression: two expressions are the same value when their difference is 0,
so the quadratic copied off the page would pass for its own factorisation.

How a quadratic ax² + bx + c factorises is three different moves by its shape, so it
is three ops: ``common_factor`` (c = 0), ``difference_of_squares`` (b = 0) and
``trinomial`` (neither). Each refuses the other shapes. Values are exact.
"""

from __future__ import annotations

import sympy

from content.steps.exact import exact
from problem_instantiation_tool.model import Op

X = sympy.Symbol("x")


class FactoriseShapeError(ValueError):
    """The quadratic is not the shape the op factorises: a trinomial op given a
    missing term, or a quadratic with no x² term."""


class NotFactorisableError(ValueError):
    """The quadratic has no linear factors over the rationals."""


def _linear_factors(a, b, c) -> tuple[sympy.Expr, frozenset]:
    """ax² + bx + c as (k, its linear factors), the factors with whole coefficients
    and no common number left in them."""
    a, b, c = exact(a), exact(b), exact(c)
    if a == 0:
        raise FactoriseShapeError("no x² term")
    k, powers = sympy.factor_list(a * X**2 + b * X + c, X)
    if any(sympy.degree(f, X) != 1 for f, _ in powers):
        raise NotFactorisableError(f"{a}x² + {b}x + {c}")
    return k, frozenset(f for f, _ in powers)


def trinomial(a, b, c) -> tuple[sympy.Expr, frozenset]:
    """ax² + bx + c with all three terms, as k and its brackets."""
    if exact(b) == 0 or exact(c) == 0:
        raise FactoriseShapeError(f"b = {b}, c = {c}: not three terms")
    return _linear_factors(a, b, c)


def common_factor(a, b) -> tuple[sympy.Expr, frozenset]:
    """ax² + bx with its common factor taken out, k·x(x − r): k, and x and the
    bracket."""
    if exact(b) == 0:
        raise FactoriseShapeError("ax² alone: nothing left to take a factor out of")
    return _linear_factors(a, b, 0)


def difference_of_squares(a, c) -> tuple[sympy.Expr, frozenset]:
    """ax² + c as k(x − r)(x + r): k and the two brackets."""
    if exact(c) == 0:
        raise FactoriseShapeError("ax² alone: no second square")
    return _linear_factors(a, 0, c)


OPS: dict[str, Op] = {
    "trinomial": trinomial,
    "common_factor": common_factor,
    "difference_of_squares": difference_of_squares,
}
