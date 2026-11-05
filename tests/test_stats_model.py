"""
The one-variable data families on the problem model: mean_stddev,
premium_increase_analysis, stats_one_var and box_whisker_in_x each have a model
whose givens are what the card prints and whose moves name ops in
``content.steps.stats``.

The answers are checked against independent computations (Python's statistics
module for x̄ and σ, a fresh count, the quartiles by position, the IQR equation
solved by substitution), against the graded params, and by replaying the ops.
Numbers only.
"""

import statistics as pystats
from fractions import Fraction

import pytest
import sympy

from content.problems import (
    box_whisker_in_x,
    mean_stddev,
    premium_increase_analysis,
    statistics_one_var,
)
from content.steps.stats import (
    NotOneSolutionError,
    NoUniqueModeError,
    count_within,
    lower_half,
    median,
    mode,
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
}
_SEEDS = range(200)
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
    spec = _PROBLEMS[mod].verifier_spec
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


def test_the_ops_refuse_what_has_no_single_answer():
    with pytest.raises(NoUniqueModeError):
        mode((1, 1, 2, 2))
    with pytest.raises(NotOneSolutionError):
        solve_for_x(2 * _x - (2 * _x + 1), 3)
