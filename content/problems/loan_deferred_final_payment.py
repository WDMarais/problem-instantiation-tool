"""
A loan whose first payments are missed: how long it takes, then the final
payment — ``loan_deferred_final_payment`` (2025 November P1 7.3, 9 marks).

Printed: a loan of P granted at the end of a month at r% p.a. compounded
monthly; the borrower misses the first d monthly payments, pays x at the end of
month d + 1 and every month after. Asked:

- **months** (7.3.1, 5): the loan grows untouched for d months, A = P(1 + i)^d
  (shown to the cent, carried unrounded, as the memo carries it);
  A = x[1 − (1 + i)^(−n)]/i gives n by logs; the final payment is the ⌈n⌉-th,
  made d + ⌈n⌉ months after the loan;
- **final** (7.3.2, 4): what is left after ⌊n⌋ full payments is the present value
  of the n − ⌊n⌋ payment still owed, x[1 − (1 + i)^(−(n − ⌊n⌋))]/i (shown to
  the cent), and the final payment is that, unrounded, a month later, × (1 + i).
  Growing the rounded balance instead can land a cent off (R4 197,20 for the
  source's R4 197,21).

**The draw.** P from R200 000 to R2 000 000 in R10 000s, r from the rates below,
d from 1 to 6, the month and year. x in R500s, at least a month's interest on A
plus R500 and at most what clears A in a year; the term n at most 360 months (a
30-year bond, the longest a bank grants) and at least 12. Rejected: an n within
0.05 of a whole number, where A rounded to the cent or n read off to a few places
could move ⌈n⌉, so the count would turn on the method. The source: R900 000 at
6,8%, three payments missed, x = R10 000: A = R915 386,86, n = 129,42, 133 months,
balance R4 173,55, final payment R4 197,21. (The balance is 4 173,5596…: the
memo cuts it to the cent, we round it half up to R4 173,56; the cent's tolerance
takes either.)

Engine-graded: A, n, the months; n − ⌊n⌋, the balance and the final payment.
The two substitutions and the logs are hand-marked.
"""

from __future__ import annotations

import math
import random
from decimal import ROUND_HALF_UP, Decimal

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

PRINCIPALS = range(200_000, 2_000_001, 10_000)
RATES = (6.5, 6.8, 7, 7.5, 8, 8.25, 9, 9.5, 10, 10.5, 11, 11.75, 12)
MISSED = range(1, 7)
START_YEARS = range(2019, 2026)
MIN_TERM, MAX_TERM = 12, 360
NEAR_WHOLE = 0.05

_MONEY = {"kind": "numeric_equality", "tolerance": 0.01, "rel_tol": 1e-4}
_PLACES = {"kind": "numeric_equality", "tolerance": 0.01}


class MonthsNearWholeError(ValueError):
    """The term n is too near a whole number to count its months safely."""


def cents(x: float) -> float:
    """An amount to the cent, a half up, as a calculator and a memo round it."""
    return float(Decimal(repr(x)).quantize(Decimal("0.01"), ROUND_HALF_UP))


def term(owed: float, x: float, rate: float) -> float:
    """n with x[1 − (1 + i)^(−n)]/i = owed."""
    i = rate / 1200
    return -math.log(1 - owed * i / x) / math.log(1 + i)


def solve(drawn: dict) -> dict:
    """The drawn loan with every answer."""
    i = drawn["rate"] / 1200
    x = drawn["payment"]
    # carried unrounded, as a calculator's memory carries it; rounded for show
    raw_grown = drawn["loan"] * (1 + i) ** drawn["missed"]
    n = term(raw_grown, x, drawn["rate"])
    if abs(n - round(n)) < NEAR_WHOLE:
        raise MonthsNearWholeError(f"n = {n}")
    part = n - math.floor(n)
    raw_left = x * (1 - (1 + i) ** -part) / i
    return {
        **drawn,
        "grown": cents(raw_grown),
        "n": n,
        "payments": math.ceil(n),
        "months": drawn["missed"] + math.ceil(n),
        "full": math.floor(n),
        "part": part,
        "left": cents(raw_left),
        "final": cents(raw_left * (1 + i)),
    }


def _payments(grown: float, rate: float) -> list[int]:
    """The R500 payments that clear ``grown`` in 12 to 360 months."""
    i = rate / 1200
    low = 500 * (math.floor(grown * i / 500) + 1)
    out = []
    for x in range(low, int(grown) + 500, 500):
        n = term(grown, x, rate)
        if n < MIN_TERM:
            break
        if n <= MAX_TERM:
            out.append(x)
    return out


def _gen(rng: random.Random) -> dict:
    while True:
        p = rng.choice(PRINCIPALS)
        r = rng.choice(RATES)
        d = rng.choice(MISSED)
        grown = cents(p * (1 + r / 1200) ** d)
        drawn = {
            "loan": p,
            "rate": r,
            "missed": d,
            "start_month": rng.randrange(1, 13),
            "start_year": rng.choice(START_YEARS),
            "payment": rng.choice(_payments(grown, r)),
        }
        try:
            return solve(drawn)
        except MonthsNearWholeError:
            continue


def source_params() -> dict:
    """The source's loan (2025 Nov P1 7.3): R900 000 at the end of February 2024
    at 6,8%, three payments missed, then R10 000 a month."""
    return solve(
        {
            "loan": 900_000,
            "rate": 6.8,
            "missed": 3,
            "start_month": 2,
            "start_year": 2024,
            "payment": 10_000,
        }
    )


def _graded(kind: dict, key: str, part: str) -> dict:
    return {**kind, "marks_possible": 1, "param_key": key, "part": part}


loan_deferred_final_payment = Problem(
    id="loan_deferred_final_payment",
    type_id="loan_deferred_final_payment",
    name="A loan with its first payments missed: the months, then the final payment",
    artifact_type="practice",
    problem_spec=_gen,
    # six answer marks of the 9; the two substitutions and the logs by hand
    verifier_spec=[
        _graded(_MONEY, "grown", "months"),
        _graded(_PLACES, "n", "months"),
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "months",
            "part": "months",
        },
        _graded(_PLACES, "part", "final"),
        _graded(_MONEY, "left", "final"),
        _graded(_MONEY, "final", "final"),
    ],
    corpus_anchor=CorpusAnchor(paper="2025 November P1", question="7.3", marks=9),
)
