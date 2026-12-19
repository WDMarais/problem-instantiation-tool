"""
``regression_spread`` (2023 Nov P2 1): the least-squares line of drinks sold on
temperature, a prediction, r and the band it names, then the mean tip, σ, and the
days whose tips were more than one σ below the mean.

The generator's answers are never trusted: the line, the prediction and r are
refitted here in floats from the printed table, the band is read off r by hand, and
the tips' mean, σ and count come from Python's ``statistics`` module. Every mark is
round-tripped through the verifier, and the F1 predicate is exercised both ways.
Numbers only.
"""

import copy
import functools
import math
import statistics
import types

import pytest

from content.problems import regression_spread as module
from content.problems.regression_spread import regression_spread
from content.scope.regression_spread import regression_spread_in_scope
from content.steps import stats
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(120)
_KEYS = [s["param_key"] for s in regression_spread.verifier_spec]


def _eng():
    return Engine(registry=InMemoryRegistry({regression_spread.id: regression_spread}))


@functools.cache
def _all_params():
    eng = _eng()
    return [(s, eng.instantiate(regression_spread.id, seed=s).params) for s in _SEEDS]


def _band(r):
    if abs(r) >= 0.9:
        strength = "very strong"
    elif abs(r) >= 0.7:
        strength = "strong"
    elif abs(r) >= 0.5:
        strength = "moderate"
    elif abs(r) >= 0.3:
        strength = "weak"
    else:
        strength = "very weak"
    return f"{strength} {'positive' if r > 0 else 'negative'}"


def _solve(p):
    """The answers recomputed from what the card prints, not from the draw."""
    xs, ys, tips = p["xs"], p["ys"], p["tips"]
    n = len(xs)
    xb, yb = sum(xs) / n, sum(ys) / n
    sxy = sum((x - xb) * (y - yb) for x, y in zip(xs, ys))
    sxx = sum((x - xb) ** 2 for x in xs)
    syy = sum((y - yb) ** 2 for y in ys)
    b = sxy / sxx
    a = yb - b * xb
    r = sxy / math.sqrt(sxx * syy)
    mu, sigma = statistics.fmean(tips), statistics.pstdev(tips)
    return {
        "gradient": b,
        "intercept": a,
        "prediction": a + b * p["x_pred"],
        "correlation": r,
        "interpretation": _band(r),
        "mean_tip": mu,
        "sd_tip": sigma,
        "count_below": sum(t < mu - sigma for t in tips),
    }


def test_every_answer_matches_an_independent_solve():
    for seed, p in _all_params():
        want = _solve(p)
        for key in _KEYS:
            if key == "interpretation":
                assert p[key] == want[key], seed
            else:
                assert float(p[key]) == pytest.approx(want[key], abs=5e-5), (seed, key)


def test_the_source_numbers_reproduce_its_answers():
    # 2023 Nov P2 Q1: r = 0,98 reads very strong positive; tips 100, 150, 130,
    # 200, 50, 180, 200, 190 have mean 150, σ = 50,50, and one below x̄ − σ
    assert stats.describe_r(0.98) == "very strong positive"
    tips = [100, 150, 130, 200, 50, 180, 200, 190]
    mean = stats.mean(tips)
    var = stats.variance(tips, mean)
    assert mean == 150
    assert stats.calculator_sd(var) == pytest.approx(50.4975, abs=1e-4)
    assert stats.count_beyond(tips, mean, var, "below") == 1


def test_describe_r_bands_and_its_edges():
    assert stats.describe_r(0.9) == "very strong positive"
    assert stats.describe_r(-0.8999) == "strong negative"
    assert stats.describe_r(0.5) == "moderate positive"
    assert stats.describe_r(-0.3) == "weak negative"
    assert stats.describe_r(0.2999) == "very weak positive"
    with pytest.raises(stats.NoDirectionError):
        stats.describe_r(0)


def test_draws_exercise_every_band_and_both_drinks():
    ps = [p for _, p in _all_params()]
    assert {p["interpretation"] for p in ps} == {
        f"{s} {d}"
        for s in ("very strong", "strong", "moderate", "weak", "very weak")
        for d in ("positive", "negative")
    }
    assert {p["drink"] for p in ps} == {"cold", "hot"}
    assert {int(p["count_below"]) for p in ps} >= {1, 2, 3}
    assert {p["n"] for p in ps} == {8, 9, 10}


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_slip_loses_only_its_mark():
    eng = _eng()
    for seed in range(8):
        r = _rate(eng.instantiate(regression_spread.id, seed=seed))
        assert r.marks_awarded == 8 == r.marks_possible, seed
    inst = eng.instantiate(regression_spread.id, seed=0)
    flipped = inst.params["interpretation"].replace("positive", "x")
    flipped = flipped.replace("negative", "positive").replace("x", "negative")
    assert _rate(inst, {"interpretation": flipped}).marks_awarded == 7
    # the sample σ (n − 1) instead of the population σ
    s = statistics.stdev(inst.params["tips"])
    assert _rate(inst, {"sd_tip": s}).marks_awarded == 7
    # spacing is forgiven
    spaced = "  " + inst.params["interpretation"].replace(" ", "   ") + " "
    assert _rate(inst, {"interpretation": spaced}).marks_awarded == 8


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params()[:40]:
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in regression_spread.verifier_spec:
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
        assert regression_spread_in_scope(types.SimpleNamespace(params=p)) == [], seed


def _drawn(seed=3, **changes):
    p = copy.deepcopy(dict(_all_params())[seed])
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_rejects_a_wrong_band():
    p = _drawn().params
    wrong = (
        "very weak positive"
        if p["interpretation"] != "very weak positive"
        else ("strong negative")
    )
    reasons = regression_spread_in_scope(_drawn(interpretation=wrong))
    assert any("not " + wrong in why for why in reasons), reasons


def _ten_days():
    """A drawn seed with ten days, to swap a ten-row table or ten tips into."""
    return next(s for s, p in _all_params() if p["n"] == 10)


def test_predicate_rejects_r_on_a_band_edge():
    # y = 3x + 50 ± 11 alternately over 12..21 °C: r = 0,6971, just under 0,7
    xs = list(range(12, 22))
    ys = [3 * x + 50 + (11 if i % 2 else -11) for i, x in enumerate(xs)]
    reasons = regression_spread_in_scope(_drawn(_ten_days(), xs=xs, ys=ys))
    assert any("too near 0.7" in why for why in reasons), reasons


def test_predicate_rejects_a_tip_on_the_edge():
    # five R100s and five R200s: mean 150, σ 50, so every R100 sits on x̄ − σ
    reasons = regression_spread_in_scope(_drawn(_ten_days(), tips=[100, 200] * 5))
    assert any("too near x̄ − σ" in why for why in reasons), reasons


@pytest.mark.parametrize("detail", ["full", "short"])
def test_template_builds_seven_parts_and_is_registered(detail):
    from worksheets.generate import PROBLEMS
    from worksheets.templates.statistics import template_regression_spread

    for _, p in _all_params()[:30]:
        card = template_regression_spread(p, detail=detail)
        assert [sp.marks for sp in card.subparts] == [3, 2, 1, 1, 2, 1, 2]
        assert [sp.auto_marks for sp in card.subparts] == [2, 1, 1, 1, 1, 1, 1]
        assert all(sp.memo_steps for sp in card.subparts)
        assert p["interpretation"] in card.subparts[3].memo_steps[-1]
        assert card.subparts[-1].memo_steps[-1].endswith(f"= {p['count_below']}")
        assert p["drink"] in card.instruction
    assert PROBLEMS[regression_spread.id].template is template_regression_spread
