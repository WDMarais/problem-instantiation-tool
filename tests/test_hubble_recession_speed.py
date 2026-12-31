"""
``hubble_recession_speed`` (Cambridge 0625 2026 May/June P42 11(c)(ii)). Numbers
only.

The generator's answer is never trusted: the distance and H₀ are read off the
card, the light-year is the syllabus's value, written here as the student must
know it, and the speed found as the distance the galaxy's separation
grows in a second, by the expansion rate, compounded over many small steps and
taken to its first-order limit. The memo's rounded answer is checked, every mark
round-tripped through the verifier, and the F1 predicate exercised both ways.
"""

from fractions import Fraction

import pytest

from content.problems.hubble_recession_speed import hubble_recession_speed
from content.scope.hubble_recession_speed import hubble_recession_speed_in_scope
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
from worksheets.templates.physics import template_hubble_recession_speed

_SEEDS = range(300)
_ID = hubble_recession_speed.id
_LIGHT_YEAR = Fraction(95 * 10**14)  # m, from memory: the card doesn't print it


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: hubble_recession_speed}))


def _card(seed):
    inst = _eng().instantiate(_ID, seed=seed)
    return inst, template_hubble_recession_speed(inst.params, conv=CAMBRIDGE)


def _printed(card):
    d, h0 = numbers(card.instruction)
    return d, h0, _LIGHT_YEAR


def _solve(d, h0, ly):
    """The separation's growth in one second: the distance in metres, times the
    fraction it grows by each second."""
    per_second, steps = Fraction(0), 1000
    for _ in range(steps):  # the growth, a thousandth of a second at a time
        per_second += d * ly * h0 / steps
    return per_second


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        d, h0, ly = _printed(card)
        assert h0 == Fraction(22, 10**19)
        assert inst.params["speed"] == _solve(d, h0, ly), seed


def test_the_memo_ends_with_the_rounded_answer():
    for seed in _SEEDS:
        _, card = _card(seed)
        assert last_number(card.worked_steps[-1]) == sf(_solve(*_printed(card)), 2)


def test_only_the_memo_gives_the_light_year():
    for seed in _SEEDS:
        _, card = _card(seed)
        assert "1 light-year is" not in card.instruction, seed
        assert _LIGHT_YEAR in numbers(card.worked_steps[0]), seed
        assert "from memory" in card.worked_steps[0], seed


def test_the_source_numbers_reproduce_its_answers():
    # 0625/42 11(c)(ii): 1.6 × 10⁸ ly, H₀ = 2.2 × 10⁻¹⁸ /s → 3.3 × 10⁶ m/s
    v = _solve(Fraction(16 * 10**7), Fraction(22, 10**19), Fraction(95 * 10**14))
    assert sf(v, 2) == 3_300_000


@pytest.mark.parametrize(
    ("typed", "marks"),
    [("3.3e6", 2), ("3344000", 2), ("3.34e6", 2), ("3.4e6", 0), ("3.3", 0)],
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    d = Fraction(16 * 10**7)
    params = {
        "setting": "light-years",
        "mantissa": Fraction(16, 10),
        "exponent": 8,
        "metres": d * 95 * 10**14,
        "speed": d * 95 * 10**14 * Fraction(22, 10**19),
    }
    inst = _eng().instantiate(_ID, params=params)
    rating = inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(typed)]))
    assert rating.marks_awarded == marks


def test_the_memo_ticks_add_up_to_the_marks():
    _, card = _card(1)
    lines = [x for x in card.worked_steps if isinstance(x, MemoLine)]
    assert sum(x.engine for x in lines) == 2


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        assert hubble_recession_speed_in_scope(_eng().instantiate(_ID, seed=seed)) == []


@pytest.mark.parametrize(
    "change",
    [
        {"mantissa": Fraction(9, 10)},
        {"mantissa": Fraction(10)},
        {"mantissa": Fraction(165, 100)},
        {"exponent": 5},
        {"exponent": 10},
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change):
    inst = _eng().instantiate(_ID, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert hubble_recession_speed_in_scope(bad)


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_hubble_recession_speed
