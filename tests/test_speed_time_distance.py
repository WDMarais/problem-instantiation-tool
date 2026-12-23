"""
``speed_time_distance`` (practice on Cambridge 0625 2026 May/June P42 1(a)(ii)).
Numbers only.

The generator's answers are never trusted: t and v are read off the card, and the
distance found by summing the speed over thin slices of the straight line, not by
½tv. Every setting is drawn and checked; the source's numbers still give the mark
scheme's answer; the paper's family keeps the source's setting only; and the F1
predicate is exercised both ways."""

from collections import Counter
from fractions import Fraction

import pytest

from content.problems.speed_time_distance import SETTINGS, speed_time_distance
from content.problems.vt_graph_distance import vt_graph_distance
from content.scope.speed_time_distance import speed_time_distance_in_scope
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
from worksheets.templates.physics import template_speed_time_distance

_SEEDS = range(400)
_ID = speed_time_distance.id


def _eng():
    return Engine(
        registry=InMemoryRegistry(
            {_ID: speed_time_distance, vt_graph_distance.id: vt_graph_distance}
        )
    )


def _card(seed):
    inst = _eng().instantiate(_ID, seed=seed)
    return inst, template_speed_time_distance(inst.params, conv=CAMBRIDGE)


def _printed(card):
    v, t, _zero, t_again = numbers(card.instruction)
    assert t == t_again
    return t, v


def _solve(t, v, slices=1000):
    """The distance as a sum of speed × time over slices (midpoints: exact for
    a straight line)."""
    dt = Fraction(t, slices)
    return sum(v * (i + Fraction(1, 2)) / slices * dt for i in range(slices))


def test_every_setting_is_drawn_about_equally():
    seen = Counter(_eng().instantiate(_ID, seed=s).params["setting"] for s in _SEEDS)
    assert set(seen) == {s.name for s in SETTINGS}
    assert min(seen.values()) > len(_SEEDS) / len(SETTINGS) / 2, seen


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        inst, card = _card(seed)
        assert inst.params["distance"] == _solve(*_printed(card)), seed


def test_the_memo_ends_with_the_rounded_answer():
    for seed in _SEEDS:
        _, card = _card(seed)
        want = sf(_solve(*_printed(card)), 2)
        assert last_number(card.worked_steps[-1]) == want, seed


def test_the_card_names_what_moves():
    for seed in _SEEDS:
        inst, card = _card(seed)
        assert inst.params["vehicle"] in card.instruction, seed


def test_the_graph_numbers_t_and_v():
    for seed in _SEEDS:
        _, card = _card(seed)
        t, v = _printed(card)
        assert f">{t}<" in card.graph_svg and f">{v}<" in card.graph_svg, seed


def test_the_source_numbers_reproduce_its_answers():
    # 0625/42 1(a)(ii): 18 s, 14 m/s → 126 m, marked 130
    assert sf(_solve(18, 14), 2) == 130


def test_the_papers_family_keeps_the_source_setting():
    eng = _eng()
    for seed in _SEEDS:
        params = eng.instantiate(vt_graph_distance.id, seed=seed).params
        assert params["setting"] == "road", seed


@pytest.mark.parametrize(
    ("typed", "marks"), [("1600", 2), ("1575", 2), ("1550", 2), ("1500", 0)]
)
def test_marks_round_trip_through_the_verifier(typed, marks):
    # an aircraft: 70 m/s at 45 s → 1575 m, 1600 to 2 sf
    inst = _eng().instantiate(
        _ID,
        params={
            "setting": "aircraft",
            "t": 45,
            "v": 70,
            "vehicle": "aircraft",
            "distance": Fraction(45 * 70, 2),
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
        assert speed_time_distance_in_scope(eng.instantiate(_ID, seed=seed)) == []


def _with(change):
    inst = _eng().instantiate(_ID, seed=1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


@pytest.mark.parametrize(
    "change",
    [
        {"setting": "road", "vehicle": "car", "t": 4, "v": 10},
        {"setting": "road", "vehicle": "car", "t": 10, "v": 31},
        {"setting": "road", "vehicle": "cheetah", "t": 10, "v": 10},
        {"setting": "cyclist", "vehicle": "cyclist", "t": 10, "v": 11},
        {"setting": "sprinter", "vehicle": "sprinter", "t": 7, "v": 9},
        {"setting": "cheetah", "vehicle": "cheetah", "t": 3, "v": 14},
        {"setting": "aircraft", "vehicle": "aircraft", "t": 30, "v": 86},
        {"setting": "aircraft", "vehicle": "aircraft", "t": 30.5, "v": 70},
        {"setting": "lift", "vehicle": "lift", "t": 2, "v": 2},
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change):
    assert speed_time_distance_in_scope(_with(change))


@pytest.mark.parametrize(
    "change",
    [
        {"setting": "road", "vehicle": "bus", "t": 30, "v": 5},
        {"setting": "cyclist", "vehicle": "cyclist", "t": 25, "v": 4},
        {"setting": "sprinter", "vehicle": "sprinter", "t": 3, "v": 11},
        {"setting": "cheetah", "vehicle": "cheetah", "t": 2, "v": 25},
        {"setting": "aircraft", "vehicle": "aircraft", "t": 45, "v": 60},
    ],
)
def test_the_predicate_accepts_the_ranges_ends(change):
    assert speed_time_distance_in_scope(_with(change)) == []


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[_ID].template is template_speed_time_distance
