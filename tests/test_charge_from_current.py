"""
``charge_from_current`` (practice on Cambridge 0625 2026 May/June P42 8(b)(iii)).
Numbers only.

The generator's answer is never trusted: the current, the time and their units
are read off the card, each taken to amperes and seconds by this file's own table,
and multiplied. Every setting is drawn and checked; the source's numbers still give
the mark scheme's answer; the paper's family keeps the source's setting only; and
the F1 predicate is exercised both ways."""

import re
from collections import Counter
from fractions import Fraction

import pytest

from content.problems.charge_current_time import charge_current_time
from content.problems.charge_from_current import SETTINGS, charge_from_current
from content.scope.charge_from_current import charge_from_current_in_scope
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
from worksheets.templates.physics import template_charge_from_current

_SEEDS = range(400)
_ID = charge_from_current.id

# amperes in one of each current unit, seconds in one of each time unit
_AMPS = {"A": 1, "mA": Fraction(1, 1000)}
_SECONDS = {"s": 1, "ms": Fraction(1, 1000), "minutes": 60, "h": 60 * 60}


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {_ID: charge_from_current, charge_current_time.id: charge_current_time}
        )
    )


def _card(seed):
    inst = _eng().instantiate(_ID, seed=seed)
    return inst, template_charge_from_current(inst.params, conv=CAMBRIDGE)


def _printed(card):
    """The current and the time, and the unit each is printed in."""
    current, t = numbers(card.instruction)
    (current_unit,) = re.findall(r"[\d$}] (mA|A)\b", card.instruction)
    (t_unit,) = re.findall(r"[\d$}] (ms|s|h|minutes)\b", card.instruction)
    return current, current_unit, t, t_unit


def _solve(current, current_unit, t, t_unit):
    """The current in amperes times the time in seconds."""
    return current * _AMPS[current_unit] * t * _SECONDS[t_unit]


def test_every_setting_is_drawn_about_equally():
    seen = Counter(_eng().instantiate(_ID, seed=s).params["setting"] for s in _SEEDS)
    assert set(seen) == {s.name for s in SETTINGS}
    assert min(seen.values()) > len(_SEEDS) / len(SETTINGS) / 2, seen


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        assert inst.params["charge"] == _solve(*_printed(card)), seed


def test_the_memo_ends_with_the_rounded_answer():
    for seed in _SEEDS:
        _, card = _card(seed)
        want = sf(_solve(*_printed(card)), 2)
        assert last_number(card.worked_steps[-1]) == want, seed


def test_the_memo_converts_at_most_one_given():
    for seed in _SEEDS:
        _, card = _card(seed)
        _, current_unit, _, t_unit = _printed(card)
        conversions = (current_unit != "A") + (t_unit != "s")
        assert conversions <= 1, seed
        assert len(card.worked_steps) == 2 + conversions, seed


def test_the_source_numbers_reproduce_its_answers():
    # 0625/42 8(b)(iii): 3.2 A for 120 s → 384 C, marked 380
    assert sf(_solve(Fraction(32, 10), "A", 120, "s"), 2) == 380


def test_the_papers_family_keeps_the_source_setting():
    eng = _eng()
    for seed in _SEEDS:
        params = eng.instantiate(charge_current_time.id, seed=seed).params
        assert params["setting"] == "lamp", seed


@pytest.mark.parametrize(
    ("typed", "marks"),
    [("620000", 2), ("615600", 2), ("6.2e5", 2), ("6.15e5", 2), ("6.1e5", 0)],
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    # a fast charger: 180 A for 57 minutes → 615 600 C
    inst = _eng().instantiate(
        _ID,
        params={
            "setting": "fast charger",
            "current": 180,
            "t": 57,
            "charge": Fraction(180 * 57 * 60),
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
        assert charge_from_current_in_scope(inst) == [], seed


def _with(change):
    inst = _eng().instantiate(_ID, seed=1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


@pytest.mark.parametrize(
    "change",
    [
        {"setting": "lamp", "current": Fraction(9, 100), "t": 100},
        {"setting": "lamp", "current": Fraction(325, 100), "t": 100},
        {"setting": "lamp", "current": Fraction(3), "t": 601},
        {"setting": "phone charging", "current": Fraction(31, 10), "t": 1},
        {"setting": "phone charging", "current": 2, "t": Fraction(5, 4)},
        {"setting": "indicator LED", "current": 31, "t": 60},
        {"setting": "lightning stroke", "current": 30_500, "t": Fraction(1, 10)},
        {"setting": "lightning stroke", "current": 30_000, "t": Fraction(21, 100)},
        {"setting": "fast charger", "current": 355, "t": 30},
        {"setting": "fast charger", "current": 200, "t": 9},
        {"setting": "toaster", "current": 1, "t": 1},
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change):
    assert charge_from_current_in_scope(_with(change))


@pytest.mark.parametrize(
    "change",
    [
        {"setting": "lamp", "current": Fraction(1, 10), "t": 600},
        {"setting": "phone charging", "current": Fraction(1, 2), "t": 4},
        {"setting": "indicator LED", "current": 30, "t": 10},
        {"setting": "lightning stroke", "current": 50_000, "t": Fraction(1, 50)},
        {"setting": "fast charger", "current": 100, "t": 60},
    ],
)
def test_the_predicate_accepts_the_grids_ends(change):
    assert charge_from_current_in_scope(_with(change)) == []


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_charge_from_current
