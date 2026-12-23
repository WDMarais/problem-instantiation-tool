"""
``hubble_law_speed`` (practice on Cambridge 0625 2026 May/June P42 11(c)(ii)).
Numbers only.

The generator's answer is never trusted: the distance, its unit, H₀ and (in
light-years) the light-year are read off the card, and the speed found as the
distance times the fraction it grows by per second (or per megaparsec's worth of
km/s). Every setting is drawn and checked; the source's numbers still give the
mark scheme's answer; the paper's family keeps the source's setting only; and the
F1 predicate is exercised both ways."""

import re
from collections import Counter
from fractions import Fraction

import pytest

from content.problems.hubble_law_speed import SETTINGS, hubble_law_speed
from content.problems.hubble_recession_speed import hubble_recession_speed
from content.scope.hubble_law_speed import hubble_law_speed_in_scope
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
from worksheets.templates.physics import template_hubble_law_speed

_SEEDS = range(400)
_ID = hubble_law_speed.id


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {_ID: hubble_law_speed, hubble_recession_speed.id: hubble_recession_speed}
        )
    )


def _card(seed):
    inst = _eng().instantiate(_ID, seed=seed)
    return inst, template_hubble_law_speed(inst.params, conv=CAMBRIDGE)


def _unit(card):
    """The distance's unit: the first unit after a number (a light-years card
    goes on to print the light-year in metres)."""
    return re.findall(r"[\d$}] (light-years|m|megaparsecs)\b", card.instruction)[0]


def _solve(card):
    """The speed from what the card prints: in light-years, the distance in
    metres first (by the printed light-year); then the distance times H₀."""
    values, unit = numbers(card.instruction), _unit(card)
    if unit == "light-years":
        d, h0, one, ly = values
        assert one == 1
        return d * ly * h0
    d, h0 = values
    return d * h0


def test_every_setting_is_drawn_about_equally():
    seen = Counter(_eng().instantiate(_ID, seed=s).params["setting"] for s in _SEEDS)
    assert set(seen) == {s.name for s in SETTINGS}
    assert min(seen.values()) > len(_SEEDS) / len(SETTINGS) / 2, seen


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        assert inst.params["speed"] == _solve(card), seed


def test_the_memo_ends_with_the_rounded_answer_in_the_asked_unit():
    for seed in _SEEDS:
        _, card = _card(seed)
        assert last_number(card.worked_steps[-1]) == sf(_solve(card), 2), seed
        asked = "km/s" if _unit(card) == "megaparsecs" else "m/s"
        assert card.instruction.endswith(f"in {asked}."), seed
        assert rf"\text{{{asked}}}" in card.worked_steps[-1], seed


def test_only_the_light_year_needs_converting_or_remembering():
    for seed in _SEEDS:
        _, card = _card(seed)
        in_ly = _unit(card) == "light-years"
        assert len(card.worked_steps) == (3 if in_ly else 2), seed
        assert ("from memory" in card.worked_steps[0]) == in_ly, seed


def test_the_source_numbers_reproduce_its_answers():
    # 0625/42 11(c)(ii): 1.6 × 10⁸ ly, H₀ = 2.2 × 10⁻¹⁸ /s → 3.3 × 10⁶ m/s
    v = Fraction(16 * 10**7) * Fraction(95 * 10**14) * Fraction(22, 10**19)
    assert sf(v, 2) == 3_300_000


def test_the_papers_family_keeps_the_source_setting():
    eng = _eng()
    for seed in _SEEDS:
        params = eng.instantiate(hubble_recession_speed.id, seed=seed).params
        assert params["setting"] == "light-years", seed


@pytest.mark.parametrize(
    ("typed", "marks"),
    [("29000", 2), ("29400", 2), ("2.9e4", 2), ("28500", 2), ("30000", 0)],
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    # 420 Mpc at 70 km/s per Mpc → 29 400 km/s
    params = {
        "setting": "megaparsecs",
        "mantissa": Fraction(42, 10),
        "exponent": 2,
        "metres": Fraction(420) * Fraction(309, 100) * 10**22,
        "speed": Fraction(70 * 420),
    }
    inst = _eng().instantiate(_ID, params=params)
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
        assert hubble_law_speed_in_scope(eng.instantiate(_ID, seed=seed)) == [], seed


def _with(change):
    inst = _eng().instantiate(_ID, seed=1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


@pytest.mark.parametrize(
    "change",
    [
        {"setting": "light-years", "mantissa": Fraction(9, 10), "exponent": 7},
        {"setting": "light-years", "mantissa": Fraction(2), "exponent": 10},
        {"setting": "metres", "mantissa": Fraction(165, 100), "exponent": 23},
        {"setting": "metres", "mantissa": Fraction(2), "exponent": 9},
        {"setting": "megaparsecs", "mantissa": Fraction(2), "exponent": 3},
        {"setting": "megaparsecs", "mantissa": Fraction(10), "exponent": 1},
        {"setting": "parsecs", "mantissa": Fraction(2), "exponent": 1},
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change):
    assert hubble_law_speed_in_scope(_with(change))


@pytest.mark.parametrize(
    "change",
    [
        {"setting": "light-years", "mantissa": Fraction(1), "exponent": 9},
        {"setting": "metres", "mantissa": Fraction(99, 10), "exponent": 25},
        {"setting": "megaparsecs", "mantissa": Fraction(1), "exponent": 1},
        {"setting": "megaparsecs", "mantissa": Fraction(99, 10), "exponent": 2},
    ],
)
def test_the_predicate_accepts_the_grids_ends(change):
    assert hubble_law_speed_in_scope(_with(change)) == []


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_hubble_law_speed
