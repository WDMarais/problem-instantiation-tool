"""
``regression_target`` (2024 Nov P2 1): route lengths and parcels, the regression
line as a minimum target, and the most extra parcels any driver needs.

The generator's answers are never trusted: the line, r and ȳ are recomputed with
Python's statistics module, the furthest point below the line by scanning every
pair, and its whole target from the 2-dp line the memo writes, rounded up. Every
mark is round-tripped through the verifier, and the F1 predicate is exercised both
ways. Numbers only.
"""

import math
import statistics as pystats
import types
from fractions import Fraction

import pytest
import sympy

from content.problems import regression_target as module
from content.problems.regression_target import regression_target
from content.scope.regression_target import regression_target_in_scope
from content.steps import stats
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)
_KEYS = [s["param_key"] for s in regression_target.verifier_spec]

# 2024 Nov P2 Q1 — the table, the x it predicts at, and adding 5 to every y
_SRC_X = [34, 32, 40, 27, 33, 28, 27, 55, 39, 44, 30, 57, 28, 32, 31]
_SRC_Y = [26, 21, 6, 20, 16, 26, 23, 7, 18, 14, 17, 8, 28, 25, 20]


def _eng():
    return Engine(registry=InMemoryRegistry({regression_target.id: regression_target}))


def _params():
    eng = _eng()
    for seed in _SEEDS:
        yield seed, eng.instantiate(regression_target.id, seed=seed).params


def _memo_2dp(v: float) -> float:
    """To 2 dp with a half away from zero, as a calculator shows it."""
    return math.copysign(math.floor(abs(v) * 100 + 0.5 + 1e-9) / 100, v)


def _solve(xs, ys, x_pred):
    """Every answer from the table alone."""
    fit = pystats.linear_regression(xs, ys)
    b, a = fit.slope, fit.intercept
    below = max(zip(xs, ys), key=lambda pt: a + b * pt[0] - pt[1])
    target = math.ceil(_memo_2dp(a) + _memo_2dp(b) * below[0] - 1e-9)
    return {
        "gradient": b,
        "intercept": a,
        "correlation": pystats.correlation(xs, ys),
        "prediction": a + b * x_pred,
        "mean_y": Fraction(sum(ys), len(ys)),
        "furthest_below": below,
        "increase": target - below[1],
    }


def test_every_answer_matches_an_independent_solve():
    for seed, p in _params():
        want = _solve(p["xs"], p["ys"], p["x_pred"])
        for key in ("gradient", "intercept", "prediction"):
            assert abs(float(p[key]) - want[key]) < 1e-9, (seed, key)
        assert abs(p["correlation"] - want["correlation"]) < 1e-4, seed
        assert p["mean_y"] == want["mean_y"], seed
        assert tuple(p["furthest_below"]) == want["furthest_below"], seed
        assert p["increase"] == want["increase"], seed


def test_the_source_numbers_reproduce_its_answers():
    # ŷ = 39,46 − 0,59x; r = −0,8; ŷ(29) = 22,35; ȳ = 18,33; (40; 6) is furthest
    # below, its target 16, so 10 more
    got = _solve(_SRC_X, _SRC_Y, 29)
    assert (_memo_2dp(got["intercept"]), _memo_2dp(got["gradient"])) == (39.46, -0.59)
    assert round(got["correlation"], 1) == -0.8
    assert round(39.46 - 0.59 * 29, 2) == 22.35
    assert round(float(got["mean_y"]), 2) == 18.33
    assert got["furthest_below"] == (40, 6) and got["increase"] == 10
    assert stats.sd_effect("add") == "stay the same"


def test_draws_exercise_variety():
    ps = [p for _, p in _params()]
    assert {p["y_shift_kind"] for p in ps} == {"add", "subtract", "multiply"}
    assert {p["n"] for p in ps} == set(range(10, 16))
    assert all(p["gradient"] < 0 for p in ps)
    assert len({int(p["increase"]) for p in ps}) >= 6
    # two drivers on the same route length, as in the source, happen too
    assert any(len(set(p["xs"])) < p["n"] for p in ps)


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_slip_loses_only_its_marks():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(regression_target.id, seed=seed))
        assert r.marks_awarded == 7 == r.marks_possible, seed
    inst = eng.instantiate(regression_target.id, seed=0)
    p = inst.params
    # the target itself given, not the extra parcels
    assert _rate(inst, {"increase": p["target"]}).marks_awarded == 6
    # the target left unrounded: one short of the whole minimum
    short = math.floor(float(p["intercept"] + p["gradient"] * p["furthest_below"][0]))
    if short != p["target"]:
        slip = short - p["furthest_below"][1]
        assert _rate(inst, {"increase": slip}).marks_awarded == 6


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in list(_params())[:60]:
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in regression_target.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    for seed, p in list(_params())[:20]:
        m = module.model(p)
        assert [a.key for a in m.asks] == list(by_part), seed
        for a in m.asks:
            assert list(a.answers) == by_part[a.key], (seed, a.key)
        assert all(same(v, p[k]) for k, v in m.answers().items()), seed


