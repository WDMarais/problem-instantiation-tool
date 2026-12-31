"""
``pressure_area_cm2`` (Cambridge 0625 2026 May/June P42 4(b)(iii)). Numbers only.

The generator's answer is never trusted: the weight and area are read off the card,
and the pressure found per square centimetre, then scaled to a square metre. The
memo's rounded answer is checked, every mark round-tripped through the verifier, and
the F1 predicate exercised both ways."""

from fractions import Fraction

import pytest

from content.problems.pressure_area_cm2 import pressure_area_cm2
from content.scope.pressure_area_cm2 import pressure_area_cm2_in_scope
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
from worksheets.templates.physics import template_pressure_area_cm2

_SEEDS = range(300)
_ID = pressure_area_cm2.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: pressure_area_cm2}))


def _card(seed):
    inst = _eng().instantiate(_ID, seed=seed)
    return inst, template_pressure_area_cm2(inst.params, conv=CAMBRIDGE)


def _printed(card):
    weight, area = numbers(card.instruction)
    return weight, area


def _solve(weight, area):
    """The force on each square metre: a square metre is 100 × 100 cm², so the
    force per cm² times that many."""
    return weight / area * 100 * 100


def _answers(card):
    """The memo's answer in N/cm² and in pascals, off its last line."""
    per_cm2, pascals = card.worked_steps[-1].split(r"\text{ or }")
    assert r"\text{N/cm}^2" in per_cm2
    pascals, unit = pascals.split(r"\ \text{", 1)
    assert unit.startswith("Pa}")
    return last_number(per_cm2.split(r"\text{N/cm}")[0]), last_number(pascals)


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        assert inst.params["pressure"] == _solve(*_printed(card)), seed


def test_the_memo_gives_the_rounded_answer_in_both_units():
    for seed in _SEEDS:
        _, card = _card(seed)
        weight, area = _printed(card)
        want = sf(weight / area, 2), sf(_solve(weight, area), 2)
        assert _answers(card) == want, seed
        assert "State the unit" in card.instruction and "pascal" not in card.instruction


def test_the_source_numbers_reproduce_its_answers():
    # 0625/42 4(b)(iii): 530 N on 380 cm² → 1.4 × 10⁴ Pa (the MS also 1.4 N/cm²)
    assert sf(_solve(530, 380), 2) == 14_000


@pytest.mark.parametrize(
    ("typed", "unit", "marks"),
    [
        ("1.4", "N/cm²", 2),
        ("14000", "Pa", 2),
        ("1.4e4", "N/m²", 2),
        ("14", "kPa", 2),
        ("1.4", "Pa", 1),
        ("1.4", None, 1),
        ("1.3", "N/cm²", 0),
    ],
)
def test_marks_round_trip_through_the_verifier(typed, unit, marks):
    inst = _eng().instantiate(
        _ID,
        params={
            "setting": "shoes",
            "area": 380,
            "weight": 530,
            "area_m2": Fraction(380, 10_000),
            "pressure": Fraction(530 * 10_000, 380),
        },
    )
    step = SubmittedStep({"number": typed, "unit": unit})
    rating = inst.verifier.rate(SolutionAttempt(steps=[step]))
    assert rating.marks_awarded == marks


def test_the_memo_ticks_add_up_to_the_marks():
    _, card = _card(1)
    lines = [x for x in card.worked_steps if isinstance(x, MemoLine)]
    assert sum(x.engine for x in lines) == 2
    assert sum(x.hand for x in lines) == 0


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        assert pressure_area_cm2_in_scope(_eng().instantiate(_ID, seed=seed)) == []


@pytest.mark.parametrize(
    "change", [{"area": 149}, {"area": 601}, {"weight": 299}, {"weight": 901}]
)
def test_the_predicate_rejects_out_of_scope_draws(change):
    inst = _eng().instantiate(_ID, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert pressure_area_cm2_in_scope(bad)


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_pressure_area_cm2
