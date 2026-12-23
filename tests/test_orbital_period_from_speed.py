"""
``orbital_period_from_speed`` (practice on Cambridge 0625 2026 May/June P42
11(b)). Numbers only.

The generator's answers are never trusted: the radius, the speed, the speed's
unit, the central body and the unit of the target are read off the card. The
period is found by walking the orbit (a many-sided polygon's perimeter over the
speed, not 2πr / v), and the target checked against it. The speed is checked to
be a real circular orbit's about the body the card names. Every setting is drawn
and checked; the source's numbers still give the mark scheme's answers; the
paper's family keeps the source's setting only; the carried mark follows each
setting's own divisor; and the F1 predicate is exercised both ways.
"""

import math
import re
from collections import Counter
from fractions import Fraction

import pytest
import sympy

from content.problems.orbital_period_from_speed import (
    SETTINGS,
    orbital_period_from_speed,
)
from content.problems.orbital_period_show import answers, orbital_period_show
from content.scope.orbital_period_from_speed import (
    orbital_period_from_speed_in_scope,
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
from tests.physics_card import numbers, sf
from worksheets.cards import MemoLine
from worksheets.conventions import CAMBRIDGE
from worksheets.templates.physics import template_orbital_period_from_speed

_SEEDS = range(400)
_ID = orbital_period_from_speed.id

# read independently of the generator: each central body's GM (m³/s²), how many
# of each speed unit one m/s is, and how many of the first unit are in the
# unit the target is shown in
_GM = {"Sun": 1.32712440018e20, "Jupiter": 1.266865319e17, "Earth": 3.986004418e14}
_PER_M_S = {"km/h": 3.6, "km/s": 0.001}
_IN_SHOWN = {"years": 24 * 365, "days": 24, "minutes": 60}


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {
                _ID: orbital_period_from_speed,
                orbital_period_show.id: orbital_period_show,
            }
        )
    )


def _card(seed):
    inst = _eng().instantiate(_ID, seed=seed)
    return inst, template_orbital_period_from_speed(inst.params, conv=CAMBRIDGE)


def _printed(card):
    """Radius, speed, target; the speed's unit, the body and the target's unit."""
    text = card.instruction
    r, v, target = numbers(text)
    (speed_unit,) = re.findall(r"km/[hs]\b", text)
    (body,) = {b for b in _GM if b in text}
    (shown_unit,) = {u for u in _IN_SHOWN if u in text}
    return r, v, target, speed_unit, body, shown_unit


def _solve(r, v, shown_unit, sides=200_000):
    """The period in the unit km over the speed gives, then in the unit shown:
    a 2n-gon's perimeter about the circle, as n grows."""
    perimeter = 2 * sides * float(r) * math.sin(math.pi / sides)
    first = perimeter / float(v)
    return first, first / _IN_SHOWN[shown_unit]


def test_every_setting_is_drawn_about_equally():
    seen = Counter(_eng().instantiate(_ID, seed=s).params["setting"] for s in _SEEDS)
    assert set(seen) == {s.name for s in SETTINGS}
    assert min(seen.values()) > len(_SEEDS) / len(SETTINGS) / 2, seen


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        r, v, target, _, _, shown_unit = _printed(card)
        first, second = _solve(r, v, shown_unit)
        assert float(inst.params["hours"]) == pytest.approx(first, rel=1e-9), seed
        assert float(inst.params["years"]) == pytest.approx(second, rel=1e-9), seed
        assert target == sf(Fraction(second), 3), seed


def test_every_speed_is_a_circular_orbit_about_the_named_body():
    for seed in _SEEDS:
        _, card = _card(seed)
        r, v, _, speed_unit, body, _ = _printed(card)
        circular = math.sqrt(_GM[body] / (float(r) * 1000)) * _PER_M_S[speed_unit]
        assert v == sf(Fraction(circular), 3), seed


def test_the_memo_shows_both_periods_in_the_cards_units():
    first_unit = {"km/h": "hours", "km/s": r"\text{s}"}
    for seed in _SEEDS:
        _, card = _card(seed)
        _, _, _, speed_unit, _, shown_unit = _printed(card)
        assert first_unit[speed_unit] in card.worked_steps[1], seed
        assert card.worked_steps[2].endswith(rf"\text{{{shown_unit}}}"), seed


