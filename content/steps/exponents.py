"""
Steps with the laws of exponents, as an op catalogue (``OPS``) the problem models'
moves name (``problem_instantiation_tool.model``).

A step's result is what the memo's line adds, never the line itself: writing
b^x(b^k + 1) for b^(x+k) + b^x changes nothing about its value, so a line taken whole
would be "correct" for a student who copied the line above. So taking out a common
power gives the bracket's value (``prime_powers.bracket``), and so on. Values are
exact. An op takes a move's resolved inputs as keyword arguments and returns one
value per result.
"""

from __future__ import annotations

import sympy

from content.steps.exact import exact
from problem_instantiation_tool.model import Op


def power_alone(total, coefficient) -> sympy.Expr:
    """coefficient · b^x = total, both sides divided by the coefficient: b^x."""
    if exact(coefficient) == 0:
        raise ZeroDivisionError("0 · b^x: no dividing by the coefficient")
    return exact(total) / exact(coefficient)


OPS: dict[str, Op] = {
    "power_alone": lambda total, coefficient: (power_alone(total, coefficient),),
}
