"""
``interest_simple_compound`` (Cambridge 0580 2025 Specimen P4 14, 13 marks): an
amount invested in two equal halves, one at simple interest and one at compound
interest, both yearly; then a separate compound investment whose rate is unknown.
Four parts:

    values    the value of each half after n years                            (5)
    increase  the percentage increase in the whole amount after n years       (2)
    years     the least whole number of years for the compound half to pass
              a target                                                        (3)
    rate      the rate r from a principal, a number of years and a final
              value                                                           (3)

The method: simple interest P × s × n / 100, added to P; compound value
P(1 + c/100)^n; the increase is the total interest over the whole amount, × 100;
the years come from trials either side of the target; and
r = 100((A/P)^(1/N) − 1), the N-th root of the growth.

**Accuracy.** Money is to the cent (the mark scheme's 2343.32), so the compound
value is ``rounded_equality`` with ``dp=2``: the cent value or a value one figure
further either side of the truth. The increase and r are to 3 sf (``sf=3``), as
the front page says. The simple values are exact to the cent by the draw, and
the years a whole number.

**Marks**, all engine-graded, with Cambridge's "a correct answer earns full
marks" through ``implies_earlier``:

    values    the simple interest (B2: the source's partial B2 for it); the
              simple value (B1, implying the B2); the compound value (B2, one step)
    increase  the percentage (M1 and A1 as one step)
    years     the number of years (M2 for trials either side and A1, one step:
              the trials have no number of their own to type)
    rate      r (M2 for the root and A1, one step)

**The draw.** Each half is a whole number of hundreds of dollars from $1000 to
$5000, so the simple interest, P × s × n / 100 with s a half percent, is exact to
the cent. Both rates are 1% to 6% in steps of a half percent and n is 2 to 15
years (the source: $2000 halves at 2.5% and 2% for 8 years). The target is a
whole number of hundreds above the compound half, up to double it (the source:
$2500), so the answer is at least a year. For (b) the principal is $1000 to
$10 000 in hundreds and N is 5 to 20 years; a rate of 1.0% to 8.0% to 1 decimal
place grows it, and the final value is printed to the whole dollar (the source:
$5000 to $7566 in 15 years). r is worked from the printed numbers, never from the
rate drawn, so the dollar rounding can move its third figure; nothing is
rejected.
"""

from __future__ import annotations

import random
from decimal import ROUND_HALF_UP, Decimal

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

HALVES = range(1000, 5001, 100)
RATE_HALVES = range(2, 13)  # 1% … 6%, in half percents
YEARS = range(2, 16)
B_PRINCIPALS = range(1000, 10001, 100)
B_YEARS = range(5, 21)
B_RATE_TENTHS = range(10, 81)  # 1.0% … 8.0%


def years_to_pass(half: int, c: sympy.Rational, target: int) -> int:
    """The least whole number of years after which ``half`` at ``c``% compound
    interest is worth more than ``target``."""
    factor = 1 + c / 100
    years = 0
    while half * factor**years <= target:
        years += 1
    return years


def answers(
    half: int,
    s: sympy.Rational,
    c: sympy.Rational,
    n: int,
    target: int,
    b_principal: int,
    b_years: int,
    b_amount: int,
) -> dict:
    """The exact answers for a draw."""
    interest = half * s * n / 100
    simple_value = half + interest
    compound_value = half * (1 + c / 100) ** n
    increase = (simple_value + compound_value - 2 * half) / (2 * half) * 100
    growth = sympy.Rational(b_amount, b_principal)
    return {
        "interest": interest,
        "simple_value": simple_value,
        "compound_value": compound_value,
        "increase": increase,
        "years": years_to_pass(half, c, target),
        "rate": 100 * (growth ** sympy.Rational(1, b_years) - 1),
    }


def _whole_dollars(x: sympy.Expr) -> int:
    """``x`` to the nearest dollar, a half up."""
    return int(Decimal(str(sympy.N(x, 40))).quantize(Decimal(1), ROUND_HALF_UP))


def _gen(rng: random.Random) -> dict:
    half = rng.choice(HALVES)
    s = sympy.Rational(rng.choice(RATE_HALVES), 2)
    c = sympy.Rational(rng.choice(RATE_HALVES), 2)
    n = rng.choice(YEARS)
    target = rng.choice(range(half + 100, 2 * half + 1, 100))
    b_principal = rng.choice(B_PRINCIPALS)
    b_years = rng.choice(B_YEARS)
    b_rate = sympy.Rational(rng.choice(B_RATE_TENTHS), 10)
    b_amount = _whole_dollars(b_principal * (1 + b_rate / 100) ** b_years)
    drawn = {
        "half": half,
        "s": s,
        "c": c,
        "n": n,
        "target": target,
        "b_principal": b_principal,
        "b_years": b_years,
        "b_amount": b_amount,
    }
    return drawn | answers(**drawn)


def _step(key: str, part: str, marks: int = 1, **extra) -> dict:
    kind = "rounded_equality" if {"sf", "dp"} & set(extra) else "symbolic_equality"
    return {
        "kind": kind,
        "marks_possible": marks,
        "param_key": key,
        "part": part,
    } | extra


interest_simple_compound = Problem(
    id="interest_simple_compound",
    type_id="interest_simple_compound",
    name="Simple and compound interest: values, increase, years, rate",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("interest", "values", 2),
        _step("simple_value", "values", implies_earlier=True),
        _step("compound_value", "values", 2, dp=2),
        _step("increase", "increase", 2, sf=3),
        _step("years", "years", 3),
        _step("rate", "rate", 3, sf=3),
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="14", marks=13
    ),
)