def test_the_source_numbers_reproduce_its_answers():
    # 0625/42 11(b): 7.78 × 10⁸ km, 4.70 × 10⁴ km/h → 104 000 h, 11.87 years
    first, second = _solve(778_000_000, 47_000, "years")
    assert sf(Fraction(first), 3) == 104_000
    assert sf(Fraction(second), 4) == Fraction(1187, 100)


def test_the_papers_family_keeps_the_source_setting():
    eng = _eng()
    for seed in _SEEDS:
        params = eng.instantiate(orbital_period_show.id, seed=seed).params
        assert params["setting"] == "planet", seed


def _params(setting, r, v, units_per):
    v = sympy.Rational(v)
    return {"setting": setting, "r": r, "v": v, "units_per": units_per} | answers(
        r, v, units_per
    )


def _rate(params, *typed):
    chain = build_verifier_chain(orbital_period_from_speed.verifier_spec, params)
    return chain.rate(SolutionAttempt(steps=[SubmittedStep(x) for x in typed]))


_SOURCE = _params("planet", 778_000_000, 47_000, 8760)
# a satellite near the ISS's height: 6780 km, 7.67 km/s → 5554 s, 92.57 minutes
_SATELLITE = _params("satellite of the Earth", 6780, "7.67", 60)


@pytest.mark.parametrize(
    ("params", "typed", "marks"),
    [
        (_SOURCE, ("104000", "11.87"), 2),
        (_SOURCE, ("104000", "11.9"), 1),  # the target copied back earns nothing
        (_SOURCE, ("100000", "11.42"), 1),  # 100 000 / 8760, carried
        (_SATELLITE, ("5550", "92.57"), 2),
        (_SATELLITE, ("5554", "92.568"), 2),
        (_SATELLITE, ("5500", "91.67"), 1),  # 5500 / 60, carried
        (_SATELLITE, ("5550", "92.6"), 1),
        (_SATELLITE, ("5550", "1.543"), 1),  # divided by 3600: hours, not minutes
    ],
)
def test_marks_round_trip_through_the_verifier(params, typed, marks):
    assert _rate(params, *typed).marks_awarded == marks


def test_the_carried_step_divides_by_the_settings_unit():
    rating = _rate(_SATELLITE, "5500", "91.67")
    assert rating.steps[1].mistake_type is MistakeType.ca_correct


def test_the_memo_ticks_add_up_to_the_marks():
    for seed in _SEEDS:
        _, card = _card(seed)
        lines = [x for x in card.worked_steps if isinstance(x, MemoLine)]
        assert sum(x.engine for x in lines) == 2, seed
        assert sum(x.hand for x in lines) == 1, seed


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(_ID, seed=seed)
        assert orbital_period_from_speed_in_scope(inst) == [], seed


def _with(base, change):
    inst = _eng().instantiate(_ID, params=base)
    assert orbital_period_from_speed_in_scope(inst) == []
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


@pytest.mark.parametrize(
    ("base", "change", "reason"),
    [
        (_SOURCE, {"r": 49_900_000}, "radius"),
        (_SOURCE, {"r": 778_100_000}, "three figures"),
        (_SOURCE, {"v": sympy.Integer(48_000)}, "speed"),
        (_SOURCE, {"units_per": 24}, "divides"),
        (_SATELLITE, {"r": 6_570}, "radius"),
        (_SATELLITE, {"r": 42_300}, "radius"),
        (_SATELLITE, {"v": sympy.Rational(768, 100)}, "speed"),
        (_SATELLITE, {"setting": "moon of Jupiter"}, "radius"),
        (_SATELLITE, {"setting": "comet"}, "not one of"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(base, change, reason):
    reasons = orbital_period_from_speed_in_scope(_with(base, change))
    assert any(reason in r for r in reasons), reasons


@pytest.mark.parametrize(
    "base",
    [
        _params("moon of Jupiter", 128_000, "113000", 24),
        _params("moon of Jupiter", 1_880_000, "29600", 24),
        _params("satellite of the Earth", 6_580, "7.78", 60),
        _params("satellite of the Earth", 42_200, "3.07", 60),
    ],
)
def test_the_predicate_accepts_the_ranges_ends(base):
    inst = _eng().instantiate(_ID, params=base)
    assert orbital_period_from_speed_in_scope(inst) == []


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_orbital_period_from_speed
