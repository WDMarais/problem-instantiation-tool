"""
A loan, an extra payment, and how much sooner it is paid off —
``loan_extra_payment`` (2024 Nov P1 7.3, 9 marks).

Printed: a loan of P granted on the 1st of a month at r% p.a. compounded
monthly, repaid over Y years by N = 12Y monthly instalments x (to the cent), the
first a month after the loan. The parts:

- **total_interest** (7.3.1, 2): the instalments come to x·N; the interest is
  x·N − P;
- **months_earlier** (7.3.2, 7): on the date of instalment k the borrower pays
  x plus an extra E, then carries on with x. The balance just after
  instalment k is the present value of the R = N − k instalments still to come,
  x[1 − (1 + i)^(−R)]/i with i = r/1200 (to the cent); less E it is the new
  balance B. B = x[1 − (1 + i)^(−n)]/i gives n by logs; the loan is cleared
  after ⌈n⌉ more payments (the last a smaller one), so ``R − ⌈n⌉`` months
  sooner. The date is printed, so k is counted off the calendar.

**The draw.** P from R50 000 to R400 000 in R10 000s, r from the rates below,
Y from 3 to 8 years, the month and year the loan starts, k so that at least a
year of instalments is left, and E in R1 000s up to 60% of the balance. A small
E can leave the payoff in the same month (0 months sooner): well posed, kept.
Rejected: an n within 0.05 of a whole number, where the present-value route and
the future-value route (which differ by the cents x was rounded to) could land
on different sides of it, so the answer would turn on the method. The source:
R100 000 at 13,5% over 5 years, x = R2 300,98, E = R20 000 with instalment 24
(1 March 2024); balance R67 804,94, then n = 23,83, so 36 − 24 = 12 months.

Engine-graded: the total paid, the interest, the balance after instalment k, the
balance less E, and the months sooner. n, i and the two substitutions are
hand-marked.
"""

from __future__ import annotations

import math
import random
from decimal import ROUND_HALF_UP, Decimal

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

PRINCIPALS = range(50_000, 400_001, 10_000)
RATES = (9, 10.5, 11, 11.5, 12, 12.5, 13.5, 14, 15)
YEARS = range(3, 9)
START_YEARS = range(2018, 2025)
LEFT = 12  # instalments still to come after the extra payment, at least
EXTRA_SHARE = 0.6
NEAR_WHOLE = 0.05

_MONEY = {"kind": "numeric_equality", "tolerance": 0.01, "rel_tol": 1e-4}


class MonthsNearWholeError(ValueError):
    """The new term n is too near a whole number to count its months safely."""


def cents(x: float) -> float:
    """An amount to the cent, a half up, as a calculator and a memo round it."""
    return float(Decimal(repr(x)).quantize(Decimal("0.01"), ROUND_HALF_UP))


def instalment(loan: float, rate: float, months: int) -> float:
    """x that clears ``loan`` in ``months`` instalments, i = rate/1200, to the
    cent."""
    i = rate / 1200
    return cents(loan * i / (1 - (1 + i) ** -months))


def balance(x: float, rate: float, left: int) -> float:
    """The present value of the ``left`` instalments still to come, to the cent."""
    i = rate / 1200
    return cents(x * (1 - (1 + i) ** -left) / i)


def months_for(owed: float, x: float, rate: float) -> float:
    """n with x[1 − (1 + i)^(−n)]/i = owed."""
    i = rate / 1200
    return -math.log(1 - owed * i / x) / math.log(1 + i)


def solve(drawn: dict) -> dict:
    """The drawn loan with every answer."""
    p, r, k = drawn["loan"], drawn["rate"], drawn["k"]
    n_all = 12 * drawn["years"]
    x = instalment(p, r, n_all)
    left = n_all - k
    owed = balance(x, r, left)
    reduced = round(owed - drawn["extra"], 2)
    n = months_for(reduced, x, r)
    if abs(n - round(n)) < NEAR_WHOLE:
        raise MonthsNearWholeError(f"n = {n}")
    paid = round(x * n_all, 2)
    return {
        **drawn,
        "months": n_all,
        "instalment": x,
        "paid": paid,
        "interest": round(paid - p, 2),
        "left": left,
        "owed": owed,
        "reduced": reduced,
        "n": n,
        "payments": math.ceil(n),
        "earlier": left - math.ceil(n),
    }


def _gen(rng: random.Random) -> dict:
    while True:
        p = rng.choice(PRINCIPALS)
        r = rng.choice(RATES)
        years = rng.choice(YEARS)
        k = rng.randrange(1, 12 * years - LEFT + 1)
        x = instalment(p, r, 12 * years)
        owed = balance(x, r, 12 * years - k)
        top = int(EXTRA_SHARE * owed) // 1000
        if top < 1:
            continue
        drawn = {
            "loan": p,
            "rate": r,
            "years": years,
            "start_month": rng.randrange(1, 13),
            "start_year": rng.choice(START_YEARS),
            "k": k,
            "extra": 1000 * rng.randrange(1, top + 1),
        }
        try:
            return solve(drawn)
        except MonthsNearWholeError:
            continue


def source_params() -> dict:
    """The source's loan (2024 Nov P1 7.3): R100 000 on 1 March 2022 at 13,5%
    over 5 years; R20 000 extra with the 24th instalment, on 1 March 2024."""
    return solve(
        {
            "loan": 100_000,
            "rate": 13.5,
            "years": 5,
            "start_month": 3,
            "start_year": 2022,
            "k": 24,
            "extra": 20_000,
        }
    )


def _money(key: str, part: str) -> dict:
    return {**_MONEY, "marks_possible": 1, "param_key": key, "part": part}


loan_extra_payment = Problem(
    id="loan_extra_payment",
    type_id="loan_extra_payment",
    name="A loan, an extra payment, and how much sooner it is paid off",
    artifact_type="practice",
    problem_spec=_gen,
    # five answer marks of the 9; n, i and the two substitutions by hand
    verifier_spec=[
        _money("paid", "total_interest"),
        _money("interest", "total_interest"),
        _money("owed", "months_earlier"),
        _money("reduced", "months_earlier"),
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "earlier",
            "part": "months_earlier",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2024 Nov P1", question="7.3", marks=9),
)
