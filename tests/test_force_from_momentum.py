"""
``force_from_momentum`` (practice on Cambridge 0625 2026 May/June P42 4(b)(i)).
Numbers only.

The generator's answer is never trusted: the mass, speed and time and their units
are read off the card, and the force found as the momentum lost per slice of the
stopping time over that slice, in kilograms and seconds. Every setting is drawn and
checked; the source's numbers still give the mark scheme's answer; the paper's
family keeps the source's setting only; and the F1 predicate is exercised both
ways."""

import re
from collections import Counter
from fractions import Fraction

import pytest

from content.problems.force_from_momentum import SETTINGS, force_from_momentum
from content.problems.impulse_resultant_force import impulse_resultant_force
from content.scope.force_from_momentum import force_from_momentum_in_scope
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
from worksheets.templates.physics import template_force_from_momentum

_SEEDS = range(400)
_ID = force_from_momentum.id

# how many kilograms, or seconds, one of each unit is: read apart from the code
_KG = {"g": Fraction(1, 1000), "kg": 1, "tonnes": 1000}
_S = {"ms": Fraction(1, 1000), "s": 1}


def _eng():
    source = impulse_resultant_force
    return Engine(
        registry=InMemoryRegistry({_ID: force_from_momentum, source.id: source})
    )


def _card(seed):
    inst = _eng().instantiate(_ID, seed=seed)
    return inst, template_force_from_momentum(inst.params, conv=CAMBRIDGE)


def _printed(card):
    """The mass, speed and time, each in kilograms, metres per second, seconds."""
    m, v, t = numbers(card.instruction)
    (m_unit,) = re.findall(r"[\d$] (g|kg|tonnes)\b", card.instruction)
    (t_unit,) = re.findall(r"[\d$] (ms|s) after", card.instruction)
    return m * _KG[m_unit], v, t * _S[t_unit]


def _solve(m, v, t, slices=50):
    """The force that, held for t, takes away the momentum mv: the momentum lost
    per slice of time over the slice."""
    return (m * v / slices) / (t / slices)


def test_every_setting_is_drawn_about_equally():
    seen = Counter(_eng().instantiate(_ID, seed=s).params["setting"] for s in _SEEDS)
    assert set(seen) == {s.name for s in SETTINGS}
    assert min(seen.values()) > len(_SEEDS) / len(SETTINGS) / 2, seen


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        assert inst.params["force"] == _solve(*_printed(card)), seed


def test_the_memo_ends_with_the_rounded_answer():
    for seed in _SEEDS:
        _, card = _card(seed)
        want = sf(_solve(*_printed(card)), 2)
        assert last_number(card.worked_steps[-1]) == want, seed


_CONVERTING = {"cricket catch", "ship berthing", "hammer"}


def test_the_memo_converts_at_most_one_given():
    for seed in _SEEDS:
        inst, card = _card(seed)
        converts = inst.params["setting"] in _CONVERTING
        assert len(card.worked_steps) == (3 if converts else 2), seed


def test_the_source_numbers_reproduce_its_answers():
    # 0625/42 4(b)(i): 55 kg, 4.6 m/s, 0.95 s → 266.3… N, marked 270
    assert sf(_solve(55, Fraction(46, 10), Fraction(95, 100)), 2) == 270


def test_the_papers_family_keeps_the_source_setting():
    eng = _eng()
    for seed in _SEEDS:
        params = eng.instantiate(impulse_resultant_force.id, seed=seed).params
        assert params["setting"] == "landing", seed


@pytest.mark.parametrize(
    ("typed", "marks"),
    [("870", 2), ("872.1", 2), ("865", 2), ("860", 0), ("0.87", 0), ("8.7e5", 0)],
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    # a hammer: 0.5 kg at 7.5 m/s, stopped in 4.3 ms → 872.09… N
    force = Fraction(1, 2) * Fraction(15, 2) / Fraction(43, 10_000)
    inst = _eng().instantiate(
        _ID,
        params={
            "setting": "hammer",
            "m": Fraction(1, 2),
            "v": Fraction(15, 2),
            "t": Fraction(43, 10),
            "force": force,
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
        assert force_from_momentum_in_scope(eng.instantiate(_ID, seed=seed)) == [], seed


def _with(change):
    inst = _eng().instantiate(_ID, seed=1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


_HALF, _TENTH = Fraction(1, 2), Fraction(1, 10)


@pytest.mark.parametrize(
    "change",
    [
        {"setting": "landing", "m": 39, "v": 2, "t": _HALF},
        {"setting": "landing", "m": 50, "v": 10, "t": _HALF},
        {"setting": "cricket catch", "m": 166, "v": 20, "t": _TENTH},
        {"setting": "cricket catch", "m": 150, "v": 20, "t": Fraction(21, 100)},
        {"setting": "crash test", "m": 805, "v": 10, "t": _TENTH},
        {"setting": "crash test", "m": 1000, "v": 10, "t": Fraction(115, 1000)},
        {"setting": "ship berthing", "m": 20_100, "v": _TENTH, "t": 10},
        {"setting": "ship berthing", "m": 5000, "v": Fraction(31, 100), "t": 10},
        {"setting": "hammer", "m": _HALF, "v": 5, "t": Fraction(51, 10)},
        {"setting": "hammer", "m": Fraction(32, 100), "v": 5, "t": 2},
        {"setting": "a comet", "m": 1, "v": 1, "t": 1},
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change):
    assert force_from_momentum_in_scope(_with(change))


@pytest.mark.parametrize(
    "change",
    [
        {"setting": "landing", "m": 90, "v": Fraction(99, 10), "t": _TENTH},
        {"setting": "cricket catch", "m": 140, "v": 35, "t": Fraction(1, 5)},
        {"setting": "crash test", "m": 2000, "v": 16, "t": Fraction(6, 100)},
        {"setting": "ship berthing", "m": 1000, "v": Fraction(3, 10), "t": 5},
        {"setting": "hammer", "m": Fraction(7, 10), "v": 3, "t": 1},
    ],
)
def test_the_predicate_accepts_the_grids_ends(change):
    assert force_from_momentum_in_scope(_with(change)) == []


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_force_from_momentum


def test_the_new_settings_ask_for_the_average_force():
    """Δp / t is the force averaged over the stop; the source's card keeps its own
    wording, as the paper does."""
    for seed in range(60):
        inst, card = _card(seed)
        averaged = "average resultant force" in card.instruction
        assert averaged == (inst.params["setting"] != "landing"), card.instruction
