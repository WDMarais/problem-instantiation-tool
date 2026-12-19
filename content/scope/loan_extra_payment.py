"""In-scope predicates (F1) for the problems in
``content.problems.loan_extra_payment``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math
from fractions import Fraction

from content.problems.loan_extra_payment import loan_extra_payment
from content.scope import in_scope_of


@in_scope_of(loan_extra_payment)
def loan_extra_payment_in_scope(inst) -> list[str]:
    """A loan, an extra payment, and how much sooner it is paid off (2024 Nov P1
    7.3). In scope when the instalment clears the loan over its term (to the cent),
    the extra payment comes with an instalment that leaves at least a year to go
    and does not clear the loan, the new term is not within 0.05 of a whole number
    of months (where the method would decide the answer), and every stored value
    is the one worked here, with exact rationals, from the printed numbers."""
    p = inst.params
    out = []
    i = Fraction(str(p["rate"])) / 1200
    n_all = 12 * p["years"]

    def pv(x, n):
        return x * (1 - (1 + i) ** -n) / i

    def to_cents(q):
        return Fraction(math.floor(q * 100 + Fraction(1, 2)), 100)

    x = to_cents(Fraction(p["loan"]) / pv(Fraction(1), n_all))
    if Fraction(str(p["instalment"])) != x:
        out.append(f"instalment {p['instalment']}, expected {float(x)}")
    if not 1 <= p["k"] <= n_all - 12:
        return [*out, f"extra payment with instalment {p['k']} of {n_all}"]
    left = n_all - p["k"]
    owed = to_cents(pv(x, left))
    reduced = owed - p["extra"]
    if not 0 < reduced:
        return [*out, "the extra payment clears the loan"]
    n = -math.log(1 - float(reduced * i / x)) / math.log(1 + float(i))
    if abs(n - round(n)) < 0.05:
        out.append(f"n = {n:.4f} is too near a whole number")
    want = {
        "paid": x * n_all,
        "interest": x * n_all - p["loan"],
        "owed": owed,
        "reduced": reduced,
        "earlier": left - math.ceil(n),
    }
    for key, value in want.items():
        if abs(Fraction(str(p[key])) - value) > Fraction(1, 1000):
            out.append(f"{key} stored as {p[key]}, expected {float(value)}")
    return out
