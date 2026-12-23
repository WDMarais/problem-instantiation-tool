"""
``pressure_on_area`` (practice on Cambridge 0625 2026 May/June P42 4(b)(iii)).
Numbers only.

The generator's answer is never trusted: the force, the area and the area's unit
are read off the card, and the pressure found per unit of the given area, then
scaled to a square metre. Every setting is drawn and checked; the source's numbers
still give the mark scheme's answer; the paper's family keeps the source's setting
only; and the F1 predicate is exercised both ways."""

import re
from collections import Counter
from fractions import Fraction

import pytest

from content.problems.pressure_area_cm2 import pressure_area_cm2
from content.problems.pressure_on_area import SETTINGS, pressure_on_area
from content.scope.pressure_on_area import pressure_on_area_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from tests.physics_card import last_number, numbers, sf
from worksheets.cards import MemoLine
from worksheets.conventions import CAMBRIDGE
from worksheets.templates.physics import template_pressure_on_area

_SEEDS = range(400)
_ID = pressure_on_area.id

# how many of each unit make a metre, read independently of the generator
_PER_METRE = {"mm": 1000, "cm": 100, "m": 1}


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {_ID: pressure_on_area, pressure_area_cm2.id: pressure_area_cm2}
        )
    )


def _card(seed):
    inst = _eng().instantiate(_ID, seed=seed)
    return inst, template_pressure_on_area(inst.params, conv=CAMBRIDGE)


def _printed(card):
    """The force, the area, and the length unit the area is squared in."""
    force, area = numbers(card.instruction)
    (unit,) = re.findall(r"\b(mm|cm|m)²", card.instruction)
    return force, area, unit


def _solve(force, area, unit):
    """The force on one square unit, times the square units in a square metre."""
    return force / area * _PER_METRE[unit] ** 2


def test_every_setting_is_drawn_about_equally():
    seen = Counter(_eng().instantiate(_ID, seed=s).params["setting"] for s in _SEEDS)
    assert set(seen) == {s.name for s in SETTINGS}
    assert min(seen.values()) > len(_SEEDS) / len(SETTINGS) / 2, seen


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        assert inst.params["pressure"] == _solve(*_printed(card)), seed


def test_the_memo_ends_with_the_rounded_answer():
    for seed in _SEEDS:
        _, card = _card(seed)
        want = sf(_solve(*_printed(card)), 2)
        assert last_number(card.worked_steps[-1]) == want, seed


def test_the_memo_converts_only_an_area_not_in_square_metres():
    for seed in _SEEDS:
        _, card = _card(seed)
        unit = _printed(card)[2]
        assert (len(card.worked_steps) == 3) == (unit != "m"), seed


def test_the_source_numbers_reproduce_its_answers():
    # 0625/42 4(b)(iii): 530 N on 380 cm² → 1.4 × 10⁴ Pa
    assert sf(_solve(530, 380, "cm"), 2) == 14_000


def test_the_papers_family_keeps_the_source_setting():
    eng = _eng()
    for seed in _SEEDS:
        params = eng.instantiate(pressure_area_cm2.id, seed=seed).params
        assert params["setting"] == "shoes", seed


@pytest.mark.parametrize(
    ("typed", "marks"),
    [("1.2e9", 2), ("1230000000", 2), ("1.15e9", 2), ("1.1e9", 0), ("1.2e8", 0)],
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    # a drawing pin: 32 N on 0.026 mm² → 1.23… × 10⁹ Pa
    area_m2 = Fraction(26, 10**9)
    inst = _eng().instantiate(
        _ID,
        params={
            "setting": "drawing pin",
            "area": Fraction(26, 1000),
            "weight": 32,
            "area_m2": area_m2,
            "pressure": 32 / area_m2,
        },
    )
    rating = inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(typed)]))
    assert rating.marks_awarded == marks


def test_the_memo_ticks_add_up_to_the_marks():
    for seed in _SEEDS:
        _, card = _card(seed)
        lines = [x for x in card.worked_steps if isinstance(x, MemoLine)]
        assert sum(x.engine for x in lines) == 2, seed
        assert sum(x.hand for x in lines) == 0, seed


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        assert pressure_on_area_in_scope(eng.instantiate(_ID, seed=seed)) == [], seed


def _with(change):
    inst = _eng().instantiate(_ID, seed=1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


@pytest.mark.parametrize(
    "change",
    [
        {"setting": "shoes", "area": 149, "weight": 500},
        {"setting": "shoes", "area": 300, "weight": 901},
        {"setting": "skis", "area": Fraction(41, 100), "weight": 700},
        {"setting": "skis", "area": Fraction(3, 10), "weight": 705},
        {"setting": "car tyres", "area": 590, "weight": 9000},
        {"setting": "elephant", "area": Fraction(1, 2), "weight": 61_000},
        {"setting": "drawing pin", "area": Fraction(51, 1000), "weight": 20},
        {"setting": "drawing pin", "area": Fraction(3, 100), "weight": 51},
        {"setting": "drawing pin", "area": Fraction(255, 10_000), "weight": 20},
        {"setting": "comet", "area": 1, "weight": 1},
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change):
    assert pressure_on_area_in_scope(_with(change))


@pytest.mark.parametrize(
    "change",
    [
        {"setting": "shoes", "area": 600, "weight": 300},
        {"setting": "skis", "area": Fraction(1, 4), "weight": 1000},
        {"setting": "elephant", "area": Fraction(3, 5), "weight": 30_000},
        {"setting": "drawing pin", "area": Fraction(1, 100), "weight": 50},
        {"setting": "car tyres", "area": 600, "weight": 20_000},
    ],
)
def test_the_predicate_accepts_the_grids_ends(change):
    assert pressure_on_area_in_scope(_with(change)) == []


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_pressure_on_area
