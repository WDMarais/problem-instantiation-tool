"""
The geometric-sequence family on the problem model: each of its six problems has
a model whose givens are what its card prints and whose one ask names ops in
``content.steps.sequences``.

The model's answers are checked against an independent solve that only walks the
sequence term by term from what is printed, against the verifier's canonicals,
and by replaying the ops. Numbers only.
"""

import pytest
import sympy

from content.problems import geometric_sequence as fam
from content.steps.sequences import NotAPowerError, geo_mean, ratio_from_power
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import check, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry

_SEEDS = range(300)
_PAIRS = [
    (fam.nth_term_formula, fam.nth_term_model),
    (fam.find_term, fam.find_term_model),
    (fam.find_n, fam.find_n_model),
    (fam.find_missing, fam.find_missing_model),
    (fam.next_terms, fam.next_terms_model),
    (fam.from_two_terms, fam.from_two_terms_model),
]
_PROBLEMS = [p for p, _ in _PAIRS]
_MODELS = {p.id: model for p, model in _PAIRS}
n = sympy.Symbol("n")


def _eng():
    return Engine(registry=InMemoryRegistry({p.id: p for p in _PROBLEMS}))


def _models(problem):
    eng = _eng()
    for seed in _SEEDS:
        yield seed, _MODELS[problem.id](eng.instantiate(problem.id, seed=seed).params)


def _walk(t1, r, upto):
    """T₁ … T_upto, multiplying by r one term at a time."""
    terms = [sympy.Rational(t1)]
    while len(terms) < upto:
        terms.append(terms[-1] * r)
    return terms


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
        m = _MODELS[problem.id](inst.params)
        got = list(m.answers().values())
        assert len(got) == len(inst.verifier.canonicals), seed
        for value, canonical in zip(got, inst.verifier.canonicals):
            assert sympy.simplify(sympy.sympify(value) - canonical) == 0, seed


def test_terms_and_general_term_match_a_walk():
    for problem in (fam.nth_term_formula, fam.find_term, fam.find_n):
        for seed, m in _models(problem):
            t1, t2, _ = m.givens["terms"]
            walk = _walk(t1, sympy.Rational(t2) / t1, 12)
            ans = m.answers()
            if "T_n" in ans:
                assert all(ans["T_n"].subs(n, k) == walk[k - 1] for k in (1, 4, 9))
            if "T_k" in ans:
                assert ans["T_k"] == walk[m.givens["k"] - 1], seed
            if "n_value" in ans:
                assert walk.index(m.givens["value"]) + 1 == ans["n_value"], seed


def test_the_missing_and_next_terms_continue_the_pattern():
    for seed, m in _models(fam.find_missing):
        before, after, x = m.givens["before"], m.givens["after"], m.answers()["x"]
        assert x > 0 and sympy.Rational(x, before) == sympy.Rational(after, x), seed
    for seed, m in _models(fam.next_terms):
        shown = list(m.givens["terms"])
        ans = m.answers()
        walk = _walk(shown[0], sympy.Rational(shown[1], shown[0]), len(shown) + 2)
        assert walk[-2:] == [ans["next_1"], ans["next_2"]], seed


def test_a_and_r_reproduce_both_printed_terms():
    for seed, m in _models(fam.from_two_terms):
        g, ans = m.givens, m.answers()
        walk = _walk(ans["a"], ans["r"], g["q"])
        assert (walk[g["p"] - 1], walk[g["q"] - 1]) == (g["t_p"], g["t_q"]), seed


def test_a_slip_in_r_is_followed_through_to_a():
    # numbers only: the root taken as the reciprocal of r; a divided back out
    # honestly with that r earns follow-through
    m = next(m for _, m in _models(fam.from_two_terms) if m.givens["p"] >= 2)
    g, r = m.givens, m.answers()["r"]
    wrong = sympy.Rational(1, r)
    typed = {"r": wrong, "a": sympy.Rational(g["t_p"]) / wrong ** (g["p"] - 1)}
    status = {v.name: v.status for v in check(m, fam.OPS, typed) if v.name in typed}
    assert status == {"r": "wrong", "a": "follow_through"}


def test_the_new_ops_refuse_what_they_cannot_do():
    with pytest.raises(NotAPowerError):
        geo_mean(2, 3)
    with pytest.raises(NotAPowerError):
        geo_mean(-2, 8)
    with pytest.raises(NotAPowerError):
        ratio_from_power(-4, 1, 3)
    with pytest.raises(NotAPowerError):
        ratio_from_power(5, 1, 3)
    assert ratio_from_power(-27, 2, 5) == -3
    assert ratio_from_power(sympy.Rational(1, 4), 1, 3) == sympy.Rational(1, 2)
