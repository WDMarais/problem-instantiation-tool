"""The simulated student and a run of routes (numbers only)."""

from __future__ import annotations

import pytest
import sympy

from problem_instantiation_tool.model import same
from srs import simulate
from srs.items import item_skills
from srs.schedule import DayConfig
from srs.simulate import Student, attempt, report, run, wrong


@pytest.mark.parametrize(
    "value,expected",
    [
        (3, 3),
        (3, 4),  # one bump would land on the model's value
        (2.5, 2.5),
        (sympy.Rational(7, 3), sympy.Rational(7, 3)),
        ((1, 2), (1, 2)),
        ({"a": 1, "m": 2}, {"a": 1, "m": 2}),
        (sympy.Interval(1, 3, right_open=True), sympy.Interval(1, 3, right_open=True)),
        (sympy.Union(sympy.Interval(-5, 0), sympy.FiniteSet(3)), sympy.EmptySet),
        # runs to ∞ both ways, so one more point far out is no change
        (
            sympy.Union(sympy.Interval(-sympy.oo, -4), sympy.Interval(-1, sympy.oo)),
            sympy.Union(sympy.Interval(-sympy.oo, -4), sympy.Interval(-1, sympy.oo)),
        ),
        (frozenset({1, 5}), frozenset({1, 5})),
        ("reflect_in_y_axis", "reflect_in_y_axis"),
    ],
)
def test_a_wrong_value_differs_from_both(value, expected):
    w = wrong(value, expected)
    assert not same(w, value) and not same(w, expected)


def _student(chances: dict[str, float], default: float) -> Student:
    s = Student("t")
    s.chance = lambda skill, day: chances.get(skill, default)  # type: ignore
    return s


def test_a_student_who_gets_everything_right_gives_only_passes():
    key = "hyperbola_properties/AA'"
    ev = attempt(_student({}, 1.0), key, seed=3, day=0)
    assert {e.status for e in ev} == {"correct"}
    assert {e.skill for e in ev} == set(item_skills(key))


def test_a_wrong_first_move_then_right_ones_is_follow_through():
    key = "arith_seq_find_term/term"
    ev = attempt(_student({"sequences.common_difference": 0.0}, 1.0), key, 3, 0)
    status = {e.skill: e.status for e in ev}
    assert status == {
        "sequences.common_difference": "wrong",
        "sequences.arith_term": "follow_through",
    }


def test_practice_is_recorded_once_a_day():
    s = Student("t")
    attempt(s, "arith_seq_find_term/term", 3, 0)
    attempt(s, "arith_seq_nth_term_formula/general_term", 4, 0)
    assert s.practice["sequences.common_difference"] == [0]


def test_chance_rises_with_practice_and_fades_with_time():
    s = Student("t")
    first = s.chance("x", 0)
    s.practice["x"] = [0, 1, 2]
    assert s.chance("x", 3) > first
    assert s.chance("x", 40) < s.chance("x", 3)


def test_a_week_is_deterministic_and_keeps_to_the_day_size():
    config = DayConfig(max_items=4, new_items=2)
    days = run("t", 7, config)
    assert report(days) == report(run("t", 7, config))
    assert all(len(d.route.items) <= 4 for d in days)
    assert all(len(d.route.new) <= 2 for d in days)
    assert days[0].route.new and not days[0].route.reviews
    assert any(d.route.reviews for d in days[1:])


def test_a_kind_it_cannot_get_wrong_is_loud():
    with pytest.raises(simulate.CannotPerturbError):
        wrong(object(), 1)
