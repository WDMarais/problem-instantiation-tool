"""
``arith_sigma_lower_limit`` (2025 November P1 2.2): an arithmetic Σ with an
unknown lower limit; a difference of two terms, then k.

The generator's answers are never trusted: α, β, N, S, i and j are read off the
printed card, k is found by adding terms down from N one at a time until the total
is reached, and the difference by listing the series' terms from k — no Sₙ
formula, no quadratic. Every mark is round-tripped through the verifier, and the
F1 predicate is exercised both ways. Numbers only.
"""

import random
import re

import pytest
import sympy

from content.problems.arith_sigma_lower_limit import (
    K,
    _gen,
    arith_sigma_lower_limit,
)
from content.scope.arith_sigma_lower_limit import arith_sigma_lower_limit_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.templates.sequences import template_arith_sigma_lower_limit

_SEEDS = range(200)
_ID = arith_sigma_lower_limit.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: arith_sigma_lower_limit}))


def _read(params):
    card = template_arith_sigma_lower_limit(params)
    m = re.fullmatch(
        r"\\sum_\{p=k\}\^\{(\d+)\} \((\d+)p ([+-]) (\d+)\) = ([\d\\,]+)",
        card.display_math,
    )
    upper, alpha, sign, beta, total = m.groups()
    beta = int(sign + beta)
    total = int(total.replace(r"\,", ""))
    i, j = (int(v) for v in re.findall(r"T_\{(\d+)\}", card.subparts[0].instruction))
    return int(upper), int(alpha), beta, total, i, j


def _solve(params):
    upper, alpha, beta, total, i, j = _read(params)
    hits, running = [], 0
    for low in range(upper, upper - 5000, -1):
        running += alpha * low + beta
        if running == total:
            hits.append(low)
    (k,) = hits
    terms = [alpha * p + beta for p in range(k, upper + 1)]
    return terms[j - 1] - terms[i - 1], upper + 1 - K, terms[-1], k


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        assert _solve(p) == (p["diff"], p["n_terms"], p["last"], p["k"]), seed


def test_the_rejected_root_is_the_other_root_and_not_whole():
    eng = _eng()
    for seed in range(40):
        p = eng.instantiate(_ID, seed=seed).params
        last = template_arith_sigma_lower_limit(p).subparts[1].memo_steps[-1]
        assert sympy.latex(p["other"]) in last, seed
        assert not p["other"].is_integer, seed
        # Sₙ with n = N + 1 − k still gives S at the other root
        n = p["upper"] + 1 - p["other"]
        assert n * (p["alpha"] * p["other"] + p["beta"] + p["last"]) / 2 == p["S"]


class _Picker(random.Random):
    """Feeds the source's numbers: α = 4, β = −1, N = 117, i = 6, j = 14, k = 21."""

    def randint(self, a, b):
        return {(3, 9): 4, (-9, 9): -1, (30, 150): 117, (1, 10): 6, (1, 12): 8}.get(
            (a, b), 21
        )


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P1 Q2.2 (numbers only): Σ_{p=k}^{117} (4p − 1) = 26 675;
    # T₁₄ − T₆ = 32; k = 21, −39/2 rejected
    p = _gen(_Picker())
    assert p["S"] == 26675
    assert (p["diff"], p["last"], p["k"]) == (32, 467, 21)
    assert p["other"] == sympy.Rational(-39, 2)
    assert _solve(p) == (32, 118 - K, 467, 21)


def test_every_slope_and_both_signs_of_beta_are_drawn():
    eng = _eng()
    ps = [eng.instantiate(_ID, seed=s).params for s in range(600)]
    assert {p["alpha"] for p in ps} == set(range(3, 10))
    assert {p["beta"] > 0 for p in ps} == {True, False}


def _rate(inst, *answers):
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    )


def test_full_marks_round_trip():
    eng = _eng()
    for seed in range(40):
        inst = eng.instantiate(_ID, seed=seed)
        p = inst.params
        r = _rate(inst, p["diff"], p["n_terms"], p["last"], p["k"])
        assert r.marks_awarded == r.marks_possible == 5, seed


def test_counting_the_terms_one_short_loses_that_mark():
    inst = _eng().instantiate(_ID, seed=0)
    p = inst.params
    r = _rate(inst, p["diff"], p["upper"] - K, p["last"], p["k"])
    assert r.marks_awarded == 4


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert arith_sigma_lower_limit_in_scope(inst) == [], seed


def _with(inst, **changes):
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **changes}}
    )


@pytest.mark.parametrize(
    "changes, why",
    [
        # Σ_{p=k}^{10} (2p − 3): k = 3 and k = 1 both give 80
        ({"alpha": 2, "beta": -3, "upper": 10, "S": 80, "i": 1, "j": 2}, "not one"),
        ({"alpha": 4, "beta": -1, "upper": 117, "S": 26675, "i": 1, "j": 98}, "no T_"),
    ],
)
def test_the_predicate_rejects_an_ill_posed_sum(changes, why):
    inst = _eng().instantiate(_ID, seed=0)
    reasons = arith_sigma_lower_limit_in_scope(_with(inst, **changes))
    assert any(why in r for r in reasons), reasons


def test_the_predicate_catches_a_wrong_stored_answer():
    inst = _eng().instantiate(_ID, seed=0)
    reasons = arith_sigma_lower_limit_in_scope(_with(inst, k=inst.params["k"] + 1))
    assert any("stored k" in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_arith_sigma_lower_limit
