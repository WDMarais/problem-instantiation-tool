"""
Statistics — ``regression_outlier`` (2026 May/June P2 1): one bivariate dataset
(x = items in an order, y = minutes a packer took) and four questions on it.

    line     the least-squares line ŷ = A + Bx          calculator, STAT mode
    predict  ŷ at a stated x                            substitute into the line
    spread   how many y lie more than one σ above the    ȳ and σ (population), then
             mean (or below it, or within one σ)        count against ȳ ± σ
    outlier  is there an outlier? which, and why; or    compare each point with the
             why not                                    others at a similar x

**The method.** The first three are the calculator's stat mode, as in
``regression_line`` and ``mean_stddev``; the line and σ take every point, the
outlier included, as the source's do. The fourth is read off the data: an outlier
is a point whose y is far from what the others at a similar x would give.

**The draw** follows ``regression_line``'s: n from 8 to 12 distinct whole x from 1
to 20, y = intercept + slope·x + noise, with intercept 10–40, slope 2–5 and the
noise a whole number from −6 to 6. About two draws in three then have one point
moved 25 to 45 minutes off the trend, up or down (the source's has one, above).
Each point's *leave-one-out residual* is its distance from the line fitted to the
other points. Clean data has every one within 12 (99% of clean draws manage that);
an outlier's is at least 25 while the remaining points are clean among themselves.
A draw between the two (no clear answer to "is there an outlier?") is redrawn, as
is a y below 1 or a y within 0.05 of the count's boundary ȳ ± σ (a student's
2-dp σ could put it on the wrong side).

The prediction is at a whole x inside the data's range that isn't one of its x
values. The count's direction is drawn: above (the source's), below or within.
How the data is shown is drawn too: the table with its scatter plot (the source's),
the table with an empty grid to plot on, or the table alone.

Engine-graded: B, A, the prediction, ȳ, σ and the count (six marks). The equation
line, the substitution, ȳ ± σ and the outlier are marked by hand.

Anchor: 2026 May/June P2 Q1 (10).
"""

from __future__ import annotations

import random

import sympy

from content.problems.regression_line import xy_table_latex
from content.steps import stats
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

CLEAN = 12  # minutes: every point of clean data lies this near its leave-one-out line
FAR = 25  # minutes: an outlier lies at least this far from the line of the others
DIRECTIONS = ("above", "below", "within")
SHOWS = ("plot", "grid", "table")


def fit(xs: list[int], ys: list[int]) -> tuple[sympy.Rational, sympy.Rational]:
    """The least-squares line's (A, B), exactly."""
    n = len(xs)
    xbar, ybar = sympy.Rational(sum(xs), n), sympy.Rational(sum(ys), n)
    sxx = sum((x - xbar) ** 2 for x in xs)
    b = sum((x - xbar) * (y - ybar) for x, y in zip(xs, ys)) / sxx
    return ybar - b * xbar, b


def loo_residuals(xs: list[int], ys: list[int]) -> list[float]:
    """Each point's distance (signed) from the line fitted to all the others."""
    out = []
    for i in range(len(xs)):
        a, b = fit(xs[:i] + xs[i + 1 :], ys[:i] + ys[i + 1 :])
        out.append(float(ys[i] - (a + b * xs[i])))
    return out


def _draw(rng: random.Random) -> tuple[list[int], list[int], int | None]:
    """The data, and the outlier's index (None when there is none)."""
    while True:
        n = rng.randint(8, 12)
        xs = sorted(rng.sample(range(1, 21), n))
        slope, intercept = rng.randint(2, 5), rng.randint(10, 40)
        ys = [intercept + slope * x + rng.randint(-6, 6) for x in xs]
        odd = rng.randrange(n) if rng.random() < 2 / 3 else None
        if odd is not None:
            ys[odd] += rng.choice((-1, 1)) * rng.randint(25, 45)
        if min(ys) < 1 or max(xs) - min(xs) + 1 == n:  # no x left to predict at
            continue
        if odd is None:
            if max(map(abs, loo_residuals(xs, ys))) <= CLEAN:
                return xs, ys, None
            continue
        rest_x, rest_y = xs[:odd] + xs[odd + 1 :], ys[:odd] + ys[odd + 1 :]
        a, b = fit(rest_x, rest_y)
        if (
            abs(ys[odd] - (a + b * xs[odd])) >= FAR
            and max(map(abs, loo_residuals(rest_x, rest_y))) <= CLEAN
        ):
            return xs, ys, odd


