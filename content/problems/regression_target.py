"""
Statistics — ``regression_target`` (2024 Nov P2 1): a table of n (x; y) pairs,
x = the length of a delivery driver's route (km) and y = the parcels they delivered
in a shift, with a negative association, and a least-squares line the company uses
as the *minimum* parcels it expects for a route of that length. Six questions:

    line       ŷ = A + Bx                                calculator, STAT mode
    r          the correlation coefficient               calculator
    predict    ŷ at a stated x                           substitute into the line
    mean_y     ȳ                                         calculator
    sd_shift   how changing every y moves σ              deviations kept or scaled
    shortfall  the most extra parcels any driver needs   the point furthest below
               to reach the target                       the line, the target at its
                                                         x rounded up, minus its y

**The method** for the last: the driver furthest below the line is the one whose
y falls shortest of ŷ at their x. Their target is the line's value at their x,
rounded *up* to a whole parcel (a minimum is met only by reaching it), and the
increase they need is that whole target minus what they delivered. The memo works
it on the 2-dp line it wrote down in the first question.

**The draw.** n from 10 to 15 routes of 5 to 40 km, whole kilometres, sorted (two
drivers may share a length, as in the source); y = intercept − slope·x + noise,
with intercept 60–120, slope 1–3 parcels per km and the noise a whole number from
−8 to 8. Redrawn when it is ill-posed:

- a y below 1, every y equal, or the points exactly on a line (no regression);
- no whole x inside the range that isn't a route length (nothing to predict at);
- the driver furthest below the line not clear: the next-furthest point (a
  different pair) within 0.5 parcels of it, closer than the 2-dp line can move;
- the whole target different on the exact line and on the 2-dp line (a target
  within a rounding of a whole number).

**The SD part** draws how every y changes: 2–5 more, 2–5 fewer (σ stays the
same), or twice or three times as many (σ increases). Halving is left out: half a
parcel count isn't a count. Its draws come after all the others, and "fewer" is
redrawn when some driver would go below zero.

Engine-graded: B, A, r, the prediction, ȳ, the SD effect and the increase (seven
marks). The equation line, the substitution and naming the furthest point are
marked by hand.

Anchor: 2024 Nov P2 Q1 (10).
"""

from __future__ import annotations

import math
import random

import sympy

from content.problems.regression_line import xy_table_latex
from content.steps import stats
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

MARGIN = 0.5  # parcels: the furthest point below the line clears the next by this
SHIFTS = ("add", "subtract", "multiply")


def _below(xs, ys, a, b) -> list[tuple[float, int, int]]:
    """Each distinct pair's distance below the line (ŷ − y), largest first."""
    return sorted({(float(a + b * x - y), x, y) for x, y in zip(xs, ys)}, reverse=True)


def _draw(rng: random.Random):
    while True:
        n = rng.randint(10, 15)
        xs = sorted(rng.choice(range(5, 41)) for _ in range(n))
        intercept, slope = rng.randint(60, 120), rng.randint(1, 3)
        ys = [intercept - slope * x + rng.randint(-8, 8) for x in xs]
        if min(ys) < 1 or len(set(ys)) == 1 or len(set(xs)) < 3:
            continue
        if not set(range(min(xs) + 1, max(xs))) - set(xs):
            continue
        a, b = stats.least_squares(xs, ys)
        if all(a + b * x == y for x, y in zip(xs, ys)):
            continue
        (gap, x_low, y_low), nxt = _below(xs, ys, a, b)[:2]
        if gap - nxt[0] < MARGIN:
            continue
        exact = math.ceil(a + b * x_low)
        a2, b2 = stats.to_2dp(a), stats.to_2dp(b)
        if math.ceil(a2 + b2 * x_low) != exact:
            continue
        return xs, ys, a, b, (x_low, y_low), exact


def _gen(rng: random.Random) -> dict:
    xs, ys, a, b, low, target = _draw(rng)
    x_pred = rng.choice(sorted(set(range(min(xs) + 1, max(xs))) - set(xs)))
    while True:
        kind = rng.choice(SHIFTS)
        by = rng.randint(2, 5) if kind != "multiply" else rng.choice([2, 3])
        if kind != "subtract" or min(ys) >= by:
            break
    return {
        "xs": xs,
        "ys": ys,
        "n": len(xs),
        "x_pred": x_pred,
        "table_latex": xy_table_latex(xs, ys),
        "gradient": b,  # exact rational
        "intercept": a,  # exact rational
        "correlation": stats.correlation(xs, ys),
        "prediction": a + b * x_pred,  # exact rational
        "mean_y": stats.mean(ys),  # exact rational
        "y_shift_kind": kind,
        "y_shift_by": by,
        "sd_effect": stats.sd_effect(kind),
        "furthest_below": low,
        "target": target,  # the whole target at the furthest point's x
        "increase": sympy.Integer(target - low[1]),
    }


regression_target = Problem(
    id="regression_target",
    type_id="regression_line",
    name="Regression line as a minimum target, and the largest shortfall below it",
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
            "param_key": "correlation",
            "part": "r",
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
            "param_key": "mean_y",
            "part": "mean_y",
            "tolerance": 0.01,
        },
        {
            "kind": "exact_equality",
            "marks_possible": 1,
            "param_key": "sd_effect",
            "part": "sd_shift",
            "normalize": ["whitespace"],
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "increase",
            "part": "shortfall",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2024 Nov P2", question="1", marks=10),
)


OPS = stats.OPS


def model(p: dict) -> ProblemModel:
    """The line, r, ŷ at the stated x, ȳ, what changing every y does to σ, and the
    increase the driver furthest below the line needs to reach the whole target on
    the 2-dp line."""
    xy = {"xs": "xs", "ys": "ys"}
    x_low, y_low = p["furthest_below"]
    a2, b2 = stats.to_2dp(p["intercept"]), stats.to_2dp(p["gradient"])
    return ProblemModel(
        problem_id=regression_target.id,
        givens={
            "xs": p["xs"],
            "ys": p["ys"],
            "x_pred": p["x_pred"],
            "y_shift_kind": p["y_shift_kind"],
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
                "r",
                (Move("correlation", xy, {"correlation": p["correlation"]}),),
                answers=("correlation",),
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
                "mean_y",
                (Move("mean", {"data": "ys"}, {"mean_y": p["mean_y"]}),),
                answers=("mean_y",),
            ),
            Ask(
                "sd_shift",
                (
                    Move(
                        "sd_effect",
                        {"kind": "y_shift_kind"},
                        {"sd_effect": p["sd_effect"]},
                    ),
                ),
                answers=("sd_effect",),
            ),
            Ask(
                "shortfall",
                (
                    Move(
                        "furthest_below",
                        {"xs": "xs", "ys": "ys", "a": "intercept", "b": "gradient"},
                        {"x_low": x_low, "y_low": y_low},
                    ),
                    Move("to_2dp", {"value": "intercept"}, {"a_2dp": a2}),
                    Move("to_2dp", {"value": "gradient"}, {"b_2dp": b2}),
                    Move(
                        "predict",
                        {"a": "a_2dp", "b": "b_2dp", "at": "x_low"},
                        {"target_exact": a2 + b2 * x_low},
                    ),
                    Move(
                        "round_up", {"value": "target_exact"}, {"target": p["target"]}
                    ),
                    Move(
                        "difference",
                        {"a": "target", "b": "y_low"},
                        {"increase": p["increase"]},
                    ),
                ),
                answers=("increase",),
            ),
        ),
    )
