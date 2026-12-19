"""
One dataset, four questions: the line, a prediction, a count against one σ and an
outlier — ``regression_outlier`` (2026 May/June P2 1).

The generator's answers are never trusted: the table is read back out of the card's
LaTeX, and the line, the prediction, ȳ, σ and the count are recomputed from it in
floats, with the count's direction read from the question's words. The outlier
answer is recomputed from leave-one-out lines. Every engine mark is round-tripped
through the verifier, and the F1 predicate is exercised both ways.
"""

import math
import re
import types

import pytest

from content.problems.regression_outlier import (
    DIRECTIONS,
    SHOWS,
    count,
    fit,
    loo_residuals,
    regression_outlier,
)
from content.scope.regression_outlier import regression_outlier_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)


def _eng():
    return Engine(
        registry=InMemoryRegistry({regression_outlier.id: regression_outlier})
    )


def _card(p):
    from worksheets.templates.statistics import template_regression_outlier

    return template_regression_outlier(p)


def _table(card):
    """The (x, y) pairs as the card prints them."""
    xs, ys = [], []
    for row, out in ((r"x & ([\d &]+?) \\\\", xs), (r"y & ([\d &]+?)\\end", ys)):
        for cells in re.findall(row, card.display_math):
            out += [int(c) for c in cells.split("&")]
    return xs, ys


def _solve(card, x_pred):
    xs, ys = _table(card)
    n = len(xs)
    xb, yb = sum(xs) / n, sum(ys) / n
    b = sum((x - xb) * (y - yb) for x, y in zip(xs, ys)) / sum(
        (x - xb) ** 2 for x in xs
    )
    a = yb - b * xb
    sd = math.sqrt(sum((y - yb) ** 2 for y in ys) / n)
    asked = card.subparts[2].instruction
    if "above" in asked:
        k = sum(y > yb + sd for y in ys)
    elif "below" in asked:
        k = sum(y < yb - sd for y in ys)
    else:
        assert "within" in asked, asked
        k = sum(yb - sd <= y <= yb + sd for y in ys)
    return b, a, a + b * x_pred, yb, sd, k


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(regression_outlier.id, seed=seed).params
        card = _card(p)
        assert f"{p['x_pred']} items" in card.subparts[1].instruction
        got = (
            p["gradient"],
            p["intercept"],
            p["prediction"],
            p["mean_y"],
            p["sd_y"],
            p["count"],
        )
        for mine, theirs in zip(_solve(card, p["x_pred"]), got):
            assert math.isclose(mine, float(theirs), abs_tol=1e-4), seed


def test_the_outlier_answer_is_the_data_s():
    # an outlier stands out from the line through the others; clean data has none
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(regression_outlier.id, seed=seed).params
        res = [abs(r) for r in loo_residuals(p["xs"], p["ys"])]
        if p["outlier"] is None:
            assert max(res) <= 12, seed
        else:
            i = list(zip(p["xs"], p["ys"])).index(p["outlier"])
            assert res[i] == max(res) and res[i] >= 25, seed
            memo = " ".join(_card(p).subparts[3].memo_steps)
            assert f"({p['outlier'][0]};\\ {p['outlier'][1]})" in memo, seed


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P2 Q1 (numbers only): A = 39,47, B = 1,44, ŷ(150) = 255,28 on
    # the calculator, ȳ = 195,33, σ = 101,84, 3 above ȳ + σ; the outlier (95; 350)
    xs = [62, 111, 22, 48, 124, 180, 89, 96, 95, 260, 98, 115]
    ys = [124, 209, 41, 88, 208, 320, 148, 158, 350, 388, 145, 165]
    a, b = fit(xs, ys)
    assert (round(float(a), 2), round(float(b), 2)) == (39.47, 1.44)
    assert round(float(a + b * 150), 2) == 255.28
    k, mean, sigma = count(ys, "above")
    assert (round(float(mean), 2), round(float(sigma), 2), k) == (195.33, 101.84, 3)
    res = [abs(r) for r in loo_residuals(xs, ys)]
    assert res.index(max(res)) == xs.index(95)