def count(ys: list[int], direction: str) -> tuple[int, sympy.Expr, sympy.Expr]:
    """How many y lie past ȳ ± σ that way, with ȳ and σ (population), exactly."""
    n = len(ys)
    mean = sympy.Rational(sum(ys), n)
    sigma = sympy.sqrt(sum((y - mean) ** 2 for y in ys) / n)
    hi, lo = float(mean + sigma), float(mean - sigma)
    if direction == "above":
        k = sum(y > hi for y in ys)
    elif direction == "below":
        k = sum(y < lo for y in ys)
    else:
        k = sum(lo <= y <= hi for y in ys)
    return k, mean, sigma


def _gen(rng: random.Random) -> dict:
    while True:
        xs, ys, odd = _draw(rng)
        direction = rng.choice(DIRECTIONS)
        k, mean, sigma = count(ys, direction)
        edges = (float(mean + sigma), float(mean - sigma))
        if all(abs(y - e) >= 0.05 for y in ys for e in edges):
            break
    while True:
        x_pred = rng.randint(min(xs), max(xs))
        if x_pred not in xs:
            break
    a, b = fit(xs, ys)
    return {
        "xs": xs,
        "ys": ys,
        "n": len(xs),
        "outlier": None if odd is None else (xs[odd], ys[odd]),
        "x_pred": x_pred,
        "direction": direction,
        "show": rng.choice(SHOWS),
        "table_latex": xy_table_latex(xs, ys),
        "gradient": b,  # exact rational
        "intercept": a,  # exact rational
        "prediction": a + b * x_pred,  # exact rational
        "mean_y": mean,  # exact rational
        "sd_y": round(float(sigma), 4),
        "count": sympy.Integer(k),
        "variant": "ro-" + ("none" if odd is None else "one"),
    }


regression_outlier = Problem(
    id="regression_outlier",
    type_id="regression_line",
    name="Regression line, a prediction, a count against one σ, and an outlier",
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
            "param_key": "mean_y",
            "part": "spread",
            "tolerance": 0.05,
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "sd_y",
            "part": "spread",
            "tolerance": 0.05,
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "count",
            "part": "spread",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2026 May/June P2", question="1", marks=10),
)


OPS = stats.OPS


def model(p: dict) -> ProblemModel:
    """The line from the calculator's fit (every point, the outlier included), ŷ at
    the stated x, then ȳ and σ of the y and the count against ȳ ± σ. The outlier
    part is read off the data and marked by hand, so it has no ask here."""
    var = stats.variance(p["ys"], p["mean_y"])
    return ProblemModel(
        problem_id=regression_outlier.id,
        givens={
            "xs": p["xs"],
            "ys": p["ys"],
            "x_pred": p["x_pred"],
            "direction": p["direction"],
        },
        asks=(
            Ask(
                "line",
                (
                    Move(
                        "least_squares",
                        {"xs": "xs", "ys": "ys"},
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
                "spread",
                (
                    Move("mean", {"data": "ys"}, {"mean_y": p["mean_y"]}),
                    Move(
                        "variance",
                        {"data": "ys", "centre": "mean_y"},
                        {"variance_y": var},
                    ),
                    Move("calculator_sd", {"var": "variance_y"}, {"sd_y": p["sd_y"]}),
                    Move(
                        "count_beyond",
                        {
                            "data": "ys",
                            "centre": "mean_y",
                            "var": "variance_y",
                            "direction": "direction",
                        },
                        {"count": p["count"]},
                    ),
                ),
                answers=("mean_y", "sd_y", "count"),
            ),
        ),
    )
