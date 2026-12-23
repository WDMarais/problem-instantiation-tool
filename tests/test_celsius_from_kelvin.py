"""
``celsius_from_kelvin`` (practice on Cambridge 0625 2026 May/June P42 2(b)(ii)).
Numbers only.

The generator's answer is never trusted: the kelvin temperature is read off the
card and converted through the fixed points (ice 273 K = 0 °C, steam 373 K =
100 °C) by linear interpolation. Every setting is drawn and checked; the source's
numbers still give the mark scheme's answer; the paper's family keeps the
source's setting only; and the F1 predicate is exercised both ways."""

from collections import Counter
from fractions import Fraction

import pytest

from content.problems.celsius_from_kelvin import SETTINGS, celsius_from_kelvin
from content.problems.kelvin_to_celsius import kelvin_to_celsius
from content.scope.celsius_from_kelvin import celsius_from_kelvin_in_scope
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
from worksheets.templates.physics import template_celsius_from_kelvin

_SEEDS = range(400)
_ID = celsius_from_kelvin.id


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {_ID: celsius_from_kelvin, kelvin_to_celsius.id: kelvin_to_celsius}
        )
    )


def _card(seed):
    inst = _eng().instantiate(_ID, seed=seed)
    return inst, template_celsius_from_kelvin(inst.params, conv=CAMBRIDGE)


def _solve(kelvin):
    return Fraction(kelvin - 273, 373 - 273) * 100


def test_every_setting_is_drawn_about_equally():
    eng = _eng()
    seen = Counter(eng.instantiate(_ID, seed=s).params["setting"] for s in _SEEDS)
    assert set(seen) == {s.name for s in SETTINGS}
    assert min(seen.values()) > len(_SEEDS) / len(SETTINGS) / 2, seen


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        (kelvin,) = numbers(card.instruction)
        assert inst.params["celsius"] == _solve(kelvin), seed
        assert last_number(card.worked_steps[-1]) == _solve(kelvin), seed


def test_the_source_numbers_reproduce_its_answers():
    # 0625/42 2(b)(ii): 228 K → −45 °C
    assert _solve(228) == -45


def test_the_papers_family_keeps_the_source_setting():
    eng = _eng()
    for seed in _SEEDS:
        params = eng.instantiate(kelvin_to_celsius.id, seed=seed).params
        assert params["setting"] == "balloon", seed


@pytest.mark.parametrize(("typed", "marks"), [("-196", 1), ("196", 0), ("-195", 0)])
def test_marks_round_trip_through_the_verifier(typed, marks):
    # liquid nitrogen at its boiling point: 77 K → −196 °C
    inst = _eng().instantiate(
        _ID, params={"setting": "liquid nitrogen", "kelvin": 77, "celsius": -196}
    )
    rating = inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(typed)]))
    assert rating.marks_awarded == marks


def test_the_memo_ticks_add_up_to_the_mark():
    for seed in _SEEDS:
        _, card = _card(seed)
        lines = [x for x in card.worked_steps if isinstance(x, MemoLine)]
        assert sum(x.engine for x in lines) == 1, seed


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        assert celsius_from_kelvin_in_scope(eng.instantiate(_ID, seed=seed)) == []


def _with(change):
    inst = _eng().instantiate(_ID, seed=1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


@pytest.mark.parametrize(
    "change",
    [
        {"setting": "balloon", "kelvin": 179},
        {"setting": "freezer", "kelvin": 264},
        {"setting": "oven", "kelvin": 392},
        {"setting": "liquid nitrogen", "kelvin": 78},
        {"setting": "liquid nitrogen", "kelvin": 62},
        {"setting": "Mars", "kelvin": 291},
        {"setting": "Mars", "kelvin": Fraction(401, 2)},
        {"setting": "Venus", "kelvin": 737},
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change):
    assert celsius_from_kelvin_in_scope(_with(change))


@pytest.mark.parametrize(
    "change",
    [
        {"setting": "freezer", "kelvin": 248},
        {"setting": "oven", "kelvin": 523},
        {"setting": "liquid nitrogen", "kelvin": 63},
        {"setting": "Mars", "kelvin": 150},
    ],
)
def test_the_predicate_accepts_the_ranges_ends(change):
    assert celsius_from_kelvin_in_scope(_with(change)) == []


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_celsius_from_kelvin
