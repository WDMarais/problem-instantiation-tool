"""
``resultant_force_acceleration`` (practice on Cambridge 0625 2026 May/June P42
2(a)(ii)). Numbers only.

The generator's answers are never trusted: the mass, the force and g are read
off the card, and the acceleration found as the change of speed over a short time
under the net force (Euler steps of F_net / m, exact for a constant force), not by
the memo's formula. Every setting is drawn and checked, the force always
exceeding the weight; the source's numbers still give the mark scheme's answers;
the paper's family keeps the source's setting only; and the F1 predicate is
exercised both ways."""

from collections import Counter
from fractions import Fraction

import pytest

from content.problems.resultant_force_acceleration import (
    SETTINGS,
    resultant_force_acceleration,
)
from content.problems.rocket_resultant_acceleration import (
    rocket_resultant_acceleration,
)
from content.scope.resultant_force_acceleration import (
    resultant_force_acceleration_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    MistakeType,
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from tests.physics_card import last_number, numbers, sf
from worksheets.cards import MemoLine
from worksheets.conventions import CAMBRIDGE
from worksheets.templates.physics import template_resultant_force_acceleration

_SEEDS = range(400)
_ID = resultant_force_acceleration.id
_SOURCE = rocket_resultant_acceleration.id


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {_ID: resultant_force_acceleration, _SOURCE: rocket_resultant_acceleration}
        )
    )


def _card(seed):
    inst = _eng().instantiate(_ID, seed=seed)
    return inst, template_resultant_force_acceleration(inst.params, conv=CAMBRIDGE)


def _printed(card):
    m, force, g = numbers(card.instruction)
    return m, force, g


def _solve(m, force, g, steps=10):
    """The speed after one second under the net force, in Euler steps: up is the
    push or pull, down the weight."""
    v, dt = Fraction(0), Fraction(1, steps)
    for _ in range(steps):
        v += (force - m * g) / m * dt
    return v


def test_every_setting_is_drawn_about_equally():
    seen = Counter(_eng().instantiate(_ID, seed=s).params["setting"] for s in _SEEDS)
    assert set(seen) == {s.name for s in SETTINGS}
    assert min(seen.values()) > len(_SEEDS) / len(SETTINGS) / 2, seen


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        m, force, g = _printed(card)
        assert g == Fraction(98, 10)
        assert inst.params["a"] == _solve(m, force, g), seed
        assert inst.params["resultant"] == force - m * g, seed


def test_every_draw_lifts_off():
    for seed in _SEEDS:
        _, card = _card(seed)
        assert _solve(*_printed(card)) > 0, seed


def test_the_memo_ends_with_the_rounded_answer():
    for seed in _SEEDS:
        _, card = _card(seed)
        assert last_number(card.worked_steps[-1]) == sf(_solve(*_printed(card)), 2)


def test_the_memo_prints_the_exact_resultant():
    for seed in _SEEDS:
        inst, card = _card(seed)
        m, force, g = _printed(card)
        assert last_number(card.worked_steps[0]) == force - m * g, seed


def test_the_source_numbers_reproduce_its_answers():
    # 0625/42 2(a)(ii): 1.5 × 10⁴ kg, 1.9 × 10⁵ N → 43 000 N, 2.9 m/s²
    g = Fraction(98, 10)
    assert 190_000 - 15_000 * g == 43_000
    assert sf(_solve(15_000, 190_000, g), 2) == Fraction(29, 10)


def test_the_papers_family_keeps_the_source_setting():
    eng = _eng()
    for seed in _SEEDS:
        assert eng.instantiate(_SOURCE, seed=seed).params["setting"] == "rocket"


def _rate(*typed):
    # a model rocket: 0.12 kg, 6.5 N → 5.324 N, 44.36… m/s²
    m, force = Fraction(12, 100), Fraction(13, 2)
    resultant = force - m * Fraction(98, 10)
    inst = _eng().instantiate(
        _ID,
        params={
            "setting": "model rocket",
            "m": m,
            "force": force,
            "resultant": resultant,
            "a": resultant / m,
        },
    )
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(x) for x in typed]))


@pytest.mark.parametrize(
    ("typed", "marks"),
    [
        (("5.324", "44"), 3),
        (("5.3", "44"), 3),  # a correct answer earns all three
        (("5.324", "45"), 1),
        (("6.5", "54"), 2),  # no weight taken off: the force's ecf
        (("5.3", "40"), 0),
    ],
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    assert _rate(*typed).marks_awarded == marks


def test_the_acceleration_is_carried_forward():
    assert _rate("6.5", "54").steps[1].mistake_type is MistakeType.ca_correct


def test_the_memo_ticks_add_up_to_the_marks():
    for seed in _SEEDS:
        _, card = _card(seed)
        lines = [x for x in card.worked_steps if isinstance(x, MemoLine)]
        assert sum(x.engine for x in lines) == 3, seed
        assert sum(x.hand for x in lines) == 0, seed


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert resultant_force_acceleration_in_scope(inst) == [], seed


def _with(change):
    inst = _eng().instantiate(_ID, seed=1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"setting": "rocket", "m": 15_500, "force": 190_000}, "not on"),
        ({"setting": "rocket", "m": 20_000, "force": 190_000}, "does not exceed"),
        ({"setting": "model rocket", "m": Fraction(26, 100), "force": 6}, "not on"),
        ({"setting": "model rocket", "m": Fraction(1, 10), "force": 13}, "not on"),
        ({"setting": "lift", "m": 1010, "force": 12_000}, "not on"),
        ({"setting": "lift", "m": 1200, "force": 11_700}, "does not exceed"),
        ({"setting": "helicopter", "m": 1500, "force": 14_500}, "does not exceed"),
        ({"setting": "helicopter", "m": 1100, "force": 17_500}, "not on"),
        ({"setting": "crane", "m": 1000, "force": 12_000}, "not one of"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    reasons = resultant_force_acceleration_in_scope(_with(change))
    assert any(reason in r for r in reasons), reasons


@pytest.mark.parametrize(
    "change",
    [
        {"setting": "model rocket", "m": Fraction(1, 4), "force": 5},
        {"setting": "model rocket", "m": Fraction(8, 100), "force": 12},
        {"setting": "lift", "m": 1000, "force": 10_000},
        {"setting": "helicopter", "m": 1100, "force": 11_000},
    ],
)
def test_the_predicate_accepts_lift_offs_on_the_grids(change):
    assert resultant_force_acceleration_in_scope(_with(change)) == []


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_resultant_force_acceleration
