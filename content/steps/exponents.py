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
N = sympy.Symbol("n")  # the letter in an exponent
X = sympy.Symbol("x")  # the letter a monomial is in


class NotRationalRootsError(ValueError):
    """The quadratic in u has no real roots, or roots that are not rational."""


class LetterLeftError(ValueError):
    """The letter does not cancel between two exponents, so no number is left."""


class NoCommonBaseError(ValueError):
    """The two numbers are not powers of one number."""


class UnlikeTermsError(ValueError):
    """Two terms with different powers of x were to be collected into one."""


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


def one_power(power_base: int, base: int, offset) -> sympy.Expr:
    """(b^p)^n · b^offset as one power of b: its exponent, p·n + offset."""
    return prime_powers.exact_power(int(power_base), int(base)) * N + exact(offset)


def weighted_bracket(base, k, hi, m, lo) -> sympy.Expr:
    """k·b^hi − m·b^lo = b^lo · (k·b^(hi − lo) − m): the bracket's value. The letter
    in hi and lo has to cancel in hi − lo."""
    gap = sympy.expand(exact(hi) - exact(lo))
    if not gap.is_Integer:
        raise LetterLeftError(f"{hi} less {lo} is {gap}, not a whole number")
    return exact(k) * exact(base) ** gap - exact(m)


def quotient(base, top, bottom) -> sympy.Expr:
    """b^top / b^bottom = b^(top − bottom), its value: the letter has to cancel."""
    gap = sympy.expand(exact(top) - exact(bottom))
    if not gap.is_Integer:
        raise LetterLeftError(f"{top} less {bottom} is {gap}, not a whole number")
    return exact(base) ** gap


def monomial_power(coef, index, power) -> tuple[sympy.Expr, sympy.Expr]:
    """(c·x^i)^p = c^p · x^(ip), for x > 0: the new number and index."""
    return exact(coef) ** exact(power), exact(index) * exact(power)


def monomial_product(coef, index, by_coef, by_index) -> tuple[sympy.Expr, sympy.Expr]:
    """c·x^i · d·x^j = cd · x^(i+j): the new number and index."""
    return exact(coef) * exact(by_coef), exact(index) + exact(by_index)


def less_a_power(coef, index, less_index) -> sympy.Expr:
    """c·x^i − x^j with i = j, collected: (c − 1)·x^i."""
    if exact(index) != exact(less_index):
        raise UnlikeTermsError(f"x^({index}) and x^({less_index}) are not like terms")
    return (exact(coef) - 1) * X ** exact(index)


def as_power(value) -> tuple[int, int]:
    """r^m = value for the smallest whole r: 8 = 2^3, 1/9 = 3^(-2), 6 = 6^1."""
    v = exact(value)
    if not v.is_Rational or v <= 0 or v == 1 or 1 not in (v.p, v.q):
        raise prime_powers.NotAPowerError(f"{v} is not a power of a whole number")
    size, sign = (v.p, 1) if v > 1 else (v.q, -1)
    r, m = sympy.perfect_power(int(size)) or (size, 1)
    return int(r), sign * int(m)


def common_base(base, value) -> tuple[sympy.Rational, int, int]:
    """base = r^m and value = r^n, as (r, m, n): the base itself where that does it
    (81 = 9^2), then the base turned over (8 = 2^3 for 1/2), then the smallest r."""
    b, v = exact(base), exact(value)
    root, inner = as_power(b)
    n = 0
    if v != 1:
        other, n = as_power(v)
        if other != root:
            raise NoCommonBaseError(f"{b} and {v}")
    whole = sympy.Rational(n, inner)
    if whole.q == 1 and (whole >= 0 or b > 1):
        return b, 1, int(whole)
    if whole.q == 1:
        return 1 / b, -1, -int(whole)
    return exact(root), inner, n


def equate(coefficient, power) -> sympy.Rational:
    """r^(m x) = r^n: the exponents are equal, m x = n, so x = n/m."""
    return sympy.Rational(int(power), int(coefficient))


def power(base, exponent) -> sympy.Expr:
    """b^c, worked out."""
    return exact(base) ** exact(exponent)


def power_of_power(base, inner, outer) -> sympy.Expr:
    """(r^m)^c = r^(m c), worked out."""
    return exact(base) ** (exact(inner) * exact(outer))


def undo(exponent) -> sympy.Rational:
    """The power that undoes ^c: x^c = k, so x = k^(1/c)."""
    return 1 / exact(exponent)


OPS: dict[str, Op] = {
    "as_power": as_power,
    "common_base": common_base,
    "equate": lambda coefficient, power: (equate(coefficient, power),),
    "power": lambda base, exponent: (power(base, exponent),),
    "power_of_power": lambda base, inner, outer: (power_of_power(base, inner, outer),),
    "undo": lambda exponent: (undo(exponent),),
    "power_alone": lambda total, coefficient: (power_alone(total, coefficient),),
    "split": lambda base, offset, sign: (split(base, offset, sign),),
    "in_u": lambda a, b, c: (in_u(a, b, c),),
    "u_roots": lambda quadratic: (u_roots(quadratic),),
    "positive_only": lambda values: (positive_only(values),),
    "equate_each": lambda values, base: (equate_each(values, base),),
    "cancelled": lambda top, bottom: (cancelled(top, bottom),),
    "one_power": lambda power_base, base, offset: (
        one_power(power_base, base, offset),
    ),
    "weighted_bracket": lambda base, k, hi, m, lo: (
        weighted_bracket(base, k, hi, m, lo),
    ),
    "quotient": lambda base, top, bottom: (quotient(base, top, bottom),),
    "times": lambda a, b: (exact(a) * exact(b),),
    "monomial_power": monomial_power,
    "monomial_product": monomial_product,
    "less_a_power": lambda coef, index, less_index: (
        less_a_power(coef, index, less_index),
    ),
}
