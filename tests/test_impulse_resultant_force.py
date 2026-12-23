"""
``impulse_resultant_force`` (Cambridge 0625 2026 May/June P42 4(b)(i)). Numbers only.

The generator's answer is never trusted: the mass, speed and time are read off the
card, and the force found as the momentum lost per slice of the stopping time over
that slice. The memo's rounded answer is checked, every mark round-tripped through
the verifier, and the F1 predicate exercised both ways."""

from fractions import Fraction

import pytest

from content.problems.impulse_resultant_force import impulse_resultant_force
from content.scope.impulse_resultant_force import impulse_resultant_force_in_scope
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
from worksheets.templates.physics import template_impulse_resultant_force

_SEEDS = range(300)
_ID = impulse_resultant_force.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: impulse_resultant_force}))


def _card(seed):
    inst = _eng().instantiate(_ID, seed=seed)
    return inst, template_impulse_resultant_force(inst.params, conv=CAMBRIDGE)


def _printed(card):
    m, v, t = numbers(card.instruction)
    return m, v, t


def _solve(m, v, t, slices=50):
    """The force that, held for t, takes away the momentum mv: the momentum
    lost per slice of time, summed back to mv, then F = that per slice / slice."""
    lost_per_slice = m * v / slices
    return lost_per_slice / (t / slices)


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        assert inst.params["force"] == _solve(*_printed(card)), seed


def test_the_memo_ends_with_the_rounded_answer():
    for seed in _SEEDS:
        _, card = _card(seed)
        want = sf(_solve(*_printed(card)), 2)
        assert last_number(card.worked_steps[-1]) == want, seed


def test_the_source_numbers_reproduce_its_answers():
    # 0625/42 4(b)(i): 55 kg, 4.6 m/s, 0.95 s → 266.3… N, marked 270
    assert sf(_solve(55, Fraction(46, 10), Fraction(95, 100)), 2) == 270


@pytest.mark.parametrize(
    ("typed", "marks"),
    [
        ("270", 2),
        ("266.3", 2),
        ("266", 2),
        ("265", 2),
        ("274", 2),
        ("260", 0),
        ("2.7", 0),
    ],
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    inst = _eng().instantiate(
        _ID,
        params={
            "setting": "landing",
            "m": 55,
            "v": Fraction(46, 10),
            "t": Fraction(95, 100),
            "force": Fraction(55 * 46 * 100, 10 * 95),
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
        assert (
            impulse_resultant_force_in_scope(_eng().instantiate(_ID, seed=seed)) == []
        )


@pytest.mark.parametrize(
    "change",
    [
        {"m": 39},
        {"m": 91},
        {"v": Fraction(9, 10)},
        {"v": Fraction(455, 100)},
        {"t": Fraction(1)},
        {"t": Fraction(95, 1000)},
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change):
    inst = _eng().instantiate(_ID, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert impulse_resultant_force_in_scope(bad)


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_impulse_resultant_force
