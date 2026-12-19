"""
``geo_series_in_t`` (2025 November P1 2.1): an infinite geometric series in t,
t shown, a term as a single power, the sum to infinity.

The generator's answers are never trusted: the offsets, t and n are read off the
printed card; t is found by trying every whole t in a box, Tₙ by multiplying out
term by term, and S∞ checked against a long partial sum — no formula. Every mark
is round-tripped through the verifier, and the F1 predicate is exercised both
ways. Numbers only.
"""

import random
import re

import pytest
import sympy

from content.problems.geo_series_in_t import _gen, geo_series_in_t
from content.scope.geo_series_in_t import geo_series_in_t_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.templates.sequences import template_geo_series_in_t

_SEEDS = range(200)
_ID = geo_series_in_t.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: geo_series_in_t}))


def _read(params):
    """The offsets, the t to show and n, off the card."""
    card = template_geo_series_in_t(params)
    # a bracketed (t ± u), or a bare t (u = 0); the bracket is matched first
    found = re.findall(r"\(t ([+-]) (\d+)\)|(?<![a-z])t(?![a-z])", card.display_math)
    offsets = [int(s + u) if s else 0 for s, u in found]
    assert len(offsets) == 3, card.display_math
    t = int(re.search(r"\$t = (-?\d+)\$", card.subparts[0].instruction).group(1))
    n = int(re.search(r"\$T_\{(\d+)\}\$", card.subparts[1].instruction).group(1))
    return offsets, t, n


def _solve(params):
    offsets, shown, n = _read(params)
    hits = []
    for t in range(-60, 61):
        a, b, c = (sympy.Integer(t + u) for u in offsets)
        if a != 0 and b != 0 and b / a == c / b:
            hits.append(t)
    assert hits == [shown], hits
    first = sympy.Integer(shown + offsets[0])
    r = (shown + offsets[1]) / first
    term = first
    for _ in range(n - 1):
        term *= r
    return r, term


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        assert _solve(p) == (p["r"], p["term"]), seed


def test_the_sum_to_infinity_is_where_the_partial_sums_go():
    eng = _eng()
    for seed in range(40):
        p = eng.instantiate(_ID, seed=seed).params
        first = p["t"] + p["u"][0]
        partial = sum(first * p["r"] ** i for i in range(300))
        assert abs(partial - p["s_inf"]) < sympy.Rational(1, 10**20), seed


def test_the_term_is_a_single_power_of_a_unit_fraction():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(_ID, seed=seed).params
        last = template_geo_series_in_t(p).subparts[1].memo_steps[-1]
        b, x = re.search(r"\\frac\{1\}\{(\d+)\}\\right\)\^\{(\d+)\}", last).groups()
        assert sympy.Rational(1, int(b)) ** int(x) == p["term"], seed


class _Picker(random.Random):
    """Feeds the source's numbers: q = 2, a = 2³, r < 0, t = −2, n = 25."""

    def randint(self, a, b):
        return {(2, 5): 2, (-10, 10): -2}[(a, b)]

    def choice(self, seq):
        if seq == (1, -1):
            return -1
        return 3 if 3 in seq and max(seq) < 10 else 25


def test_the_source_numbers_reproduce_its_answers():
    # 2025 November P1 Q2.1 (numbers only): (t + 10) + (t − 2) + (t + 4) + …,
    # t = −2; T₂₅ = (1/2)²¹; S∞ = 16/3
    p = _gen(_Picker())
    assert p["u"] == [10, -2, 4]
    assert (p["t"], p["n"]) == (-2, 25)
    assert (p["term"], p["s_inf"]) == (sympy.Rational(1, 2**21), sympy.Rational(16, 3))
    assert _solve(p) == (sympy.Rational(-1, 2), sympy.Rational(1, 2**21))


def test_both_signs_of_r_and_a_bare_t_are_drawn():
    eng = _eng()
    ps = [eng.instantiate(_ID, seed=s).params for s in range(600)]
    assert {p["r"] > 0 for p in ps} == {True, False}
    assert any(0 in p["u"] for p in ps)
    assert {p["q"] for p in ps} == {2, 3, 4, 5}


def _rate(inst, *answers):
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(a) for a in answers])
    )


def test_full_marks_round_trip():
    eng = _eng()
    for seed in range(40):
        inst = eng.instantiate(_ID, seed=seed)
        p = inst.params
        r = _rate(inst, p["r"], p["term"], p["s_inf"])
        assert r.marks_awarded == r.marks_possible == 3, seed


def test_the_term_as_a_negative_power_also_scores():
    inst = _eng().instantiate(_ID, seed=0)
    p = inst.params
    power = sympy.Pow(p["q"], -p["m"], evaluate=False)
    assert _rate(inst, p["r"], power, p["s_inf"]).marks_awarded == 3


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert geo_series_in_t_in_scope(inst) == [], seed


def _with(inst, **changes):
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **changes}}
    )


@pytest.mark.parametrize(
    "changes, why",
    [
        ({"u": [3, 5, 7], "t": 0}, "make the terms geometric"),
        ({"u": [1, 2, 4], "t": 0}, "no sum to infinity"),
        ({"u": [8, -4, 2], "t": 0, "n": 4}, "not b^x"),
    ],
)
def test_the_predicate_rejects_an_ill_posed_series(changes, why):
    inst = _eng().instantiate(_ID, seed=0)
    reasons = geo_series_in_t_in_scope(_with(inst, **changes))
    assert any(why in r for r in reasons), reasons


def test_the_predicate_catches_a_wrong_stored_answer():
    inst = _eng().instantiate(_ID, seed=0)
    reasons = geo_series_in_t_in_scope(_with(inst, s_inf=99))
    assert any("stored s_inf" in r for r in reasons), reasons


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_geo_series_in_t
