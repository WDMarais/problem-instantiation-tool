"""
``flow_heating`` (practice on Cambridge 0625 2026 May/June P42 3(a)). Numbers
only.

The generator's answers are never trusted: every given is read off the card's
parts. The mass is found as the volume that flows, a minute at a time; the
energy as the heat for each degree of the rise, summed; the power as that energy
spread over the seconds. Every heater is drawn and checked, the carried-forward
power and the hand-marked mass among them; the source's numbers still give the
mark scheme's answers; the paper's family keeps the source's setting only; and
the F1 predicate is exercised both ways."""

from collections import Counter
from decimal import Decimal
from fractions import Fraction

import pytest

from content.problems.flow_heating import SETTINGS, flow_heating
from content.problems.shower_heating import answers, shower_heating
from content.scope.flow_heating import flow_heating_in_scope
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
from worksheets.templates.physics import template_flow_heating

_SEEDS = range(400)
_ID = flow_heating.id


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {_ID: flow_heating, shower_heating.id: shower_heating}
        )
    )


def _card(seed):
    inst = _eng().instantiate(_ID, seed=seed)
    return inst, template_flow_heating(inst.params, conv=CAMBRIDGE)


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


def _typed(x) -> str:
    """A value as a student types it: its decimal digits, no more."""
    x = Fraction(x)
    return format(Decimal(x.numerator) / Decimal(x.denominator), "f")


def test_every_setting_is_drawn_about_equally():
    eng = _eng()
    seen = Counter(eng.instantiate(_ID, seed=s).params["setting"] for s in _SEEDS)
    assert set(seen) == {s.name for s in SETTINGS}
    assert min(seen.values()) > len(_SEEDS) / len(SETTINGS) / 2, seen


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


def test_the_papers_family_keeps_the_source_setting():
    eng = _eng()
    for seed in _SEEDS:
        params = eng.instantiate(shower_heating.id, seed=seed).params
        assert params["setting"] == "shower", seed


def _first_of_each_setting():
    eng, out = _eng(), {}
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        out.setdefault(inst.params["setting"], inst)
    return out


@pytest.mark.parametrize("setting", [s.name for s in SETTINGS])
def test_the_power_is_carried_forward_in_every_setting(setting):
    inst = _first_of_each_setting()[setting]
    seconds = inst.params["seconds"]
    energy = sf(inst.params["energy"], 2)
    right = inst.verifier.rate(
        SolutionAttempt(
            steps=[
                SubmittedStep(_typed(energy)),
                SubmittedStep(_typed(energy / seconds)),
            ]
        )
    )
    assert right.marks_awarded == 4
    wrong = energy * 10  # a slipped power of ten, carried into the power
    carried = inst.verifier.rate(
        SolutionAttempt(
            steps=[SubmittedStep(_typed(wrong)), SubmittedStep(_typed(wrong / seconds))]
        )
    )
    assert carried.marks_awarded == 2
    assert carried.steps[1].mistake_type is MistakeType.ca_correct


@pytest.mark.parametrize(
    ("typed", "marks"),
    [
        (("4.2e7", "70000"), 4),  # a pool heater: 2500 kg warmed 4 °C in 10 min
        (("42000000", "7.0e4"), 4),
        (("4.2e6", "7000"), 2),  # a slip of ten, carried
        (("4.2e6", "70000"), 2),  # the right power, from the true energy
        (("4.2e6", "5000"), 0),
    ],
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    params = {"setting": "pool heater", "rate": Fraction(1, 4), "minutes": 10}
    params |= {"t_in": 26, "t_out": 30} | answers(Fraction(1, 4), 10, 26, 30)
    inst = _eng().instantiate(_ID, params=params)
    rating = inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(x) for x in typed])
    )
    assert rating.marks_awarded == marks


def test_the_memo_ticks_add_up_to_the_marks():
    for seed in _SEEDS:
        _, card = _card(seed)
        for sp, (engine, hand) in zip(
            card.subparts, [(0, 2), (2, 0), (2, 0)], strict=True
        ):
            lines = [x for x in sp.memo_steps if isinstance(x, MemoLine)]
            assert sum(x.engine for x in lines) == engine == sp.auto_marks, seed
            assert sum(x.hand for x in lines) == hand, seed
            assert sp.marks == 2, seed


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        assert flow_heating_in_scope(eng.instantiate(_ID, seed=seed)) == [], seed


def _with(change):
    inst = _eng().instantiate(_ID, seed=1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


_POOL = {"setting": "pool heater", "rate": Fraction(1, 5), "minutes": 30}
_POOL |= {"t_in": 25, "t_out": 29}


@pytest.mark.parametrize(
    "change",
    [
        {"setting": "shower", "rate": Fraction(19, 10_000), "minutes": 4},
        {"setting": "tap heater", "rate": Fraction(41, 10_000), "minutes": 3},
        {"setting": "tap heater", "rate": Fraction(3, 1000), "minutes": 6},
        {"setting": "combi boiler", "rate": Fraction(115, 10_000), "minutes": 4},
        {"setting": "combi boiler", "rate": Fraction(1, 100), "t_out": 51},
        _POOL | {"minutes": 12},
        _POOL | {"rate": Fraction(31, 100)},
        _POOL | {"t_in": 28, "t_out": 28},
        {"setting": "kettle"},
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change):
    assert flow_heating_in_scope(_with(change))


@pytest.mark.parametrize(
    "change",
    [
        {"setting": "tap heater", "rate": Fraction(1, 250), "minutes": 1},
        {"setting": "combi boiler", "rate": Fraction(9, 1000), "minutes": 9},
        _POOL | {"rate": Fraction(3, 10), "minutes": 60},
    ],
)
def test_the_predicate_accepts_the_ranges_ends(change):
    p = _with(change).params
    if p["setting"] != "pool heater":  # seed 1's temperatures may be another's
        p["t_in"], p["t_out"] = (10, 40) if p["setting"] == "tap heater" else (5, 40)
    assert flow_heating_in_scope(_with(p)) == []


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_flow_heating