def test_the_draw_varies():
    eng = _eng()
    ps = [eng.instantiate(regression_outlier.id, seed=s).params for s in _SEEDS]
    assert {p["show"] for p in ps} == set(SHOWS)
    assert {p["direction"] for p in ps} == set(DIRECTIONS)
    have = [p for p in ps if p["outlier"] is not None]
    assert 0.45 < len(have) / len(ps) < 0.8
    above = {
        p["outlier"][1] > p["intercept"] + p["gradient"] * p["outlier"][0] for p in have
    }
    assert above == {True, False}
    assert {p["n"] for p in ps} == set(range(8, 13))
    assert len({p["count"] for p in ps}) > 4


def test_the_card_renders_every_presentation():
    eng = _eng()
    for seed in range(60):
        p = eng.instantiate(regression_outlier.id, seed=seed).params
        card = _card(p)
        assert [s.marks for s in card.subparts] == [3, 2, 4, 1]
        assert [s.auto_marks for s in card.subparts] == [2, 1, 3, 0]
        dots = (card.graph_svg or "").count("<circle")
        assert dots == {"plot": p["n"], "grid": 0, "table": 0}[p["show"]], seed
        assert (card.graph_svg is None) == (p["show"] == "table"), seed
        assert card.subparts[3].memo_svg.count("<circle") == p["n"], seed


# ── grading ──────────────────────────────────────────────────────────────────────


def _rate(inst, steps):
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(s) for s in steps]))


def _calculator(p):
    return [
        f"{float(p[k]):.2f}"
        for k in ("gradient", "intercept", "prediction", "mean_y", "sd_y")
    ] + [str(p["count"])]


def test_the_calculator_s_answers_score():
    for seed in range(20):
        inst = _eng().instantiate(regression_outlier.id, seed=seed)
        r = _rate(inst, _calculator(inst.params))
        assert (r.marks_awarded, r.marks_possible) == (6, 6), seed


def test_the_sample_standard_deviation_misses():
    inst = _eng().instantiate(regression_outlier.id, seed=3)
    p = inst.params
    n = p["n"]
    answers = _calculator(p)
    answers[4] = f"{p['sd_y'] * math.sqrt(n / (n - 1)):.2f}"
    assert _rate(inst, answers).marks_awarded == 5


# ── the F1 predicate, both ways ──────────────────────────────────────────────────


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(regression_outlier.id, seed=seed)
        assert regression_outlier_in_scope(inst) == [], seed


def _first(has_outlier):
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(regression_outlier.id, seed=seed).params
        if (p["outlier"] is not None) == has_outlier:
            return p
    pytest.fail("no such draw")


def _with(p, **changes):
    return types.SimpleNamespace(params={**p, **changes})


def test_an_unnamed_outlier_is_rejected():
    p = _first(True)
    reasons = regression_outlier_in_scope(_with(p, outlier=None))
    assert any("no outlier is named" in r for r in reasons), reasons


def test_a_point_named_that_is_not_far_is_rejected():
    p = _first(False)
    reasons = regression_outlier_in_scope(_with(p, outlier=(p["xs"][0], p["ys"][0])))
    assert any("only" in r for r in reasons), reasons


def test_a_wrong_count_is_rejected():
    p = _first(False)
    reasons = regression_outlier_in_scope(_with(p, count=p["count"] + 1))
    assert any("count" in r for r in reasons), reasons


def test_a_prediction_on_a_data_x_is_rejected():
    p = _first(False)
    reasons = regression_outlier_in_scope(_with(p, x_pred=p["xs"][1]))
    assert any("x_pred" in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.statistics import template_regression_outlier

    assert PROBLEMS[regression_outlier.id].template is template_regression_outlier
