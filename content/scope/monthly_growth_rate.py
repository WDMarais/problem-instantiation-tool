"""In-scope predicates (F1) for the problems in
``content.problems.monthly_growth_rate``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import sympy

from content.problems.monthly_growth_rate import monthly_growth_rate
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(monthly_growth_rate)
def monthly_growth_rate_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a deposit of P rand grown to A rand in n months, compounded
    monthly at r% p.a. The tutee finds r to one decimal place, then the effective
    rate from it. In scope when P is a whole number of rand, A is to the cent and
    more than P, n is a whole number of months from 2 to 24, and the rate the
    numbers give, 1200·((A/P)^(1/n) − 1), lies within the corpus's 4 % to 15 % —
    worked in decimals here, independently of the generator."""
    g = instance.params
    principal, amount, months = g["principal"], g["amount"], g["months"]
    reasons = []
    if not isinstance(principal, int) or principal <= 0:
        reasons.append(f"P = {principal!r} is not a positive whole number of rand")
    cents = sympy.Rational(amount) * 100
    if cents.q != 1:
        reasons.append(f"A = {amount} is not to the cent")
    if not isinstance(months, int) or not 2 <= months <= 24:
        reasons.append(f"n = {months!r} is not 2 to 24 months")
    if reasons:
        return reasons
    if amount <= principal:
        return [f"A = {amount} has not grown from P = {principal}"]
    rate = 1200 * ((float(amount) / principal) ** (1 / months) - 1)
    if not 3.95 <= rate < 15.05:
        reasons.append(f"r = {rate:.3f} % is outside 4 % to 15 %")
    return reasons
