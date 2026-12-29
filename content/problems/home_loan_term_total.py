"""
Finance — ``home_loan_term_total``: a house bought with a deposit and a home loan
for the rest; how long the loan takes to pay off, then the total paid towards the
house by a whole number of years (NSC P1 finance, a loan from words).

The parts, at r% p.a. compounded monthly with instalments x at the end of each
month:

- **term**: the loan P = price − deposit; P = x[1 − (1 + i)^(−n)]/i with
  i = r/1200 gives (1 + i)^(−n) = 1 − P·i/x, then n by logs, in months, and
  n/12 in years (two decimal places);
- **total**: by the end of Y whole years (Y within the term) the instalments
  come to x × 12 × Y; add the deposit for the total paid towards the house.

x is the instalment that clears the loan in about T years, rounded up to a
R500, so the term is never a whole number of months and the payment always
beats the interest (x > P·i).
"""

from __future__ import annotations

import math
import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

RATES = (9, 9.5, 10, 10.5, 11, 11.5, 12, 12.5, 13)

# The loan and the two totals are whole rands worked without rounding: exact.
_MONEY = {"kind": "numeric_equality", "tolerance": 0}


def months_to_clear(loan: float, x: float, rate: float) -> float:
    """n with x[1 − (1 + i)^(−n)]/i = loan, i = rate/1200."""
    i = rate / 1200
    return -math.log(1 - loan * i / x) / math.log(1 + i)


def _gen(rng: random.Random) -> dict:
    while True:
        price = rng.randrange(600_000, 2_500_001, 50_000)
        deposit = max(10_000, 10_000 * round(price * rng.uniform(0.05, 0.2) / 10_000))
        loan = price - deposit
        rate = rng.choice(RATES)
        i = rate / 1200
        target = rng.randint(10, 25)
        x = 500 * math.ceil(loan * i / (1 - (1 + i) ** (-12 * target)) / 500)
        months = months_to_clear(loan, x, rate)
        if abs(months - round(months)) > 0.01:  # a final, smaller instalment
            break
    whole = math.floor(months / 12)
    years_on = max(1, whole - rng.choice((0, 0, 1, 2)))
    paid = x * 12 * years_on
    return {
        "price": price,
        "deposit": deposit,
        "rate": rate,
        "payment": x,
        "loan": loan,
        "months": months,
        "years": months / 12,
        "years_on": years_on,
        "paid": paid,
        "total": paid + deposit,
    }


def _step(key: str, part: str, **spec) -> dict:
    return {**spec, "marks_possible": 1, "param_key": key, "part": part}


home_loan_term_total = Problem(
    id="home_loan_term_total",
    type_id="home_loan_term_total",
    name="Home loan with a deposit: the term in years, then the total paid by a "
    "whole year",
    artifact_type="practice",
    problem_spec=_gen,
    # Five answer marks; the paper layer adds the hand-marked lines (the
    # substitution, the logs, the instalments-plus-deposit line).
    verifier_spec=[
        _step("loan", "term", **_MONEY),
        _step("months", "term", kind="numeric_equality", tolerance=0.01),
        _step("years", "term", kind="numeric_equality", tolerance=0.01),
        _step("paid", "total", **_MONEY),
        _step("total", "total", **_MONEY),
    ],
    corpus_anchor=CorpusAnchor(
        paper="2026 May/June P1",
        question="6.2.2",  # (a) the term and (b) the total paid
        marks=8,
    ),
)
