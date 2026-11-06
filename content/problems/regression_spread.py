"""
Statistics — ``regression_spread`` (2023 Nov P2 1): a café recorded, on n days,
the maximum temperature x (°C) and the number y of cold drinks it sold (or of hot
drinks, when the association is negative); and, on the same days, the tips its
staff received (in rand). Seven questions:

    line       ŷ = A + Bx                              calculator, STAT mode
    predict    ŷ at a stated temperature               substitute into the line
    r          the correlation coefficient             calculator
    interpret  what r says                              its strength and direction
    mean       the mean tip                             Σx / n
    sd         σ of the tips                            calculator
    below      on how many days the tips were more      x̄ − σ, then count the
               than one σ below the mean                tips under it

**Interpreting r** uses five bands on |r|: from 0,9 very strong, from 0,7 strong,
from 0,5 moderate, from 0,3 weak, below that very weak; then positive or negative
by its sign. The answer is the phrase, e.g. "very strong positive".

**The draw.** n from 8 to 10 days, distinct whole temperatures from 12 to 38 °C;
y = base ± slope·x + noise, slope 2–5. The band is drawn first, each equally often,
and the noise scaled to it (from ±1 slope's worth for very strong to ±40 for very
weak); a draw whose r falls in another band is redrawn, as is one with |r| within
0,03 of a band edge or of 0 (a student's rounded r could cross it), or a y below
1. The tips are n multiples of R10 from R20 to R300; a tip within 0,05 of x̄ − σ
(where a 2-dp σ could move it across) is redrawn. The prediction is at a whole
temperature inside the range that isn't one of the days'.

Engine-graded: B, A, the prediction, r, its interpretation, the mean, σ and the
count (eight marks). The equation line, the substitution, Σx / n and x̄ − σ are
marked by hand.

Anchor: 2023 Nov P2 Q1 (12).
"""

from __future__ import annotations

import random

import sympy

from content.problems.regression_line import xy_table_latex
from content.steps import stats
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

EDGE = 0.03  # r this near a band edge or 0 is redrawn
NOISE = {  # the band's noise, in slopes' worth
    "very strong": 1,
    "strong": 5,
    "moderate": 9,
    "weak": 15,
    "very weak": 40,
}
EDGES = (0.0,) + tuple(edge for edge, _ in stats.R_BANDS)


def _pairs(rng: random.Random):
    band = rng.choice(list(NOISE))
    while True:
        n = rng.randint(8, 10)
        xs = sorted(rng.sample(range(12, 39), n))
        slope, sign = rng.randint(2, 5), rng.choice((1, -1))
        spread = slope * NOISE[band]
        base = rng.randint(5, 25) + spread + (slope * 40 if sign < 0 else 0)
        ys = [base + sign * slope * x + rng.randint(-spread, spread) for x in xs]
        if min(ys) < 1 or len(set(ys)) == 1:
            continue
        r = stats.correlation(xs, ys)
        if any(abs(abs(r) - e) < EDGE for e in EDGES):
            continue
        if stats.describe_r(r).rsplit(" ", 1)[0] == band:
            return xs, ys


def _tips(rng: random.Random, n: int) -> list[int]:
    while True:
        tips = [10 * rng.randint(2, 30) for _ in range(n)]
        centre = stats.mean(tips)
        sd = sympy.sqrt(stats.variance(tips, centre))
        if len(set(tips)) > 1 and all(abs(t - (centre - sd)) >= 0.05 for t in tips):
            return tips


def _gen(rng: random.Random) -> dict:
    xs, ys = _pairs(rng)
    tips = _tips(rng, len(xs))
    x_pred = rng.choice(sorted(set(range(min(xs) + 1, max(xs))) - set(xs)))
    a, b = stats.least_squares(xs, ys)
    r = stats.correlation(xs, ys)
    centre = stats.mean(tips)
    var = stats.variance(tips, centre)
    return {
        "xs": xs,
        "ys": ys,
        "n": len(xs),
        "drink": "cold" if b > 0 else "hot",
        "x_pred": x_pred,
        "table_latex": xy_table_latex(xs, ys),
        "tips": tips,
        "direction": "below",
        "gradient": b,  # exact rational
        "intercept": a,  # exact rational
        "prediction": a + b * x_pred,  # exact rational
        "correlation": r,
        "interpretation": stats.describe_r(r),
        "mean_tip": centre,  # exact rational
        "tip_variance": var,  # exact rational
        "sd_tip": stats.calculator_sd(var),
        "count_below": stats.count_beyond(tips, centre, var, "below"),
    }


regression_spread = Problem(
    id="regression_spread",
    type_id="regression_line",
    name="Regression line, r and its meaning, then the mean, σ and a count below x̄ − σ",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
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
            "param_key": "intercept",
            "part": "line",
            "tolerance": 0.5,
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
            "part": "r",
            "tolerance": 0.01,
        },
        {
            "kind": "exact_equality",
            "marks_possible": 1,
            "param_key": "interpretation",
            "part": "interpret",
            "normalize": ["whitespace"],
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "mean_tip",
            "part": "mean",
            "tolerance": 0.01,
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "sd_tip",
            "part": "sd",
            "tolerance": 0.01,
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "count_below",
            "part": "below",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2023 Nov P2", question="1", marks=12),
)


OPS = stats.OPS


def model(p: dict) -> ProblemModel:
    """The line, ŷ at the stated x, r and the band it falls in; then the mean tip,
    σ, and the tips more than one σ below the mean."""
    xy = {"xs": "xs", "ys": "ys"}
    return ProblemModel(
        problem_id=regression_spread.id,
        givens={
            "xs": p["xs"],
            "ys": p["ys"],
            "x_pred": p["x_pred"],
            "tips": p["tips"],
            "direction": p["direction"],
        },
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
                answers=("gradient", "intercept"),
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
                "r",
                (Move("correlation", xy, {"correlation": p["correlation"]}),),
                answers=("correlation",),
            ),
            Ask(
                "interpret",
                (
                    Move(
                        "describe_r",
                        {"r": "correlation"},
                        {"interpretation": p["interpretation"]},
                    ),
                ),
                answers=("interpretation",),
            ),
            Ask(
                "mean",
                (Move("mean", {"data": "tips"}, {"mean_tip": p["mean_tip"]}),),
                answers=("mean_tip",),
            ),
            Ask(
                "sd",
                (
                    Move(
                        "variance",
                        {"data": "tips", "centre": "mean_tip"},
                        {"tip_variance": p["tip_variance"]},
                    ),
                    Move(
                        "calculator_sd",
                        {"var": "tip_variance"},
                        {"sd_tip": p["sd_tip"]},
                    ),
                ),
                answers=("sd_tip",),
            ),
            Ask(
                "below",
                (
                    Move(
                        "count_beyond",
                        {
                            "data": "tips",
                            "centre": "mean_tip",
                            "var": "tip_variance",
                            "direction": "direction",
                        },
                        {"count_below": p["count_below"]},
                    ),
                ),
                answers=("count_below",),
            ),
        ),
    )
