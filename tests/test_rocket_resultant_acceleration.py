"""
``rocket_resultant_acceleration`` (Cambridge 0625 2026 May/June P42 2(a)(ii)).
Numbers only.

The generator's answers are never trusted: the mass, the force and g are read
off the card, and the acceleration found as the change of speed over a short
time under the net force (Euler steps of F_net / m, exact for a constant force),
not by the memo's formula. The resultant force, the carried-forward
acceleration and every mark are round-tripped through the verifier, and the F1
predicate exercised both ways.
"""

from fractions import Fraction

import pytest

from content.problems.rocket_resultant_acceleration import (
    answers,
    rocket_resultant_acceleration,
)
from content.scope.rocket_resultant_acceleration import (
    rocket_resultant_acceleration_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    MistakeType,
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from problem_instantiation_tool.verifier import build_verifier_chain
from tests.physics_card import last_number, numbers, sf
from worksheets.cards import MemoLine
from worksheets.conventions import CAMBRIDGE
from worksheets.templates.physics import template_rocket_resultant_acceleration

_SEEDS = range(300)
_ID = rocket_resultant_acceleration.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: rocket_resultant_acceleration}))


def _card(seed):
    inst = _eng().instantiate(_ID, seed=seed)
    return inst, template_rocket_resultant_acceleration(inst.params, conv=CAMBRIDGE)


def _printed(card):
    m, force, g = numbers(card.instruction)
    return m, force, g


def _solve(m, force, g, steps=10):
    """The speed after one second under the net force, in Euler steps: up is the
    engines' push, down the weight."""
    v, dt = Fraction(0), Fraction(1, steps)
    for _ in range(steps):
        v += (force - m * g) / m * dt
    return v


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        m, force, g = _printed(card)
        assert g == Fraction(98, 10)
        assert inst.params["a"] == _solve(m, force, g), seed
        assert inst.params["resultant"] == force - m * g, seed


def test_the_memo_ends_with_the_rounded_answer():
    for seed in _SEEDS:
        _, card = _card(seed)
        assert last_number(card.worked_steps[-1]) == sf(_solve(*_printed(card)), 2)


def test_the_source_numbers_reproduce_its_answers():
    # 0625/42 2(a)(ii): 1.5 × 10⁴ kg, 1.9 × 10⁵ N → 43 000 N, 2.9 m/s²
    got = answers(15_000, 190_000)
    assert got["resultant"] == 43_000
    assert sf(got["a"], 2) == Fraction(29, 10)


def _rate(*typed):
    chain = build_verifier_chain(
        rocket_resultant_acceleration.verifier_spec,
        {"m": 15_000, "force": 190_000} | answers(15_000, 190_000),
    )
    return chain.rate(SolutionAttempt(steps=[SubmittedStep(x) for x in typed]))


@pytest.mark.parametrize(
    ("typed", "marks"),
    [
        (("43000", "2.9"), 3),
        (("43000", "2.87"), 3),
        (("40000", "2.9"), 3),  # a correct answer earns all three
        (("43000", "3.0"), 1),  # the resultant force alone
        (("190000", "13"), 2),  # no weight taken off: the force's ecf
        (("40000", "3.1"), 0),
    ],
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    assert _rate(*typed).marks_awarded == marks


def test_the_acceleration_is_carried_forward():
    rating = _rate("190000", "13")
    assert rating.steps[1].mistake_type is MistakeType.ca_correct


def test_the_memo_ticks_add_up_to_the_marks():
    _, card = _card(1)
    lines = [x for x in card.worked_steps if isinstance(x, MemoLine)]
    assert sum(x.engine for x in lines) == 3
    assert sum(x.hand for x in lines) == 0


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        assert (
            rocket_resultant_acceleration_in_scope(eng.instantiate(_ID, seed=seed))
            == []
        )


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"m": 15_050}, "to 2 sf"),
        ({"m": 100_000}, "to 2 sf"),
        ({"force": 195_000}, "to 2 sf"),
        ({"force": 1_000_000}, "not 1.0 to 9.9"),
        ({"m": 20_000, "force": 190_000}, "does not exceed the weight"),
        ({"m": 19_400, "force": 190_000}, "does not exceed the weight"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(_ID, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in rocket_resultant_acceleration_in_scope(bad))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_rocket_resultant_acceleration
