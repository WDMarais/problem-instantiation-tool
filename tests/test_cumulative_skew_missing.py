"""
``cumulative_skew_missing`` (2025 Nov P2 2): a cumulative frequency table of times
(the total, a count between two boundaries, the histogram, the skew), then quiz
scores with one withheld (the missing score, σ and the count outside one σ).

The generator's answers are never trusted: the frequencies, the midpoint mean, the
interpolated median, the missing score and σ are recomputed here in floats from
what the card prints (the running totals, the shown scores and their mean). Every
mark is round-tripped through the verifier, and the F1 predicate is exercised both
ways. Numbers only.
"""

import copy
import functools
import statistics
import types

import pytest

from content.problems import cumulative_skew_missing as module
from content.problems.cumulative_skew_missing import cumulative_skew_missing
from content.scope.cumulative_skew_missing import cumulative_skew_missing_in_scope
from content.steps import stats
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_SEEDS = range(200)
_KEYS = [s["param_key"] for s in cumulative_skew_missing.verifier_spec]


def _eng():
    return Engine(
        registry=InMemoryRegistry({cumulative_skew_missing.id: cumulative_skew_missing})
    )


@functools.cache
def _all_params():
    eng = _eng()
    return [
        (s, eng.instantiate(cumulative_skew_missing.id, seed=s).params) for s in _SEEDS
    ]


def _mean_median(uppers, cum):
    w = uppers[0]
    freqs = [b - a for a, b in zip([0] + cum[:-1], cum)]
    n = cum[-1]
    mean = sum(f * (u - w / 2) for f, u in zip(freqs, uppers)) / n
    k = next(i for i, c in enumerate(cum) if c >= n / 2)
    below = cum[k - 1] if k else 0
    median = uppers[k] - w + (n / 2 - below) / freqs[k] * w
    return freqs, mean, median


def _solve(p):
    """The answers recomputed from what the card prints, not from the draw."""
    uppers, cum = p["uppers"], p["cum"]
    freqs, mean, median = _mean_median(uppers, cum)
    if freqs == freqs[::-1]:
        skew = "symmetric"
    else:
        skew = "positively skewed" if mean > median else "negatively skewed"
    at = dict(zip(uppers, cum))
    x = p["n_scores"] * p["mean_given"] - sum(p["shown"])
    scores = [*p["shown"], x]
    sd = statistics.pstdev(scores)
    return {
        "total": cum[-1],
        "between": at[p["between_hi"]] - at[p["between_lo"]],
        "freqs": freqs,
        "skew": skew,
        "missing": x,
        "sd": sd,
        "outside": sum(abs(v - p["mean_given"]) > sd for v in scores),
    }


def test_every_answer_matches_an_independent_solve():
    for seed, p in _all_params():
        want = _solve(p)
        assert list(p["freqs"]) == want["freqs"], seed
        for key in _KEYS:
            if key == "skew":
                assert p[key] == want[key], seed
            else:
                tol = 0.006 if key == "sd" else 1e-9
                assert float(p[key]) == pytest.approx(want[key], abs=tol), (seed, key)


def test_the_source_numbers_reproduce_its_answers():
    # 2025 Nov P2 Q2: running totals 16, 40, 59, 67, 70 in classes of 20 give 70 in
    # all, 67 − 40 = 27 between 40 and 80, frequencies 16, 24, 19, 8, 3, and a
    # positive skew; eight scores 11, 14, 19, 20, 8, 10, 2, 14 with a mean of 12 for
    # nine give x = 10, σ = 5,23 and three scores outside one σ
    uppers, cum = [20, 40, 60, 80, 100], [16, 40, 59, 67, 70]
    assert stats.count_between(uppers, cum, 40, 80) == 27
    assert stats.frequencies(cum) == [16, 24, 19, 8, 3]
    bounds = [0, *uppers]
    assert stats.grouped_skew(bounds, [16, 24, 19, 8, 3]) == "positively skewed"
    shown = [11, 14, 19, 20, 8, 10, 2, 14]
    x = stats.missing_value(shown, 9, 12)
    assert x == 10
    scores = [*shown, x]
    var = stats.variance(scores, 12)
    assert float(stats.calculator_sd(var)) == pytest.approx(5.23, abs=0.005)
    assert stats.count_beyond(scores, 12, var, "outside") == 3


