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

from content.steps import prime_powers
from content.steps.exact import exact
from problem_instantiation_tool.model import Op

U = sympy.Symbol("u")  # u = k^x, in a quadratic in a power


class NotRationalRootsError(ValueError):
    """The quadratic in u has no real roots, or roots that are not rational."""


def power_alone(total, coefficient) -> sympy.Expr:
    """coefficient · b^x = total, both sides divided by the coefficient: b^x."""
    if exact(coefficient) == 0:
        raise ZeroDivisionError("0 · b^x: no dividing by the coefficient")
    return exact(total) / exact(coefficient)


def split(base, offset, sign) -> sympy.Expr:
    """±b^(x+offset) = ±b^offset · b^x: the number in front of b^x."""
    return exact(sign) * exact(base) ** exact(offset)


def in_u(a, b, c) -> sympy.Expr:
    """a·k^(2x) + b·k^x + c with u = k^x, so k^(2x) = (k^x)² = u²."""
    return exact(a) * U**2 + exact(b) * U + exact(c)


def u_roots(quadratic) -> frozenset:
    """The rational u where the quadratic is 0, by any method."""
    found = sympy.roots(sympy.Poly(quadratic, U))
    if not found or not all(r.is_Rational for r in found):
        raise NotRationalRootsError(f"{quadratic} = 0")
    return frozenset(found)


def positive_only(values) -> frozenset:
    """The u kept: k^x is positive for every x, so u ≤ 0 is rejected."""
    return frozenset(u for u in values if u > 0)


def exponent_of(value, base: int) -> int:
    """The whole n (negative for a fraction) with base^n = value, base a prime."""
    v = exact(value)
    if not v.is_Rational:
        raise prime_powers.NotAPowerError(f"{v} is not a power of {base}")
    if v.p == 1:
        return -prime_powers.exact_power(int(v.q), int(base))
    if v.q == 1:
        return prime_powers.exact_power(int(v.p), int(base))
    raise prime_powers.NotAPowerError(f"{v} is not a power of {base}")


def equate_each(values, base: int) -> frozenset:
    """k^x = u for each u: u written as a power of k, and the exponents equated."""
    return frozenset(exponent_of(u, base) for u in values)


def cancelled(top, bottom) -> sympy.Expr:
    """(b^x · top)/(b^x · bottom): b^x cancels, and the number left in lowest terms."""
    if exact(bottom) == 0:
        raise ZeroDivisionError("nothing over 0")
    return exact(top) / exact(bottom)


OPS: dict[str, Op] = {
    "power_alone": lambda total, coefficient: (power_alone(total, coefficient),),
    "split": lambda base, offset, sign: (split(base, offset, sign),),
    "in_u": lambda a, b, c: (in_u(a, b, c),),
    "u_roots": lambda quadratic: (u_roots(quadratic),),
    "positive_only": lambda values: (positive_only(values),),
    "equate_each": lambda values, base: (equate_each(values, base),),
    "cancelled": lambda top, bottom: (cancelled(top, bottom),),
}
