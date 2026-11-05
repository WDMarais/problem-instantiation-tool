"""
Statistics, archetype 1 — ``regression_line``.

Given a bivariate dataset (a table of x, y pairs), find the **least-squares
regression line** ŷ = A + Bx, the **correlation coefficient** r, and use the
line to **predict** ŷ at a stated x. This is the recurring Q1 of every DBE P2 —
the mark is really "drive the calculator's stat mode correctly", so every answer
is a calculator decimal and is graded numerically with tolerance (a student's
2-dp value lands inside the band; the classic error of regressing x-on-y instead
of y-on-x lands far outside it).

The six sub-answers are graded independently: gradient B, intercept A,
correlation r, the prediction, the mean ȳ, and whether changing every y would make
the standard deviation increase, decrease or stay the same (a categorical answer,
exact_equality). B, A and ȳ are exact rationals internally
(Sxy/Sxx and ȳ − Bx̄); r carries a square root, so it is stored as a rounded
float. The intercept and prediction get a wider band because a student who feeds
a 2-dp-rounded gradient back into A = ȳ − Bx̄ accumulates a little drift — DBE
marks that as correct.

**Construction** draws a genuine positive-association scatter: distinct integer x
values and y = intercept + slope·x + integer noise. Only the *scenario sign* is
fixed (a positive association, the common exam setup); the coefficients A, B, r
are whatever the least-squares fit produces — never clamped toward round numbers.
A perfectly collinear draw (|r| = 1, a degenerate "regression") is rejected, the
way the straight-line archetypes reject a vertical line.

**The standard-deviation part** draws how every y changes: add or subtract 2–5
(the spread stays the same), double or triple (it increases), or halve (it
decreases), so the answer is not always "stay the same". Its draws come after all
the others, so a seed's dataset, line and prediction don't depend on it.
"""

from __future__ import annotations

import math
import random

import sympy

from content.steps import stats
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem


def _fit(xs: list[int], ys: list[int]) -> dict:
    """Least-squares fit via the deviation formulas (exact where rational)."""
    n = len(xs)
    xbar = sympy.Rational(sum(xs), n)
    ybar = sympy.Rational(sum(ys), n)
    sxx = sum((x - xbar) ** 2 for x in xs)
    syy = sum((y - ybar) ** 2 for y in ys)
    sxy = sum((x - xbar) * (y - ybar) for x, y in zip(xs, ys))
    b = sxy / sxx
    a = ybar - b * xbar
    r = sxy / sympy.sqrt(sxx * syy)
    return {"a": a, "b": b, "r": r, "sxx": sxx, "syy": syy, "sxy": sxy}


def xy_table_latex(xs: list[int], ys: list[int], most: int = 6) -> str:
    """The x/y table in rows of at most ``most`` pairs, balanced (9 → 5+4,
    12 → 6+6), each row continuing the last one flush left. The cap is the A5
    print column: 8 pairs with three-digit values overran it by up to 16 mm."""
    n = len(xs)
    size = math.ceil(n / math.ceil(n / most))
    tables = []
    for i in range(0, n, size):
        cx, cy = xs[i : i + size], ys[i : i + size]
        tables.append(
            r"\begin{array}{c|" + "c" * len(cx) + "}"
            rf"x & {' & '.join(map(str, cx))} \\ \hline "
            rf"y & {' & '.join(map(str, cy))}"
            r"\end{array}"
        )
    return r"\begin{array}{l}" + r" \\[3ex] ".join(tables) + r"\end{array}"