def test_draws_vary_the_shape_the_width_and_the_count():
    ps = [p for _, p in _all_params()]
    skews = [p["skew"] for p in ps]
    for shape in stats.SKEWS:
        assert skews.count(shape) / len(ps) > 0.1, shape
    assert {p["width"] for p in ps} == {10, 15, 20}
    assert {p["n_scores"] for p in ps} == {8, 9, 10, 11}
    assert len({p["outside"] for p in ps}) >= 4
    assert {p["context"] for p in ps} == set(module.CONTEXTS)


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    vals.update(overrides or {})
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def test_all_correct_scores_full_and_a_slip_loses_only_its_mark():
    eng = _eng()
    for seed in range(8):
        r = _rate(eng.instantiate(cumulative_skew_missing.id, seed=seed))
        assert r.marks_awarded == 6 == r.marks_possible, seed
    inst = eng.instantiate(cumulative_skew_missing.id, seed=0)
    p = inst.params
    other = next(s for s in stats.SKEWS if s != p["skew"])
    assert _rate(inst, {"skew": other}).marks_awarded == 5
    assert _rate(inst, {"between": p["between"] + 1}).marks_awarded == 5
    # σ as the calculator shows it, to 2 dp
    assert _rate(inst, {"sd": round(float(p["sd"]), 2)}).marks_awarded == 6


# --- the problem model ------------------------------------------------------


def test_replaying_the_ops_gives_every_stored_result():
    for seed, p in _all_params()[:40]:
        m = module.model(p)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_each_graded_ask_answers_its_parts_keys():
    by_part: dict[str, list[str]] = {}
    for s in cumulative_skew_missing.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    for seed, p in _all_params()[:20]:
        m = module.model(p)
        graded = [a for a in m.asks if a.answers]
        assert [a.key for a in graded] == list(by_part), seed
        for a in graded:
            assert list(a.answers) == by_part[a.key], (seed, a.key)
        assert all(same(v, p[k]) for k, v in m.answers().items()), seed


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    for seed, p in _all_params():
        reasons = cumulative_skew_missing_in_scope(types.SimpleNamespace(params=p))
        assert reasons == [], seed


def _drawn(seed=3, **changes):
    p = copy.deepcopy(dict(_all_params())[seed])
    p.update(changes)
    return types.SimpleNamespace(params=p)


def _with_freqs(freqs, skew, seed=3):
    cum = stats.cumulative(freqs)
    p = dict(_all_params())[seed]
    return _drawn(
        seed,
        cum=cum,
        total=cum[-1],
        freqs=freqs,
        skew=skew,
        between=dict(zip(p["uppers"], cum))[p["between_hi"]]
        - dict(zip(p["uppers"], cum))[p["between_lo"]],
    )


def test_predicate_rejects_a_wrong_skew():
    p = _drawn().params
    other = next(s for s in stats.SKEWS if s != p["skew"])
    reasons = cumulative_skew_missing_in_scope(_drawn(skew=other))
    assert any("the data are" in why for why in reasons), reasons


def test_predicate_rejects_a_shape_too_close_to_call():
    # lopsided but balanced: the mean equals the median, yet the bars don't mirror
    freqs = [2, 2, 3, 2, 3]
    p = dict(_all_params())[3]
    _, mean, median = _mean_median(p["uppers"], stats.cumulative(freqs))
    assert abs(mean - median) < p["width"] / 40
    reasons = cumulative_skew_missing_in_scope(_with_freqs(freqs, "positively skewed"))
    assert any("too close to call" in why for why in reasons), reasons


def test_predicate_rejects_a_flat_class():
    p = _drawn().params
    cum = list(p["cum"])
    cum[2] = cum[1]
    reasons = cumulative_skew_missing_in_scope(_drawn(cum=cum))
    assert any("do not rise" in why for why in reasons), reasons


def test_predicate_rejects_a_score_on_the_edge():
    # 0 and 10 with a mean of 5: σ = 5, so both scores sit on x̄ ± σ
    shown, n, m = [0], 2, 5
    var = stats.variance([0, 10], 5)
    reasons = cumulative_skew_missing_in_scope(
        _drawn(
            shown=shown,
            n_scores=n,
            mean_given=m,
            missing=10,
            scores=[0, 10],
            variance=var,
            sd=stats.calculator_sd(var),
            outside=0,
        )
    )
    assert any("on the edge" in why for why in reasons), reasons


def test_predicate_rejects_a_negative_missing_score():
    p = _drawn().params
    big = [25] * (p["n_scores"] - 1)
    reasons = cumulative_skew_missing_in_scope(_drawn(shown=big, mean_given=2))
    assert any("negative" in why for why in reasons), reasons


def test_template_builds_five_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.statistics import template_cumulative_skew_missing

    for detail in ("full", "short"):
        for _, p in _all_params()[:30]:
            card = template_cumulative_skew_missing(p, detail=detail)
            assert [sp.marks for sp in card.subparts] == [1, 2, 3, 1, 5]
            assert [sp.auto_marks for sp in card.subparts] == [1, 1, 0, 1, 3]
            assert all(sp.memo_steps for sp in card.subparts)
            assert p["skew"] in card.subparts[3].memo_steps[-1]
            assert card.subparts[2].memo_svg
            assert str(p["cum"][-1]) in card.display_math
    assert (
        PROBLEMS[cumulative_skew_missing.id].template
        is template_cumulative_skew_missing
    )
