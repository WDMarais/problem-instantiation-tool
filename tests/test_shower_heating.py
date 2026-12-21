"""
``shower_heating`` (Cambridge 0625 2026 May/June P42 3(a)). Numbers only.

The generator's answers are never trusted: every given is read off the card's
parts. The mass is found as the volume that flows, a minute at a time; the
energy as the heat for each degree of the rise, summed; the power as that
energy spread over the seconds. The memo's rounded answers are checked, every
mark (the carried-forward power too) round-tripped through the verifier, and
the F1 predicate exercised both ways.
"""

from fractions import Fraction

import pytest

from content.problems.shower_heating import answers, shower_heating
from content.scope.shower_heating import shower_heating_in_scope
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
from worksheets.templates.physics import template_shower_heating

_SEEDS = range(300)
_ID = shower_heating.id


def _eng():
    return Engine(registry=InMemoryRegistry({_ID: shower_heating}))


def _card(seed):
    inst = _eng().instantiate(_ID, seed=seed)
    return inst, template_shower_heating(inst.params, conv=CAMBRIDGE)


def _printed(card):
    t_in, t_out = numbers(card.instruction)
    mass_part, energy_part, power_part = card.subparts
    density, rate, minutes, shown = numbers(mass_part.instruction)
    shc, shown_again, t_in_again, t_out_again = numbers(energy_part.instruction)
    (minutes_again,) = numbers(power_part.instruction)
    assert (shown, t_in, t_out, minutes) == (
        shown_again,
        t_in_again,
        t_out_again,
        minutes_again,
    )
    return density, rate, minutes, shown, shc, t_in, t_out


def _solve(density, rate, minutes, shown, shc, t_in, t_out):
    mass = sum(density * rate for _ in range(int(minutes)))
    energy = sum(shown * shc for _ in range(int(t_out - t_in)))
    power = energy / (minutes * 60)
    return mass, energy, power


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        printed = _printed(card)
        mass, energy, power = _solve(*printed)
        p = inst.params
        assert (p["mass"], p["energy"], p["power"]) == (mass, energy, power), seed
        assert printed[3] == sf(mass, 2), seed  # the target shown is the mass


def test_the_memos_end_with_the_rounded_answers():
    for seed in _SEEDS:
        _, card = _card(seed)
        mass, energy, power = _solve(*_printed(card))
        mass_part, energy_part, power_part = card.subparts
        assert last_number(mass_part.memo_steps[-1]) == sf(mass, 2), seed
        assert last_number(energy_part.memo_steps[-1]) == sf(energy, 2), seed
        assert last_number(power_part.memo_steps[-1]) == sf(power, 2), seed


def test_the_source_numbers_reproduce_its_answers():
    # 0625/42 3(a): 0.0045 m³/min for 4.0 min → 18 kg; 15 °C to 38 °C →
    # 1.7 × 10⁶ J; over 4.0 min → 7200 W (the MS: 7100 or 7200)
    got = answers(Fraction(45, 10_000), 4, 15, 38)
    assert got["mass"] == 18
    assert sf(got["energy"], 2) == 1_700_000
    assert sf(got["power"], 2) == 7200


def _rate(*typed):
    params = {"rate": Fraction(45, 10_000), "minutes": 4, "t_in": 15, "t_out": 38}
    chain = build_verifier_chain(
        shower_heating.verifier_spec, params | answers(Fraction(45, 10_000), 4, 15, 38)
    )
    return chain.rate(SolutionAttempt(steps=[SubmittedStep(x) for x in typed]))


@pytest.mark.parametrize(
    ("typed", "marks"),
    [
        (("1.7e6", "7100"), 4),  # the MS's ecf: 1.7 × 10⁶ / 240
        (("1738800", "7200"), 4),
        (("1738800", "7245"), 4),
        (("1700000", "7200"), 4),  # right from the true energy
        (("1738800", "7100"), 2),
        (("1.8e6", "7500"), 2),  # 1.8 × 10⁶ / 240, carried
        (("1.8e6", "7300"), 0),
    ],
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    assert _rate(*typed).marks_awarded == marks


def test_the_power_is_carried_forward():
    assert _rate("1.7e6", "7100").steps[1].mistake_type is MistakeType.ca_correct


def test_the_memo_ticks_add_up_to_the_marks():
    _, card = _card(1)
    for sp, (engine, hand) in zip(card.subparts, [(0, 2), (2, 0), (2, 0)], strict=True):
        lines = [x for x in sp.memo_steps if isinstance(x, MemoLine)]
        assert sum(x.engine for x in lines) == engine == sp.auto_marks
        assert sum(x.hand for x in lines) == hand
        assert sp.marks == 2


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        assert shower_heating_in_scope(_eng().instantiate(_ID, seed=seed)) == []


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"rate": Fraction(19, 10_000)}, "flow rate"),
        ({"rate": Fraction(1, 1000)}, "flow rate"),
        ({"rate": Fraction(455, 100_000)}, "flow rate"),
        ({"minutes": 10}, "minutes"),
        ({"t_in": 26}, "water in"),
        ({"t_out": 29}, "water out"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(_ID, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in shower_heating_in_scope(bad))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_shower_heating