def test_the_new_ops_on_small_cases():
    assert stats.to_2dp(sympy.Rational(-117, 200)) == sympy.Rational(-59, 100)
    assert stats.to_2dp(sympy.Rational(179, 40)) == sympy.Rational(448, 100)
    assert stats.round_up(sympy.Rational(1586, 100)) == 16
    assert stats.round_up(sympy.Integer(16)) == 16
    # ŷ = 10 − x: (2; 5) is 3 below, (1; 9) is on it, (4; 7) is 1 above
    assert stats.furthest_below((1, 2, 4), (9, 5, 7), 10, -1) == (2, 5)


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(regression_target.id, seed=seed)
        assert regression_target_in_scope(inst) == [], seed


def _stem(xs, ys, x_pred=29, kind="add", by=5):
    """An instance built from a table by the steps, to hand the predicate."""
    a, b = stats.least_squares(xs, ys)
    x0, y0 = stats.furthest_below(xs, ys, a, b)
    target = stats.round_up(stats.to_2dp(a) + stats.to_2dp(b) * x0)
    return types.SimpleNamespace(
        params={
            "xs": xs,
            "ys": ys,
            "x_pred": x_pred,
            "gradient": b,
            "intercept": a,
            "correlation": stats.correlation(xs, ys),
            "prediction": a + b * x_pred,
            "mean_y": stats.mean(ys),
            "y_shift_kind": kind,
            "y_shift_by": by,
            "sd_effect": stats.sd_effect(kind),
            "furthest_below": (x0, y0),
            "target": target,
            "increase": target - y0,
        }
    )


def test_predicate_accepts_the_source():
    assert regression_target_in_scope(_stem(_SRC_X, _SRC_Y)) == []


def test_predicate_rejects_a_positive_association():
    ys = [60 - y for y in _SRC_Y]
    reasons = regression_target_in_scope(_stem(_SRC_X, ys))
    assert any("not negative" in why for why in reasons)


def test_predicate_rejects_a_wrong_increase():
    inst = _stem(_SRC_X, _SRC_Y)
    inst.params["increase"] = 9
    (why,) = regression_target_in_scope(inst)
    assert "increase" in why


def test_predicate_rejects_two_points_equally_far_below():
    # residuals −2, 1, 1, 1, 1, −2 sum to 0 and to 0 against x, so the fit is
    # exactly ŷ = 20 − x, and (1; 17) and (7; 11) both lie 2 below it
    xs, ys = [1, 2, 3, 5, 6, 7], [17, 19, 18, 16, 15, 11]
    assert stats.least_squares(xs, ys) == (20, -1)
    reasons = regression_target_in_scope(_stem(xs, ys, x_pred=4))
    assert any("not clearly furthest" in why for why in reasons), reasons


@pytest.mark.parametrize("detail", ["full", "short"])
def test_template_builds_six_parts_and_is_registered(detail):
    from worksheets.generate import PROBLEMS
    from worksheets.templates.statistics import template_regression_target

    for _, p in list(_params())[:30]:
        card = template_regression_target(p, detail=detail)
        assert [sp.marks for sp in card.subparts] == [3, 1, 2, 1, 1, 2]
        assert [sp.auto_marks for sp in card.subparts] == [2, 1, 1, 1, 1, 1]
        assert all(sp.memo_steps for sp in card.subparts)
        memo = " ".join(card.subparts[-1].memo_steps)
        assert f"= {int(p['increase'])}" in memo
        if detail == "full":
            x0, y0 = p["furthest_below"]
            assert f"({x0};\\ {y0})" in memo
    assert PROBLEMS[regression_target.id].template is template_regression_target
