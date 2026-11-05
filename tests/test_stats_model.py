"""
The data families on the problem model: mean_stddev, premium_increase_analysis,
stats_one_var, box_whisker_in_x, regression_line, regression_outlier, stats_grouped,
grouped_ogive and grouped_mean_solve each have a model whose givens are what the
card prints and whose moves name ops in ``content.steps.stats``.

The answers are checked against independent computations (Python's statistics
module for x̄, σ, the least-squares line and r, a fresh count, the quartiles by
position, the IQR equation solved by substitution, σ of the changed y, the
running totals by accumulation, the class reached by counting, k substituted back
into the estimated mean), against
the graded params, and by replaying the ops.
Numbers only.
"""

import statistics as pystats
from fractions import Fraction
from itertools import accumulate

import pytest
import sympy

from content.problems import (
    box_whisker_in_x,
    grouped_mean_solve,
    grouped_ogive,
    mean_stddev,
    premium_increase_analysis,
    regression_line,
    regression_outlier,
    statistics_grouped,
    statistics_one_var,
)
from content.steps.stats import (
    NotOneSolutionError,
    NoUniqueModeError,
    UnknownDirectionError,
    count_beyond,
    count_within,
    frequency_from_mean,
    lower_half,
    median,
    modal_class,
    mode,
    sd_effect,
    solve_for_x,
    unknown_increase,
    upper_half,
    whole,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry

_PROBLEMS = {
    mean_stddev: mean_stddev.mean_stddev,
    premium_increase_analysis: premium_increase_analysis.premium_increase_analysis,
    statistics_one_var: statistics_one_var.problem,
    box_whisker_in_x: box_whisker_in_x.box_whisker_in_x,
    regression_line: regression_line.regression_line,
    regression_outlier: regression_outlier.regression_outlier,
    statistics_grouped: statistics_grouped.problem,
    grouped_ogive: grouped_ogive.grouped_ogive,
    grouped_mean_solve: grouped_mean_solve.grouped_mean_solve,
}
_SEEDS = range(200)
DIRS = ("above", "below", "within")
_x = sympy.Symbol("x")


def _id(mod):
    return mod.__name__.rsplit(".", 1)[1]


def _models(mod):
    prob = _PROBLEMS[mod]
    eng = Engine(registry=InMemoryRegistry({prob.id: prob}))
    for seed in _SEEDS:
        p = eng.instantiate(prob.id, seed=seed).params
        yield seed, p, mod.model(p)


@pytest.mark.parametrize("mod", list(_PROBLEMS), ids=_id)
def test_replaying_the_ops_gives_every_stored_result(mod):
    for seed, _, m in _models(mod):
        got = replay(m, mod.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


@pytest.mark.parametrize("mod", list(_PROBLEMS), ids=_id)
def test_the_answers_are_the_graded_params_by_part(mod):
    spec = [s for s in _PROBLEMS[mod].verifier_spec if "param_key" in s]
    for seed, p, m in _models(mod):
        if "part" in spec[0]:
            by_part: dict[str, list[str]] = {}
            for s in spec:
                by_part.setdefault(s["part"], []).append(s["param_key"])
            assert [a.key for a in m.asks] == list(by_part)
            for a in m.asks:
                assert list(a.answers) == by_part[a.key], (seed, a.key)
        else:
            (ask,) = m.asks
            assert list(ask.answers) == [s["param_key"] for s in spec]
        assert all(same(v, p[k]) for k, v in m.answers().items()), seed


def test_mean_and_sigma_match_the_statistics_module():
    for mod in (mean_stddev, premium_increase_analysis):
        for seed, p, m in _models(mod):
            data, ans = p["data"], m.answers()
            assert Fraction(pystats.fmean(data)).limit_denominator(1000) == Fraction(
                int(ans["mean"].p), int(ans["mean"].q)
            ), seed
            assert abs(ans["stddev"] - pystats.pstdev(data)) < 1e-4, seed
            sigma = pystats.pstdev(data)
            mu = pystats.fmean(data)
            near = [x for x in data if abs(abs(x - mu) - sigma) < 1e-9]
            if not near:  # off the boundary, a float count is safe to compare
                inside = sum(1 for x in data if abs(x - mu) <= sigma)
                assert ans["within_1sd"] == inside, seed


def test_the_quartiles_are_the_medians_of_the_halves():
    for seed, p, m in _models(statistics_one_var):
        data, ans = p["data"], m.answers()
        n = len(data)
        assert ans["median"] == Fraction(pystats.median(data)), seed
        assert ans["q1"] == Fraction(pystats.median(data[: n // 2])), seed
        assert ans["q3"] == Fraction(pystats.median(data[n - n // 2 :])), seed
        assert ans["mode"] == pystats.mode(data), seed


def test_the_iqr_equation_holds_at_x():
    for seed, p, m in _models(box_whisker_in_x):
        q1, q3 = (box_whisker_in_x.as_expr(*p["coeffs"][k]) for k in ("q1", "q3"))
        xv = m.answers()["x"]
        assert (q3 - q1).subs(_x, xv) == p["iqr"], seed


def test_the_line_and_r_match_the_statistics_module():
    for mod in (regression_line, regression_outlier):
        for seed, p, m in _models(mod):
            ans = m.answers()
            fit = pystats.linear_regression(p["xs"], p["ys"])
            assert abs(float(ans["gradient"]) - fit.slope) < 1e-9, seed
            assert abs(float(ans["intercept"]) - fit.intercept) < 1e-9, seed
            pred = fit.intercept + fit.slope * p["x_pred"]
            assert abs(float(ans["prediction"]) - pred) < 1e-9, seed
            if mod is regression_line:
                r = pystats.correlation(p["xs"], p["ys"])
                assert abs(ans["correlation"] - r) < 1e-4, seed
                assert ans["mean_y"] == Fraction(sum(p["ys"]), len(p["ys"])), seed


def test_the_sd_effect_is_what_changing_every_y_does():
    for seed, p, m in _models(regression_line):
        kind, by = p["y_shift_kind"], p["y_shift_by"]
        moved = {
            "add": lambda y: y + by,
            "subtract": lambda y: y - by,
            "multiply": lambda y: y * by,
            "divide": lambda y: y / by,
        }[kind]
        before, after = pystats.pstdev(p["ys"]), pystats.pstdev(map(moved, p["ys"]))
        expect = (
            "stay the same"
            if abs(after - before) < 1e-9
            else ("increase" if after > before else "decrease")
        )
        assert m.answers()["sd_effect"] == expect, seed


def test_the_count_against_one_sigma_is_a_fresh_count():
    for seed, p, m in _models(regression_outlier):
        ys, ans = p["ys"], m.answers()
        mu, sigma = pystats.fmean(ys), pystats.pstdev(ys)
        assert abs(ans["sd_y"] - sigma) < 1e-4, seed
        hits = {
            "above": [y for y in ys if y > mu + sigma],
            "below": [y for y in ys if y < mu - sigma],
            "within": [y for y in ys if mu - sigma <= y <= mu + sigma],
        }[p["direction"]]
        assert ans["count"] == len(hits), seed


def test_the_grouped_classes_and_angle_by_counting():
    for seed, p, m in _models(statistics_grouped):
        freqs, labels, total, ans = p["freqs"], p["labels"], p["total"], m.answers()
        assert ans["least_freq_class"] == labels[freqs.index(min(freqs))], seed
        # the class holding the value at position p% of n, found by walking the data
        pos, seen = p["percentile_p"] * total / 100, 0
        for label, f in zip(labels, freqs):
            seen += f
            if seen >= pos:
                break
        assert ans["percentile_class"] == label, seed
        assert abs(ans["pie_angle"] - max(freqs) * 360 / total) <= 0.5, seed


def test_the_ogive_totals_and_median():
    for seed, p, m in _models(grouped_ogive):
        ans, bounds = m.answers(), p["bounds"]
        cum = list(accumulate(p["freqs"]))
        assert list(ans["cum_first"]) + list(ans["cum_last"]) == cum, seed
        # the smooth reading sits within 1 of the reading off straight lines
        half, prev = cum[-1] / 2, 0
        for a, b, c in zip(bounds, bounds[1:], cum):
            if c >= half:
                straight = a + (half - prev) / (c - prev) * (b - a)
                break
            prev = c
        assert abs(ans["median"] - straight) <= 1.05, seed


def test_k_gives_back_the_estimated_mean():
    for seed, p, m in _models(grouped_mean_solve):
        k = m.answers()["unknown_frequency"]
        fs = [k if f is None else f for f in p["frequencies"]]
        est = Fraction(sum(f * x for f, x in zip(fs, p["midpoints"])), sum(fs))
        assert est == p["mean_given"] and k >= 1, seed


def test_the_ops_on_small_cases():
    # SA quartiles: odd n leaves the median out of both halves
    data = (1, 3, 5, 7, 9, 11, 13)
    assert lower_half(data) == (1, 3, 5) and upper_half(data) == (9, 11, 13)
    assert median(lower_half(data)) == 3 and median(upper_half(data)) == 11
    assert median((1, 2, 3, 4)) == sympy.Rational(5, 2)
    # within one σ, decided exactly: 2 and 4 sit on the boundary (σ = 1)
    assert count_within((2, 4), 3, 1) == 2
    # k from a new mean: (110 + 200(1 + k/100)) / 3 = 150 → k = 70
    assert unknown_increase(110, 200, 3, 150) == 70
    assert whole(sympy.Rational(139, 2)) == 70 and whole(sympy.Rational(69, 1)) == 69
    # (1, 2, 3, 6): x̄ = 3, σ² = 3.5; 6 is past x̄ + σ, 1 past x̄ − σ, 2 and 3 within
    data = (1, 2, 3, 6)
    got = [count_beyond(data, 3, sympy.Rational(7, 2), d) for d in DIRS]
    assert got == [1, 1, 2]
    # (5·3 + 15·2 + 25k) / (5 + k) = 15 → 10k = 30 → k = 3
    assert frequency_from_mean(5, 45, 25, 15) == 3
    # a column compares element by element, and only with another list
    assert same([1, sympy.Rational(4, 2)], [1, 2]) and not same([1, 2], (1, 2))


def test_the_ops_refuse_what_has_no_single_answer():
    with pytest.raises(NoUniqueModeError):
        mode((1, 1, 2, 2))
    with pytest.raises(NotOneSolutionError):
        solve_for_x(2 * _x - (2 * _x + 1), 3)
    with pytest.raises(UnknownDirectionError):
        count_beyond((1, 2), 1, 1, "sideways")
    with pytest.raises(UnknownDirectionError):
        sd_effect("square")
    with pytest.raises(NoUniqueModeError):
        modal_class(["a", "b"], [4, 4])
    with pytest.raises(NotOneSolutionError):
        frequency_from_mean(5, 45, 15, 15)
