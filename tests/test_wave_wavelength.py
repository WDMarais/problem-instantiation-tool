"""
``wave_wavelength`` (Cambridge 0625 2026 May/June P42 7(a)(ii)). Numbers only.

The generator's answer is never trusted: the frequency and speed are read off the
card, and the wavelength found as the distance one second's waves fill, shared among
them. The memo's rounded answer is checked, every mark round-tripped through the
verifier, and the F1 predicate exercised both ways."""

import re
from fractions import Fraction

import pytest

from content.problems.wave_wavelength import wave_wavelength
from content.scope.wave_wavelength import wave_wavelength_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from tests.physics_card import last_number, numbers, sf
from worksheets.cards import MemoLine
from worksheets.conventions import CAMBRIDGE, NSC
from worksheets.templates.physics import template_wave_wavelength

_SEEDS = range(300)
_ID = wave_wavelength.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: wave_wavelength}))


def _card(seed):
    inst = _eng().instantiate(_ID, seed=seed)
    return inst, template_wave_wavelength(inst.params, conv=CAMBRIDGE)


def _printed(card):
    f, v = numbers(card.instruction)
    return f, v


def _solve(f, v):
    """The distance the sound goes in one second, shared among the f waves
    that leave the speaker in that second."""
    return Fraction(v) / f


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        assert inst.params["wavelength"] == _solve(*_printed(card)), seed


def test_the_memo_ends_with_the_rounded_answer():
    for seed in _SEEDS:
        _, card = _card(seed)
        want = sf(_solve(*_printed(card)), 2)
        assert last_number(card.worked_steps[-1]) == want, seed


def test_the_source_numbers_reproduce_its_answers():
    # 0625/42 7(a)(ii): 440 Hz, 340 m/s → 0.77 m
    assert sf(_solve(440, 340), 2) == Fraction(77, 100)


@pytest.mark.parametrize(
    ("typed", "unit", "marks"),
    [
        ("0.77", "m", 2),
        ("0.7727", "m", 2),
        ("77", "cm", 2),
        ("773", "mm", 2),
        ("0.77", "cm", 1),
        ("0.77", "Hz", 1),
        ("0.77", None, 1),
        ("0.8", "m", 0),
        ("1.3", "m", 0),  # f / v
    ],
)
def test_marks_round_trip_through_the_verifier(typed, unit, marks):
    inst = _eng().instantiate(
        _ID,
        params={
            "setting": "sound in air",
            "f": 440,
            "v": 340,
            "wavelength": Fraction(340, 440),
        },
    )
    step = SubmittedStep({"number": typed, "unit": unit})
    rating = inst.verifier.rate(SolutionAttempt(steps=[step]))
    assert rating.marks_awarded == marks


def test_the_card_asks_for_the_unit_and_offers_the_right_one():
    for seed in _SEEDS:
        _, card = _card(seed)
        assert (
            "State the unit" in card.instruction and "in metres" not in card.instruction
        )
        assert card.response.name == "wavelength"
        assert [u for u, _ in card.response.ranges] == ["m", "cm", "mm"]
        assert {"m/s", "Hz", "s"} < set(card.response.units)


def test_the_memo_ticks_add_up_to_the_marks():
    _, card = _card(1)
    lines = [x for x in card.worked_steps if isinstance(x, MemoLine)]
    assert sum(x.engine for x in lines) == 2
    assert sum(x.hand for x in lines) == 0


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        assert wave_wavelength_in_scope(_eng().instantiate(_ID, seed=seed)) == []


@pytest.mark.parametrize("change", [{"f": 99}, {"f": 2001}, {"v": 329}, {"v": 351}])
def test_the_predicate_rejects_out_of_scope_draws(change):
    inst = _eng().instantiate(_ID, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert wave_wavelength_in_scope(bad)


def test_the_prose_keeps_its_tex_inside_math():
    # NSC groups from 1000: a frequency of 1829 Hz must print as $1\,829$, never
    # as a bare 1\,829 in the sentence
    for seed in _SEEDS:
        inst = _eng().instantiate(_ID, seed=seed)
        prose = template_wave_wavelength(inst.params, conv=NSC).instruction
        assert "\\" not in re.sub(r"\$[^$]*\$", "", prose), seed


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_wave_wavelength
