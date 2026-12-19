"""In-scope predicates (F1) for the problems in
``content.problems.loan_deferred_final_payment``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math
from fractions import Fraction

from content.problems.loan_deferred_final_payment import loan_deferred_final_payment
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(loan_deferred_final_payment)
def loan_deferred_final_payment_in_scope(instance: ProblemInstance) -> list[str]:
    """A loan whose first d payments are missed: the months to the final payment
    and the final payment (2025 Nov P1 7.3). Worked here without logs: the balance
    is run month by month in exact fractions — interest added, then the payment
    taken off from month d + 1 — until a month's balance with its interest is at
    most the payment; that is the final payment. In scope when the payment is a
    whole R500s, the loan takes 12 to 360 payments, the term n (from the balance
    left over) is not within 0.05 of a whole number (where A rounded or n read off
    to a few places could move the count), and every stored value is the one worked
    here, to the cent."""
    p = instance.params
    i = Fraction(str(p["rate"])) / 1200
    x, d = Fraction(p["payment"]), p["missed"]
    out = []
    if p["payment"] % 500:
        out.append(f"payment {p['payment']} is not in R500s")
    balance = Fraction(p["loan"]) * (1 + i) ** d
    grown, paid = balance, 0
    while balance * (1 + i) > x:
        balance = balance * (1 + i) - x
        paid += 1
        if paid > 360:
            return [*out, "the loan takes more than 360 payments"]
    if paid + 1 < 12:
        out.append(f"the loan takes {paid + 1} payments, under a year")
    # the last payment, as a fraction of one, gives n − ⌊n⌋
    part = -math.log(1 - float(balance * i / x)) / math.log(1 + float(i))
    if part < 0.05 or part > 0.95:
        out.append(f"n = {paid + part:.4f} is too near a whole number")
    want = {
        "grown": grown,
        "n": paid + Fraction(part),
        "months": d + paid + 1,
        "part": Fraction(part),
        "left": balance,
        "final": balance * (1 + i),
    }
    for key, value in want.items():
        if abs(Fraction(str(p[key])) - value) > Fraction(1, 100):
            out.append(f"{key} stored as {p[key]}, expected {float(value):.4f}")
    return out
