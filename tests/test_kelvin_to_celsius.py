"""
``kelvin_to_celsius`` (Cambridge 0625 2026 May/June P42 2(b)(ii)). Numbers only.

The generator's answer is never trusted: the kelvin temperature is read off the
card and converted through the fixed points (ice 273 K = 0 °C, steam
373 K = 100 °C) by linear interpolation. The mark is round-tripped through the
verifier, and the F1 predicate exercised both ways.
"""

from fractions import Fraction

import pytest

from content.problems.kelvin_to_celsius import kelvin_to_celsius
from content.scope.kelvin_to_celsius import kelvin_to_celsius_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from tests.physics_card import last_number, numbers
from worksheets.cards import MemoLine
from worksheets.conventions import CAMBRIDGE
from worksheets.templates.physics import template_kelvin_to_celsius

_SEEDS = range(200)
_ID = kelvin_to_celsius.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: kelvin_to_celsius}))


def _solve(kelvin):
    return Fraction(kelvin - 273, 373 - 273) * 100


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst = _eng().instantiate(_ID, seed=seed)
        card = template_kelvin_to_celsius(inst.params, conv=CAMBRIDGE)
        (kelvin,) = numbers(card.instruction)
        assert inst.params["celsius"] == _solve(kelvin), seed
        assert last_number(card.worked_steps[-1]) == _solve(kelvin), seed


def test_the_source_numbers_reproduce_its_answers():
    # 0625/42 2(b)(ii): 228 K → −45 °C
    assert _solve(228) == -45


@pytest.mark.parametrize(("typed", "marks"), [("-45", 1), ("45", 0), ("501", 0)])
def test_marks_round_trip_through_the_verifier(typed, marks):
    inst = _eng().instantiate(
        _ID, params={"setting": "balloon", "kelvin": 228, "celsius": -45}
    )
    rating = inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(typed)]))
    assert rating.marks_awarded == marks


def test_the_memo_ticks_add_up_to_the_marks():
    inst = _eng().instantiate(_ID, seed=1)
    card = template_kelvin_to_celsius(inst.params, conv=CAMBRIDGE)
    lines = [x for x in card.worked_steps if isinstance(x, MemoLine)]
    assert sum(x.engine for x in lines) == 1


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        assert kelvin_to_celsius_in_scope(_eng().instantiate(_ID, seed=seed)) == []


@pytest.mark.parametrize("kelvin", [179, 331, 250.5])
def test_the_predicate_rejects_out_of_scope_draws(kelvin):
    inst = _eng().instantiate(_ID, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, "kelvin": kelvin}}
    )
    assert kelvin_to_celsius_in_scope(bad)


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_kelvin_to_celsius
