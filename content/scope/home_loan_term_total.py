"""In-scope predicates (F1) for the problems in
``content.problems.home_loan_term_total``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import math

from content.problems.home_loan_term_total import home_loan_term_total
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(home_loan_term_total)
def home_loan_term_total_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the price, the deposit, the rate (p.a. compounded monthly), the
    monthly instalment and a whole number of years Y. The tutee takes the loan as
    price less deposit, solves the present-value annuity for n by logs, then adds
    Y years of instalments to the deposit. In scope when the deposit leaves a
    loan, the instalment beats the first month's interest (else the debt never
    clears), and the loan is still being repaid at the end of year Y."""
    p = instance.params
    reasons: list[str] = []
    loan = p["price"] - p["deposit"]
    if loan <= 0:
        reasons.append(f"a deposit of {p['deposit']} leaves no loan")
        return reasons
    i = p["rate"] / 1200
    if p["payment"] <= loan * i:
        reasons.append(
            f"an instalment of {p['payment']} does not beat the interest "
            f"{loan * i:.2f}: the loan never clears"
        )
        return reasons
    months = -math.log(1 - loan * i / p["payment"]) / math.log(1 + i)
    if not 1 <= p["years_on"] <= months / 12:
        reasons.append(
            f"Y = {p['years_on']} is not a whole year within the "
            f"{months:.2f}-month term"
        )
    return reasons
