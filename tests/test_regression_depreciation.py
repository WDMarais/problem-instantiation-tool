"""
``regression_depreciation`` (2025 Nov P2 1): the least-squares line of asking price
on age for second-hand vehicles, a prediction at an age no vehicle has, r and
whether that prediction is valid, and the average yearly decrease.

The generator's answers are never trusted: the line, the prediction and r are
refitted here in floats from the printed table, and the verdict is read off r by
hand. Every mark is round-tripped through the verifier, and the F1 predicate is
exercised both ways. Numbers only.
"""

import copy
import functools
import math
import types

import pytest

from content.problems import regression_depreciation as module
from content.problems.regression_depreciation import regression_depreciation
from content.scope.regression_depreciation import regression_depreciation_in_scope
from content.steps import stats
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(150)
_KEYS = [s["param_key"] for s in regression_depreciation.verifier_spec]


def _eng():
    return Engine(
        registry=InMemoryRegistry({regression_depreciation.id: regression_depreciation})
    )


@functools.cache
def _all_params():
    eng = _eng()
    return [
        (s, eng.instantiate(regression_depreciation.id, seed=s).params) for s in _SEEDS
    ]


def _fit(xs, ys):
    n = len(xs)
    xb, yb = sum(xs) / n, sum(ys) / n
    sxy = sum((x - xb) * (y - yb) for x, y in zip(xs, ys))
    sxx = sum((x - xb) ** 2 for x in xs)
    syy = sum((y - yb) ** 2 for y in ys)
    b = sxy / sxx
    return yb - b * xb, b, sxy / math.sqrt(sxx * syy)


def _solve(p):
    """The answers recomputed from what the card prints, not from the draw."""
    a, b, r = _fit(p["xs"], p["ys"])
    return {
        "intercept": a,
        "gradient": b,
        "prediction": a + b * p["x_pred"],
        "correlation": r,
        "validity": "valid" if abs(r) >= 0.7 else "not valid",
        "decrease": round(-b, 2),
    }


def test_every_answer_matches_an_independent_solve():
    for seed, p in _all_params():
        want = _solve(p)
        for key in _KEYS:
            if key == "validity":
                assert p[key] == want[key], seed
            else:
                tol = 0.006 if key == "decrease" else 5e-5
                assert float(p[key]) == pytest.approx(want[key], abs=tol), (seed, key)


def test_the_source_numbers_reproduce_its_answers():
    # 2025 Nov P2 Q1: ages 2, 3, 3, 4, 4, 4, 6, 6, 7, 7, 8 against prices (R1000s)
    # 293, 265, 256, 219, 241, 246, 226, 176, 154, 180, 148 give
    # ŷ = 331 397,20 − 22 988,32x, ŷ(5) = 216 455,60 from the 2-dp line, and
    # r = −0,95, so the prediction is valid; the yearly decrease is R22 988,32
    xs = [2, 3, 3, 4, 4, 4, 6, 6, 7, 7, 8]
    ys = [1000 * y for y in (293, 265, 256, 219, 241, 246, 226, 176, 154, 180, 148)]
    a, b = stats.least_squares(xs, ys)
    assert float(stats.to_2dp(a)) == 331397.20
    assert float(stats.to_2dp(b)) == -22988.32
    assert round(331397.20 - 22988.32 * 5, 2) == 216455.60
    r = stats.correlation(xs, ys)
    assert round(r, 2) == -0.95
    assert stats.prediction_validity(r) == "valid"
    assert stats.OPS["decrease_per_unit"](b) == (stats.to_2dp(-b),)


def test_prediction_validity_edges():
    assert stats.prediction_validity(-0.7) == "valid"
    assert stats.prediction_validity(0.4999) == "not valid"
    with pytest.raises(stats.UnclearValidityError):
        stats.prediction_validity(-0.6)


