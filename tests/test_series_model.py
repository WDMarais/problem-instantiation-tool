"""
The series family on the problem model: arith_series_sum, geo_series_finite,
geo_series_infinite, arith_series_find_n and arith_series_sigma each have a model
whose givens are what the card prints and whose one ask names ops in
``content.steps.sequences``.

The answers are checked against an independent solve that adds the printed
series' terms one at a time (and, for S∞, against the partial sums closing in on
it), against the verifier's canonicals, and by replaying the ops. Numbers only.
"""

import pytest
import sympy

from content.problems import series as fam
from content.steps.sequences import (
    NotATermError,
    NotConvergentError,
    geo_inf,
    terms_for_sum,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import check, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry

_SEEDS = range(300)
_PAIRS = [
    (fam.arithmetic_series_sum, fam.arith_sum_model),
    (fam.geometric_series_finite, fam.geo_finite_model),
    (fam.geometric_series_infinite, fam.geo_infinite_model),
    (fam.find_n_from_sum, fam.find_n_model),
    (fam.sigma_evaluate, fam.sigma_model),
]
_PROBLEMS = [p for p, _ in _PAIRS]
_MODELS = {p.id: model for p, model in _PAIRS}


def _eng():
    return Engine(registry=InMemoryRegistry({p.id: p for p in _PROBLEMS}))


def _models(problem):
    eng = _eng()
    for seed in _SEEDS:
        yield seed, _MODELS[problem.id](eng.instantiate(problem.id, seed=seed).params)


def _partial_sums(terms, upto):
    """S₁ … S_upto of the series whose first terms are printed, continuing the
    pattern of the first two steps (a common difference or a common ratio)."""
    t1, t2, t3 = (sympy.Rational(t) for t in terms)
    step = (lambda t: t + (t2 - t1)) if t3 - t2 == t2 - t1 else (lambda t: t * t2 / t1)
    sums, term, total = [], t1, 0
    while len(sums) < upto:
        total += term
        sums.append(total)
        term = step(term)
    return sums


@pytest.mark.parametrize("problem", _PROBLEMS, ids=lambda p: p.id)
def test_replaying_the_ops_gives_every_stored_result(problem):
    for seed, m in _models(problem):
        got = replay(m, fam.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


@pytest.mark.parametrize("problem", _PROBLEMS, ids=lambda p: p.id)
def test_the_answers_are_what_the_verifier_grades(problem):
    eng = _eng()
    for seed in range(40):
        inst = eng.instantiate(problem.id, seed=seed)
        (value,) = _MODELS[problem.id](inst.params).answers().values()
        (canonical,) = inst.verifier.canonicals
        assert sympy.simplify(sympy.sympify(value) - canonical) == 0, seed


def test_finite_sums_match_adding_the_terms():
    for problem in (fam.arithmetic_series_sum, fam.geometric_series_finite):
        for seed, m in _models(problem):
            k = m.givens["k"]
            assert _partial_sums(m.givens["terms"], k)[-1] == m.answers()["S_k"], seed


def test_the_partial_sums_close_in_on_s_infinity():
    for seed, m in _models(fam.geometric_series_infinite):
        s_inf = m.answers()["S_inf"]
        gaps = [abs(s - s_inf) for s in _partial_sums(m.givens["terms"], 200)]
        assert gaps[-1] < sympy.Rational(1, 10**6) and gaps[-1] < gaps[0], seed


def test_n_is_where_the_running_total_reaches_the_sum():
    for seed, m in _models(fam.find_n_from_sum):
        sums = _partial_sums(m.givens["terms"], 40)
        assert sums.index(m.givens["total"]) + 1 == m.answers()["n_value"], seed


def test_the_sigma_matches_adding_its_terms():
    for seed, m in _models(fam.sigma_evaluate):
        g = m.givens
        total = sum(g["p"] * i + g["q"] for i in range(1, g["k"] + 1))
        assert total == m.answers()["value"], seed


def test_a_slip_in_r_is_followed_through_to_s_infinity():
    # numbers only: the sign of r dropped; S∞ worked honestly from it earns
    # follow-through
    _, m = next(_models(fam.geometric_series_infinite))
    wrong = -m.ask("sum_to_infinity").result("r")
    typed = {"r": wrong, "S_inf": m.givens["a"] / (1 - wrong)}
    status = {v.name: v.status for v in check(m, fam.OPS, typed) if v.name in typed}
    assert status == {"r": "wrong", "S_inf": "follow_through"}


def test_the_new_ops_refuse_what_they_cannot_do():
    with pytest.raises(NotConvergentError):
        geo_inf(3, -1)
    with pytest.raises(NotATermError):
        terms_for_sum(1, 1, 7)  # 1 + 2 + 3 = 6, 1 + 2 + 3 + 4 = 10
    assert terms_for_sum(1, 1, 10) == 4
