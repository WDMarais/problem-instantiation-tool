"""
Steps with the definition of a logarithm, log_b k = c exactly when b^c = k, as an op
catalogue (``OPS``) the problem models' moves name
(``problem_instantiation_tool.model``).

A base is positive and not 1. Values are exact. An op takes a move's resolved inputs
as keyword arguments and returns one value per result. What is left once the log is
gone is exponents, so those moves are ``content.steps.exponents``'s.
"""

from __future__ import annotations

import sympy

from content.steps.exact import exact
from problem_instantiation_tool.model import Op


class NotABaseError(ValueError):
    """A log's base must be positive and not 1."""


class NoOneBaseError(ValueError):
    """b^c = k does not give one base b: c is 0, or k is 1 or not positive."""


class NoExactBaseError(ValueError):
    """The base is not a rational number."""


def _base(value) -> sympy.Rational:
    b = exact(value)
    if not b.is_Rational or b <= 0 or b == 1:
        raise NotABaseError(f"{b}")
    return b


def exponential_form(base, value, of) -> tuple:
    """log_b k = c read as b^c = k: the power's base, its exponent and its value. The
    one that is unknown is a symbol."""
    if not isinstance(base, sympy.Symbol):
        base = _base(base)
    return base, exact(value), exact(of)


def base_of(of, value) -> sympy.Rational:
    """log_x k = c, so x^c = k: the one positive x, as a base can't be negative."""
    k, c = exact(of), exact(value)
    if c == 0 or k <= 0 or k == 1:
        raise NoOneBaseError(f"x^{c} = {k}")
    b = k ** (1 / c)
    if not b.is_Rational:
        raise NoExactBaseError(f"x^{c} = {k} gives {b}")
    return b


def to_log(base, letter: str) -> sympy.Expr:
    """letter = b^c read as a log: c = log_b letter."""
    return sympy.log(sympy.Symbol(letter)) / sympy.log(_base(base))


def to_power(base, letter: str) -> sympy.Expr:
    """letter = log_b k read as a power: k = b^letter."""
    return _base(base) ** sympy.Symbol(letter)


OPS: dict[str, Op] = {
    "exponential_form": lambda base, value, of: (exponential_form(base, value, of),),
    "base_of": lambda of, value: (base_of(of, value),),
    "to_log": lambda base, letter: (to_log(base, letter),),
    "to_power": lambda base, letter: (to_power(base, letter),),
}