def test_draws_vary_the_verdict_the_size_and_repeat_ages():
    ps = [p for _, p in _all_params()]
    verdicts = [p["validity"] for p in ps]
    assert 0.5 < verdicts.count("valid") / len(ps) < 0.8
    assert {p["n"] for p in ps} == {9, 10, 11, 12}
    assert {p["vehicle"] for p in ps} == set(module.VEHICLES)
    repeats = sum(len(set(p["xs"])) < p["n"] for p in ps)
    assert repeats / len(ps) > 0.9  # ages drawn with replacement mostly repeat
    assert len({p["x_pred"] for p in ps}) >= 6


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_slip_loses_only_its_mark():
    eng = _eng()
    for seed in range(8):
        r = _rate(eng.instantiate(regression_depreciation.id, seed=seed))
        assert r.marks_awarded == 6 == r.marks_possible, seed
    inst = eng.instantiate(regression_depreciation.id, seed=0)
    p = inst.params
    flipped = "not valid" if p["validity"] == "valid" else "valid"
    assert _rate(inst, {"validity": flipped}).marks_awarded == 5
    # the decrease written as the signed gradient
    assert _rate(inst, {"decrease": -p["decrease"]}).marks_awarded == 5
    # the memo's own rounding: the 2-dp line's prediction still scores
    a, b = round(float(p["intercept"]), 2), round(float(p["gradient"]), 2)
    assert _rate(inst, {"prediction": a + b * p["x_pred"]}).marks_awarded == 6


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params()[:40]:
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in regression_depreciation.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    for seed, p in _all_params()[:20]:
        m = module.model(p)
        assert [a.key for a in m.asks] == list(by_part), seed
        for a in m.asks:
            assert list(a.answers) == by_part[a.key], (seed, a.key)
        assert all(same(v, p[k]) for k, v in m.answers().items()), seed


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    for seed, p in _all_params():
        reasons = regression_depreciation_in_scope(types.SimpleNamespace(params=p))
        assert reasons == [], seed


def _drawn(seed=3, **changes):
    p = copy.deepcopy(dict(_all_params())[seed])
    p.update(changes)
    return types.SimpleNamespace(params=p)


def _with_table(xs, ys, seed=3):
    a, b, r = _fit(xs, ys)
    gaps = sorted(set(range(min(xs) + 1, max(xs))) - set(xs))
    return _drawn(
        seed,
        xs=xs,
        ys=ys,
        n=len(xs),
        intercept=a,
        gradient=b,
        prediction=a + b * gaps[0],
        x_pred=gaps[0],
        correlation=round(r, 4),
        decrease=round(-b, 2),
    )


def test_predicate_rejects_a_wrong_verdict():
    p = _drawn().params
    flipped = "not valid" if p["validity"] == "valid" else "valid"
    reasons = regression_depreciation_in_scope(_drawn(validity=flipped))
    assert any("makes the prediction" in why for why in reasons), reasons


def test_predicate_rejects_a_moderate_r():
    # a falling line with alternate ±50 000 scatter: r = −0,61, no clear verdict
    xs = [1, 2, 4, 5, 6, 8, 9, 10, 10]
    ys = [300000 - 10000 * x + (50000 if i % 2 else -50000) for i, x in enumerate(xs)]
    assert 0.5 < abs(_fit(xs, ys)[2]) < 0.7
    reasons = regression_depreciation_in_scope(_with_table(xs, ys))
    assert any("no clear verdict" in why for why in reasons), reasons


def test_predicate_rejects_a_rising_line():
    xs = [1, 2, 4, 5, 6, 8, 9, 10, 10]
    ys = [100000 + 10000 * x for x in xs]
    reasons = regression_depreciation_in_scope(_with_table(xs, ys))
    assert any("no decrease" in why for why in reasons), reasons


def test_predicate_rejects_an_age_on_the_table():
    p = _drawn().params
    reasons = regression_depreciation_in_scope(_drawn(x_pred=p["xs"][1]))
    assert any("not a gap" in why for why in reasons), reasons


def test_template_builds_four_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.statistics import template_regression_depreciation

    for detail in ("full", "short"):
        for _, p in _all_params()[:30]:
            card = template_regression_depreciation(p, detail=detail)
            assert [sp.marks for sp in card.subparts] == [3, 2, 2, 1]
            assert [sp.auto_marks for sp in card.subparts] == [2, 1, 2, 1]
            assert all(sp.memo_steps for sp in card.subparts)
            assert p["validity"] in card.subparts[2].memo_steps[-1]
            assert p["vehicle"] in card.instruction
    assert (
        PROBLEMS[regression_depreciation.id].template
        is template_regression_depreciation
    )
