"""
The quadratic-sequence family on the problem model: each of its six problems has
a model whose givens are what its card prints and whose one ask names ops in
``content.steps.sequences``.

The answers are checked against an independent solve that only extends the
printed terms by their differences (no formula for Tₙ), against the verifier's
canonicals, and by replaying the ops. Numbers only.
"""

import pytest
import sympy

from content.problems import quadratic_sequence as fam
from content.steps.sequences import (
    NotATermError,
    NotQuadraticError,
    quad_which_term,
    second_difference,
    shift_window,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import check, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry

_SEEDS = range(300)
_PAIRS = [
    (fam.nth_term_formula, fam.nth_term_model),
    (fam.find_term, fam.find_term_model),
    (fam.find_n, fam.find_n_model),
    (fam.consecutive_diff, fam.consecutive_diff_model),
    (fam.shift_negative, fam.shift_negative_model),
    (fam.next_terms, fam.next_terms_model),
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


def _extend(terms, upto):
    """T₁ … T_upto from the printed terms: each new first difference is the last
    plus the (constant) second difference."""
    terms = list(terms)
    s = (terms[2] - terms[1]) - (terms[1] - terms[0])
    step = terms[-1] - terms[-2]
    while len(terms) < upto:
        step += s
        terms.append(terms[-1] + step)
    return terms


@pytest.mark.parametrize("problem", _PROBLEMS, ids=lambda p: p.id)
def test_replaying_the_ops_gives_every_stored_result(problem):
    for seed, m in _models(problem):
        got = replay(m, fam.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


@pytest.mark.parametrize(
    "problem", [p for p in _PROBLEMS if p is not fam.shift_negative], ids=lambda p: p.id
)
def test_the_answers_are_what_the_verifier_grades(problem):
    eng = _eng()
    for seed in range(40):
        inst = eng.instantiate(problem.id, seed=seed)
        got = list(_MODELS[problem.id](inst.params).answers().values())
        assert len(got) == len(inst.verifier.canonicals), seed
        for value, canonical in zip(got, inst.verifier.canonicals):
            assert sympy.simplify(sympy.sympify(value) - canonical) == 0, seed


def test_shift_negative_answers_are_the_stored_graded_values():
    eng = _eng()
    for seed in range(40):
        p = eng.instantiate(fam.shift_negative.id, seed=seed).params
        ans = fam.shift_negative_model(p).answers()
        assert ans["boundary_values"] == p["boundary_values"], seed
        assert ans["solution_set"] == p["solution_set"], seed


def test_general_term_and_terms_match_extending_the_pattern():
    for problem in (fam.nth_term_formula, fam.find_term, fam.find_n):
        for seed, m in _models(problem):
            walk = _extend(m.givens["terms"], 40)
            got = m.results()
            assert all(got["T_n"].subs(n, k) == walk[k - 1] for k in (1, 5, 13)), seed
            if "T_k" in got:
                assert got["T_k"] == walk[m.givens["k"] - 1], seed
            if "n_value" in got:
                assert walk.index(m.givens["value"]) + 1 == got["n_value"], seed


def test_the_next_two_terms_extend_the_pattern():
    for seed, m in _models(fam.next_terms):
        ans = m.answers()
        assert _extend(m.givens["terms"], 6)[4:] == [ans["next_1"], ans["next_2"]]


def test_the_larger_term_is_the_first_pair_d_apart():
    for seed, m in _models(fam.consecutive_diff):
        walk = _extend(m.givens["terms"], 60)
        k = next(i for i in range(59) if walk[i + 1] - walk[i] == m.givens["D"])
        ans = m.answers()
        assert (ans["n_index"], ans["larger_term"]) == (k + 1, walk[k + 1]), seed


def test_the_m_range_makes_only_the_inside_terms_negative():
    for seed, m in _models(fam.shift_negative):
        terms = [m.givens["T_n"].subs(n, k) for k in range(1, m.givens["last"] + 4)]
        window = m.answers()["solution_set"]
        for shift in range(int(window.start) - 3, int(window.end) + 3):
            negative = [k + 1 for k, t in enumerate(terms) if t + shift < 0]
            inside = list(range(2, m.givens["last"]))
            assert (negative == inside) == (shift in window), (seed, shift)


def test_a_slip_in_b_is_followed_through_to_c_and_the_term():
    # numbers only: 3a + b = T₂ − T₁ solved as b = (T₂ − T₁) + 3a; c and Tₖ
    # worked honestly from that b earn follow-through
    _, m = next(_models(fam.find_term))
    got = m.results()
    a, f1, t1, k = got["a"], got["f1"], m.givens["t1"], m.givens["k"]
    b = f1 + 3 * a
    c = t1 - a - b
    typed = {"b": b, "c": c, "T_k": a * k**2 + b * k + c}
    status = {v.name: v.status for v in check(m, fam.OPS, typed) if v.name in typed}
    assert status == {"b": "wrong", "c": "follow_through", "T_k": "follow_through"}


def test_the_new_ops_refuse_what_they_cannot_do():
    with pytest.raises(NotQuadraticError):
        second_difference([1, 2, 3, 4])
    with pytest.raises(NotQuadraticError):
        second_difference([1, 2, 4, 9])
    with pytest.raises(NotATermError):
        quad_which_term(n**2, 5)
    with pytest.raises(NotATermError):
        shift_window(3, 5)
