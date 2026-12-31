"""
``wavelength_from_wave_speed`` (practice on Cambridge 0625 2026 May/June P42
7(a)(ii)). Numbers only.

The generator's answer is never trusted: the frequency, the speed and their units
are read off the card, and the wavelength found as the distance one second's waves
fill, shared among them, in metres. Every setting is drawn and checked; the
source's numbers still give the mark scheme's answer; the paper's family keeps the
source's setting only; and the F1 predicate is exercised both ways."""

import re
from collections import Counter
from fractions import Fraction

import pytest

from content.problems.wave_wavelength import wave_wavelength
from content.problems.wavelength_from_wave_speed import (
    SETTINGS,
    wavelength_from_wave_speed,
)
from content.scope.wavelength_from_wave_speed import (
    wavelength_from_wave_speed_in_scope,
)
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
from worksheets.templates.physics import template_wavelength_from_wave_speed

_SEEDS = range(400)
_ID = wavelength_from_wave_speed.id

# hertz in one of each frequency unit, metres per second in one of each speed
# unit: read apart from the code
_HZ = {"Hz": 1, "kHz": 1000, "MHz": 1_000_000}
_M_PER_S = {"m/s": 1, "cm/s": Fraction(1, 100)}
_CONVERTING = {"ripple tank", "ultrasound", "echo-sounder", "FM radio"}


def _eng():
    source = wave_wavelength
    return Engine(
        registry=InMemoryRegistry({_ID: wavelength_from_wave_speed, source.id: source})
    )


def _card(seed, conv=CAMBRIDGE):
    inst = _eng().instantiate(_ID, seed=seed)
    return inst, template_wavelength_from_wave_speed(inst.params, conv=conv)


def _printed(card):
    """The frequency in hertz and the speed in metres per second."""
    f, v = numbers(card.instruction)
    (f_unit,) = re.findall(r"[\d$] (Hz|kHz|MHz)\b", card.instruction)
    (v_unit,) = re.findall(r"[\d$] (m/s|cm/s)\b", card.instruction)
    return f * _HZ[f_unit], v * _M_PER_S[v_unit]


def _solve(f, v):
    """One second's waves fill v metres; there are f of them."""
    return v / f


def test_every_setting_is_drawn_about_equally():
    seen = Counter(_eng().instantiate(_ID, seed=s).params["setting"] for s in _SEEDS)
    assert set(seen) == {s.name for s in SETTINGS}
    assert min(seen.values()) > len(_SEEDS) / len(SETTINGS) / 2, seen


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        assert inst.params["wavelength"] == _solve(*_printed(card)), seed


def test_every_setting_asks_for_metres():
    # only the number is checked, so the card names the unit
    for seed in _SEEDS:
        _, card = _card(seed)
        assert card.instruction.endswith(", in metres."), seed
        assert "State the unit" not in card.instruction, seed
        assert card.response is None, seed


def test_the_memo_ends_with_the_rounded_answer():
    for seed in _SEEDS:
        _, card = _card(seed)
        want = sf(_solve(*_printed(card)), 2)
        assert last_number(card.worked_steps[-1]) == want, seed


def test_the_memo_converts_at_most_one_given():
    for seed in _SEEDS:
        inst, card = _card(seed)
        converts = inst.params["setting"] in _CONVERTING
        assert len(card.worked_steps) == (3 if converts else 2), seed


def test_the_prose_keeps_its_tex_inside_math():
    for seed in _SEEDS:
        _, card = _card(seed, conv=NSC)
        assert "\\" not in re.sub(r"\$[^$]*\$", "", card.instruction), seed


def test_the_source_numbers_reproduce_its_answers():
    # 0625/42 7(a)(ii): 440 Hz at 340 m/s → 0.7727… m, marked 0.77 m
    assert sf(_solve(440, 340), 2) == Fraction(77, 100)


def test_the_papers_family_keeps_the_source_setting():
    eng = _eng()
    for seed in _SEEDS:
        params = eng.instantiate(wave_wavelength.id, seed=seed).params
        assert params["setting"] == "sound in air", seed


@pytest.mark.parametrize(
    ("typed", "marks"),
    [("3.2", 2), ("3.191", 2), ("3.15", 2), ("3.1", 0), ("320", 0), ("0.32", 0)],
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    # FM radio: 94 MHz at 3.0 × 10⁸ m/s → 3.19… m
    inst = _eng().instantiate(
        _ID,
        params={
            "setting": "FM radio",
            "f": 94,
            "v": 3 * 10**8,
            "wavelength": Fraction(3 * 10**8, 94 * 10**6),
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
        inst = eng.instantiate(_ID, seed=seed)
        assert wavelength_from_wave_speed_in_scope(inst) == [], seed


def _with(change):
    inst = _eng().instantiate(_ID, seed=1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


@pytest.mark.parametrize(
    "change",
    [
        {"setting": "sound in air", "f": 99, "v": 340},
        {"setting": "sound in air", "f": 440, "v": 351},
        {"setting": "ripple tank", "f": 21, "v": 20},
        {"setting": "ripple tank", "f": 10, "v": 14},
        {"setting": "ultrasound", "f": Fraction(13, 4), "v": 1540},
        {"setting": "ultrasound", "f": 5, "v": 1545},
        {"setting": "echo-sounder", "f": 201, "v": 1500},
        {"setting": "echo-sounder", "f": 50, "v": 1440},
        {"setting": "FM radio", "f": 87, "v": 3 * 10**8},
        {"setting": "FM radio", "f": 100, "v": 299_792_458},
        {"setting": "light", "f": 1, "v": 1},
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change):
    assert wavelength_from_wave_speed_in_scope(_with(change))


@pytest.mark.parametrize(
    "change",
    [
        {"setting": "sound in air", "f": 2000, "v": 330},
        {"setting": "ripple tank", "f": 8, "v": 35},
        {"setting": "ultrasound", "f": 12, "v": 1500},
        {"setting": "echo-sounder", "f": 10, "v": 1540},
        {"setting": "FM radio", "f": Fraction(175, 2), "v": 3 * 10**8},
        {"setting": "FM radio", "f": 108, "v": 3 * 10**8},
    ],
)
def test_the_predicate_accepts_the_grids_ends(change):
    assert wavelength_from_wave_speed_in_scope(_with(change)) == []


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_wavelength_from_wave_speed
