"""
Statistics — ``regression_depreciation`` (2025 Nov P2 1): a website lists n
second-hand vehicles of one model, each one's age x (in whole years) and its asking
price y (in rand). Four questions:

    line      ŷ = A + Bx                         calculator, STAT mode
    predict   ŷ at a stated age                  substitute into the 2-dp line
    valid     r, and whether that prediction     |r| ≥ 0,7 strong: the points lie
              can be trusted                     close to the line, "valid";
                                                 |r| < 0,5 weak: "not valid"
    decrease  the average yearly decrease in     |B|, read in context
              the price

**The draw.** n from 9 to 12 vehicles, ages drawn with replacement from 1 to 10
years (so ages repeat, as on a real lot), at least four different ages. The price
falls by d thousand rand a year, d from 6 to 30, from a new price that keeps the
oldest one above R30 000 before noise; the noise is a whole number of thousands
up to ±s. The verdict is drawn first, valid twice as often as not: a valid draw
takes s from ½d to 3d, a not-valid one from 6d to 14d, and a draw whose r lands
on the other side is redrawn. Moderate r (0,5 ≤ |r| < 0,7) has no clear verdict,
so it is redrawn, as is an r within 0,03 of 0,5 or 0,7 (a rounded r could cross
it), a B that is not negative (the yearly decrease would not be one) and a price
under R5 000. Prices are whole thousands of rand. The prediction is at a whole age
inside the range that no vehicle has; a draw with none is redrawn.

Engine-graded: A, B, the prediction, r, the verdict and the yearly decrease (six
marks). The equation line and the substitution are marked by hand.

Anchor: 2025 Nov P2 Q1 (8).
"""

from __future__ import annotations

import random

from content.steps import stats
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

EDGE = 0.03  # r this near a verdict edge is redrawn
VEHICLES = ("motorbikes", "bakkies", "minibuses")
NOISE = {"valid": (0.5, 3.0), "not valid": (6.0, 14.0)}  # s, in d's worth


def _draw(rng: random.Random, verdict: str):
    lo, hi = NOISE[verdict]
    while True:
        n = rng.randint(9, 12)
        ages = sorted(rng.randint(1, 10) for _ in range(n))
        if len(set(ages)) < 4:
            continue
        gaps = sorted(set(range(min(ages) + 1, max(ages))) - set(ages))
        if not gaps:
            continue
        d = rng.randint(6, 30)
        s = round(d * rng.uniform(lo, hi))
        new = d * max(ages) + s + rng.randint(30, 150)
        prices = [new - d * x + rng.randint(-s, s) for x in ages]
        if min(prices) < 5:
            continue
        prices = [1000 * y for y in prices]
        _, b = stats.least_squares(ages, prices)
        if b >= 0:
            continue
        r = stats.correlation(ages, prices)
        if any(abs(abs(r) - e) < EDGE for e in (stats.VALID_FROM, stats.INVALID_BELOW)):
            continue
        if stats.INVALID_BELOW <= abs(r) < stats.VALID_FROM:
            continue
        if stats.prediction_validity(r) == verdict:
            return ages, prices, rng.choice(gaps)


def _gen(rng: random.Random) -> dict:
    verdict = rng.choice(("valid", "valid", "not valid"))
    vehicle = rng.choice(VEHICLES)
    ages, prices, x_pred = _draw(rng, verdict)
    a, b = stats.least_squares(ages, prices)
    r = stats.correlation(ages, prices)
    return {
        "xs": ages,
        "ys": prices,
        "n": len(ages),
        "vehicle": vehicle,
        "x_pred": x_pred,
        "intercept": a,  # exact rational
        "gradient": b,  # exact rational
        "prediction": a + b * x_pred,  # exact rational
        "correlation": r,
        "validity": stats.prediction_validity(r),
        "decrease": stats.to_2dp(-b),
    }


regression_depreciation = Problem(
    id="regression_depreciation",
    type_id="regression_line",
    name="Regression of price on age: the line, a prediction, its validity, the "
    "yearly decrease",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "intercept",
            "part": "line",
            "tolerance": 0.5,
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "gradient",
            "part": "line",
            "tolerance": 0.05,
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "prediction",
            "part": "predict",
            "tolerance": 1.0,
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "correlation",
            "part": "valid",
            "tolerance": 0.01,
        },
        {
            "kind": "exact_equality",
            "marks_possible": 1,
            "param_key": "validity",
            "part": "valid",
            "normalize": ["whitespace"],
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "decrease",
            "part": "decrease",
            "tolerance": 0.05,
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2025 Nov P2", question="1", marks=8),
)


OPS = stats.OPS


def model(p: dict) -> ProblemModel:
    """The line, ŷ at the stated age, r and what it says of that prediction, and
    the yearly decrease the gradient gives."""
    xy = {"xs": "xs", "ys": "ys"}
    return ProblemModel(
        problem_id=regression_depreciation.id,
        givens={"xs": p["xs"], "ys": p["ys"], "x_pred": p["x_pred"]},
        asks=(
            Ask(
                "line",
                (
                    Move(
                        "least_squares",
                        xy,
                        {"intercept": p["intercept"], "gradient": p["gradient"]},
                    ),
                ),
                answers=("intercept", "gradient"),
            ),
            Ask(
                "predict",
                (
                    Move(
                        "predict",
                        {"a": "intercept", "b": "gradient", "at": "x_pred"},
                        {"prediction": p["prediction"]},
                    ),
                ),
                answers=("prediction",),
            ),
            Ask(
                "valid",
                (
                    Move("correlation", xy, {"correlation": p["correlation"]}),
                    Move(
                        "prediction_validity",
                        {"r": "correlation"},
                        {"validity": p["validity"]},
                    ),
                ),
                answers=("correlation", "validity"),
            ),
            Ask(
                "decrease",
                (
                    Move(
                        "decrease_per_unit",
                        {"b": "gradient"},
                        {"decrease": p["decrease"]},
                    ),
                ),
                answers=("decrease",),
            ),
        ),
    )
