"""
Steps for money grown with interest compounded monthly, as an op catalogue
(``OPS``) the problem models' moves name.

From A = P(1 + i)^n: the growth factor A/P, its n-th root less 1 for the monthly
rate i, and r = 1200·i for the nominal annual rate as a percentage. A rate a
memo rounds is rounded a half up, as a calculator shows it; the effective rate
1 + i_eff = (1 + r/1200)^12 is worked from that rounded r. Values are exact: the
roots stay symbolic, and rounding evaluates them to well past the places kept.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

import sympy

from content.steps.exact import exact
from problem_instantiation_tool.model import Op

_DIGITS = 40  # evaluation precision behind every rounding


def growth(principal, amount) -> sympy.Rational:
    """A/P: what each rand became."""
    return exact(amount) / exact(principal)


def monthly(factor, months: int) -> sympy.Expr:
    """i = (A/P)^(1/n) − 1, the rate per month."""
    return exact(factor) ** sympy.Rational(1, months) - 1


def rounded(value, places: int) -> sympy.Rational:
    """``value`` to ``places`` decimals, a half up."""
    digits = Decimal(str(sympy.N(value, _DIGITS)))
    kept = digits.quantize(Decimal(1).scaleb(-places), ROUND_HALF_UP)
    return sympy.Rational(str(kept))


def nominal(i) -> tuple[sympy.Expr, sympy.Rational]:
    """r = 1200·i as a percentage: exact, and to one decimal place."""
    rate_exact = 1200 * exact(i)
    return rate_exact, rounded(rate_exact, 1)


def effective(rate) -> sympy.Rational:
    """i_eff = (1 + r/1200)^12 − 1, as a percentage, from r as a percentage."""
    return ((1 + exact(rate) / 1200) ** 12 - 1) * 100


OPS: dict[str, Op] = {
    "growth": lambda principal, amount: (growth(principal, amount),),
    "monthly": lambda factor, months: (monthly(factor, months),),
    "nominal": nominal,
    "effective": lambda rate: (effective(rate),),
}
