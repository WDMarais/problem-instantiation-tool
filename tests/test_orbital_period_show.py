"""
``orbital_period_show`` (Cambridge 0625 2026 May/June P42 11(b)). Numbers only.

The generator's answers are never trusted: the radius and speed are read off
the card, and the period found by walking the orbit, the circumference as a
many-sided polygon's perimeter over the speed, not by 2πr / v; the printed
target is checked against it. The speed is checked to be a real circular
orbit's, every mark round-tripped through the verifier, and the F1 predicate
exercised both ways.
"""

import math
from fractions import Fraction

import pytest
import sympy

from content.problems.orbital_period_show import answers, orbital_period_show
from content.scope.orbital_period_show import orbital_period_show_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    MistakeType,
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from problem_instantiation_tool.verifier import build_verifier_chain
from tests.physics_card import numbers, sf
from worksheets.cards import MemoLine
from worksheets.conventions import CAMBRIDGE
from worksheets.templates.physics import template_orbital_period_show

_SEEDS = range(300)
_ID = orbital_period_show.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: orbital_period_show}))


def _card(seed):
    inst = _eng().instantiate(_ID, seed=seed)
    return inst, template_orbital_period_show(inst.params, conv=CAMBRIDGE)


def _printed(card):
    r, v, target = numbers(card.instruction)
    return r, v, target


def _solve(r, v, sides=200_000):
    """Hours and years: a 2n-gon's perimeter about the circle, as n grows."""
    perimeter = 2 * sides * float(r) * math.sin(math.pi / sides)
    hours = perimeter / float(v)
    return hours, hours / 24 / 365


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        r, v, target = _printed(card)
        hours, years = _solve(r, v)
        assert float(inst.params["hours"]) == pytest.approx(hours, rel=1e-9), seed
        assert float(inst.params["years"]) == pytest.approx(years, rel=1e-9), seed
        assert target == sf(Fraction(years), 3), seed


def test_every_speed_is_a_circular_orbits():
    gm = 1.32712440018e20
    for seed in _SEEDS:
        _, card = _card(seed)
        r, v, _ = _printed(card)
        assert v == sf(Fraction(math.sqrt(gm / (float(r) * 1000)) * 3.6), 3), seed


def test_the_source_numbers_reproduce_its_answers():
    # 0625/42 11(b): 7.78 × 10⁸ km, 4.70 × 10⁴ km/h → 104 000 h, 11.87 years,
    # shown as 11.9
    hours, years = _solve(778_000_000, 47_000)
    assert sf(Fraction(hours), 3) == 104_000
    assert sf(Fraction(years), 4) == Fraction(1187, 100)
    got = answers(778_000_000, sympy.Integer(47_000))
    assert got["years_shown"] == Fraction(119, 10)


def _rate(*typed):
    params = {"r": 778_000_000, "v": sympy.Integer(47_000)}
    params |= answers(778_000_000, sympy.Integer(47_000))
    chain = build_verifier_chain(orbital_period_show.verifier_spec, params)
    return chain.rate(SolutionAttempt(steps=[SubmittedStep(x) for x in typed]))


@pytest.mark.parametrize(
    ("typed", "marks"),
    [
        (("104000", "11.87"), 2),
        (("104004", "11.873"), 2),
        (("104000", "11.9"), 1),  # the target copied back earns nothing
        (("100000", "11.42"), 1),  # 100 000 / 8760, carried
        (("104000", "11.88"), 1),
    ],
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    assert _rate(*typed).marks_awarded == marks


def test_the_years_are_carried_forward():
    assert _rate("100000", "11.42").steps[1].mistake_type is MistakeType.ca_correct


def test_the_memo_ticks_add_up_to_the_marks():
    _, card = _card(1)
    lines = [x for x in card.worked_steps if isinstance(x, MemoLine)]
    assert sum(x.engine for x in lines) == 2
    assert sum(x.hand for x in lines) == 1


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        assert orbital_period_show_in_scope(_eng().instantiate(_ID, seed=seed)) == []


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"r": 49_900_000}, "radius"),
        ({"r": 4_510_000_000}, "radius"),
        ({"r": 778_100_000}, "three figures"),
        ({"v": sympy.Integer(48_000)}, "speed"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(
        _ID,
        params={"setting": "planet", "r": 778_000_000, "v": sympy.Integer(47_000)}
        | answers(778_000_000, sympy.Integer(47_000)),
    )
    assert orbital_period_show_in_scope(inst) == []
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in orbital_period_show_in_scope(bad))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_orbital_period_show