def _gen(rng: random.Random) -> dict:
    while True:
        n = rng.choice([7, 8, 9, 10])
        xs = sorted(rng.sample(range(1, 21), n))  # distinct ⇒ Sxx > 0
        slope = rng.randint(2, 5)  # positive association (the common P2 setup)
        intercept = rng.randint(10, 40)
        ys = [intercept + slope * x + rng.randint(-6, 6) for x in xs]

        fit = _fit(xs, ys)
        if fit["syy"] == 0:  # all y equal — no correlation defined
            continue
        if fit["sxy"] ** 2 == fit["sxx"] * fit["syy"]:  # perfect line — degenerate
            continue
        # x values with no gap between them leave no x to predict at below
        if max(xs) - min(xs) + 1 == n:
            continue
        break

    # predict at an x inside the range but off the data grid
    while True:
        x_pred = rng.randint(min(xs), max(xs))
        if x_pred not in xs:
            break

    a, b = fit["a"], fit["b"]
    prediction = a + b * x_pred

    # how every y changes, for the standard-deviation part (every y ≥ 6, since
    # intercept ≥ 10, slope·x ≥ 2 and noise ≥ −6, so subtracting 5 keeps it > 0)
    y_shift_kind = rng.choice(["add", "subtract", "multiply", "divide"])
    if y_shift_kind in ("add", "subtract"):
        y_shift_by = rng.randint(2, 5)
    elif y_shift_kind == "multiply":
        y_shift_by = rng.choice([2, 3])
    else:
        y_shift_by = 2
    sd_effect = {
        "add": "stay the same",
        "subtract": "stay the same",
        "multiply": "increase",
        "divide": "decrease",
    }[y_shift_kind]

    table_latex = xy_table_latex(xs, ys)

    return {
        "xs": xs,
        "ys": ys,
        "n": n,
        "x_pred": x_pred,
        "gradient": b,  # exact rational
        "intercept": a,  # exact rational
        "correlation": round(float(fit["r"]), 4),
        "prediction": prediction,  # exact rational
        "table_latex": table_latex,
        "mean_y": sympy.Rational(sum(ys), n),  # exact rational
        "y_shift_kind": y_shift_kind,  # add | subtract | multiply | divide
        "y_shift_by": y_shift_by,
        "sd_effect": sd_effect,  # increase | decrease | stay the same
    }


regression_line = Problem(
    id="regression_line",
    type_id="regression_line",
    name="Least-squares regression line, correlation and prediction",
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
    ],
    corpus_anchor=CorpusAnchor(
        paper="2024 Nov P2",
        question="1.1–1.3",  # regression / correlation / predict — recurs every P2
        # the sub-parts share a 6-mark block in our provenance notes; the
        # standalone answer-mark split is left unset rather than forced to match.
    ),
)


OPS = stats.OPS


def model(p: dict) -> ProblemModel:
    """The line from the calculator's fit, r, ŷ at the stated x, ȳ, and what
    changing every y does to σ."""
    xy = {"xs": "xs", "ys": "ys"}
    return ProblemModel(
        problem_id=regression_line.id,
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
        ),
    )


if __name__ == "__main__":
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry
    from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

    engine = Engine(registry=InMemoryRegistry({regression_line.id: regression_line}))

    def show(label, inst, *answers):
        attempt = SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
        r = inst.verifier.rate(attempt)
        print(
            f"  {label}: {r.marks_awarded}/{r.marks_possible}  "
            f"is_correct={r.is_correct}"
        )

    for seed in range(4):
        inst = engine.instantiate(regression_line.id, seed=seed)
        p = inst.params
        b2, a2 = round(float(p["gradient"]), 2), round(float(p["intercept"]), 2)
        pred2 = round(float(p["prediction"]), 2)
        rest = (p["correlation"], pred2, round(float(p["mean_y"]), 2), p["sd_effect"])
        print(f"=== seed {seed} ===")
        print(f"  x: {p['xs']}")
        print(f"  y: {p['ys']}")
        print(
            f"  ŷ = {a2} + {b2}x   r = {p['correlation']}   ŷ({p['x_pred']}) = {pred2}"
        )
        # calculator answers, rounded to 2 dp, all score
        show("2-dp calc values", inst, b2, a2, *rest)
        # regressing x-on-y (Sxy/Syy) instead of y-on-x is the classic error → misses
        xbar = sum(p["xs"]) / p["n"]
        ybar = sum(p["ys"]) / p["n"]
        syy = sum((y - ybar) ** 2 for y in p["ys"])
        sxy = sum((x - xbar) * (y - ybar) for x, y in zip(p["xs"], p["ys"]))
        show("x-on-y gradient ", inst, sxy / syy, a2, *rest)
