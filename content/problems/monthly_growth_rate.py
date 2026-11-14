"""
Growth over some months: the nominal rate, then the effective rate —
``monthly_growth_rate`` (2023 Nov P1 6.1, 3 + 2 marks).

Printed: a deposit of P rand grows to A rand in n months, with interest at r% p.a.
compounded monthly. Asked: (1) r, to one decimal place; (2) the effective annual
rate from that r, to two decimal places.

**The method is the model.** A = P(1 + r/1200)^n, so (1 + r/1200)^n = A/P; the
n-th root less 1 is the monthly rate, and r is 1200 times it, rounded. Then
1 + i_eff = (1 + r/1200)^12, from the rounded r as the memo does.

**The draw.** P is a multiple of R500 from R1 000 to R50 000, n is 2 to 24 months
and r is 4,0 % to 15,0 % to one decimal place (the corpus's rates, e.g. 8,7 %).
A is P grown at r for n months, to the cent. Nothing is rejected: the answers are
worked from the printed A, P and n, never from the drawn r. The cent A is rounded
to moves r by at most 1200 × 0,005 / (P·n) ≤ 0,003, so r comes back to its one
decimal place; the tests check it. The source: R18 500 grows to R19 319,48 in 6
months, so r = 8,7 % and the effective rate is 9,06 %.

Engine-graded: r (1) and the effective rate (1), the memo's answer marks, each
within 0,01 so a student's 2-dp rounding of the exact value counts. The formula,
the substitution and the root are hand-marked.
"""

from __future__ import annotations

import random
from collections import defaultdict

import sympy

from content.steps import compounding
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = compounding.OPS

PRINCIPALS = range(1000, 50001, 500)
MONTHS = range(2, 25)
RATES_TENTHS = range(40, 151)  # 4,0 % … 15,0 %


def _asks(r) -> tuple[Ask, ...]:
    """The two parts, each move's results read from ``r`` by name (``None`` while
    the generator replays them)."""
    return (
        Ask(
            "rate",
            (
                Move(
                    "growth",
                    {"principal": "principal", "amount": "amount"},
                    {"factor": r["factor"]},
                ),
                Move(
                    "monthly",
                    {"factor": "factor", "months": "months"},
                    {"i": r["i"]},
                ),
                Move(
                    "nominal",
                    {"i": "i"},
                    {"rate_exact": r["rate_exact"], "rate": r["rate"]},
                ),
            ),
            answers=("rate",),
        ),
        Ask(
            "effective",
            (Move("effective", {"rate": "rate"}, {"effective": r["effective"]}),),
            answers=("effective",),
        ),
    )


_GIVENS = ("principal", "amount", "months")


def model(params: dict) -> ProblemModel:
    """The drawn deposit as a problem model."""
    return ProblemModel(
        problem_id="monthly_growth_rate",
        givens={key: params[key] for key in _GIVENS},
        asks=_asks(params),
    )


def _solve(givens: dict) -> dict:
    blank = ProblemModel(
        "monthly_growth_rate", givens, _asks(defaultdict(lambda: None))
    )
    return {**givens, **replay(blank, OPS)}


def grown(principal: int, rate_tenths: int, months: int) -> sympy.Rational:
    """P grown at r% p.a. compounded monthly for n months, to the cent."""
    exact = principal * (1 + sympy.Rational(rate_tenths, 12000)) ** months
    return compounding.rounded(exact, 2)


def _gen(rng: random.Random) -> dict:
    principal = rng.choice(PRINCIPALS)
    months = rng.choice(MONTHS)
    amount = grown(principal, rng.choice(RATES_TENTHS), months)
    return _solve({"principal": principal, "amount": amount, "months": months})


def source_params() -> dict:
    """The source's deposit (2023 Nov P1 6.1), through the same solve."""
    amount = sympy.Rational(1931948, 100)
    return _solve({"principal": 18500, "amount": amount, "months": 6})


def _check_source() -> None:
    p = source_params()
    assert p["rate"] == sympy.Rational(87, 10), p["rate"]
    assert compounding.rounded(p["effective"], 2) == sympy.Rational(906, 100)


_RATE = {"kind": "numeric_equality", "marks_possible": 1, "tolerance": 0.01}

monthly_growth_rate = Problem(
    id="monthly_growth_rate",
    type_id="financial_maths",
    name="Growth over some months: the nominal rate, then the effective rate",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {**_RATE, "param_key": "rate", "part": "rate"},
        {**_RATE, "param_key": "effective", "part": "effective"},
    ],
    # the paper's 5 marks are 2 engine-graded; the anchor's marks are checked
    # against the verifier's total, so it records none
    corpus_anchor=CorpusAnchor(paper="2023 Nov P1", question="6.1"),
)
