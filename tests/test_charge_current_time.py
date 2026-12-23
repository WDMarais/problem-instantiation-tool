"""
``charge_current_time`` (Cambridge 0625 2026 May/June P42 8(b)(iii)). Numbers only.

The generator's answer is never trusted: the current and time are read off the card,
and the charge summed second by second. The memo's rounded answer is checked, every
mark round-tripped through the verifier, and the F1 predicate exercised both ways."""

from fractions import Fraction

import pytest

from content.problems.charge_current_time import charge_current_time
from content.scope.charge_current_time import charge_current_time_in_scope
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
from worksheets.templates.physics import template_charge_current_time

_SEEDS = range(300)
_ID = charge_current_time.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: charge_current_time}))


def _card(seed):
    inst = _eng().instantiate(_ID, seed=seed)
    return inst, template_charge_current_time(inst.params, conv=CAMBRIDGE)


def _printed(card):
    current, t = numbers(card.instruction)
    return current, t


def _solve(current, t):
    """The charge as a sum, coulomb per second, over each of the t seconds."""
    return sum(Fraction(current) for _ in range(int(t)))


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        assert inst.params["charge"] == _solve(*_printed(card)), seed


def test_the_memo_ends_with_the_rounded_answer():
    for seed in _SEEDS:
        _, card = _card(seed)
        want = sf(_solve(*_printed(card)), 2)
        assert last_number(card.worked_steps[-1]) == want, seed


def test_the_source_numbers_reproduce_its_answers():
    # 0625/42 8(b)(iii): 3.2 A for 120 s → 384 C, marked 380
    assert sf(_solve(Fraction(32, 10), 120), 2) == 380


@pytest.mark.parametrize(
    ("typed", "marks"), [("380", 2), ("384", 2), ("384.0", 2), ("400", 0), ("3.8", 0)]
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    inst = _eng().instantiate(
        _ID,
        params={
            "setting": "lamp",
            "current": Fraction(32, 10),
            "t": 120,
            "charge": Fraction(384),
        },
    )
    rating = inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(typed)]))
    assert rating.marks_awarded == marks


def test_the_memo_ticks_add_up_to_the_marks():
    _, card = _card(1)
    lines = [x for x in card.worked_steps if isinstance(x, MemoLine)]
    assert sum(x.engine for x in lines) == 2
    assert sum(x.hand for x in lines) == 0


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        assert charge_current_time_in_scope(_eng().instantiate(_ID, seed=seed)) == []


@pytest.mark.parametrize(
    "change",
    [
        {"current": Fraction(9, 100)},
        {"current": Fraction(10)},
        {"current": Fraction(325, 100)},
        {"t": 9},
        {"t": 601},
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change):
    inst = _eng().instantiate(_ID, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert charge_current_time_in_scope(bad)


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_charge_current_time
