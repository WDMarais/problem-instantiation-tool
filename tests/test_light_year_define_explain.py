"""
``light_year_define_explain`` (0625 2026 May/June P42 11(c)(i)): define a
light-year in words.

The memo is checked to give a light-year as a distance, the one light covers in
a year, in words. The engine marks the one point for the one mark. The F1
predicate is exercised both ways. Numbers only: the words are ours.
"""

import pytest

from content.problems.light_year_define_explain import light_year_define_explain
from content.scope.light_year_define_explain import (
    light_year_define_explain_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.points import PointsSpecError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.items import Explain

P = light_year_define_explain


def _eng():
    return Engine(registry=InMemoryRegistry({P.id: P}))


def _card(params):
    from worksheets.generate import PROBLEMS

    return PROBLEMS[P.id].template(params)


def test_the_memo_gives_a_light_year_as_a_distance():
    card = _card(_eng().instantiate(P.id, seed=1).params)
    assert card.instruction == "Define a light-year, in words."
    assert isinstance(card.response, Explain)
    (point,) = (str(line).lower() for line in card.worked_steps)
    # a distance: how far light goes, in the vacuum of space, in one year
    assert "distance" in point and "light travels" in point and "one year" in point


@pytest.mark.parametrize(("ticks", "marks"), [([], 0), ([0], 1)])
def test_the_point_earns_the_mark(ticks, marks):
    inst = _eng().instantiate(P.id, seed=1)
    attempt = SolutionAttempt(steps=[SubmittedStep(value=ticks)])
    assert inst.verifier.rate(attempt).marks_awarded == marks


@pytest.mark.parametrize("seed", range(20))
def test_every_seed_is_the_one_item_and_in_scope(seed):
    inst = _eng().instantiate(P.id, seed=seed)
    assert inst.params == _eng().instantiate(P.id, seed=0).params
    assert light_year_define_explain_in_scope(inst) == []


def _broken(points):
    return _eng().instantiate(P.id, params={"points": points})


@pytest.mark.parametrize(
    "points",
    [
        [{"points": ["The time light takes to travel a long distance."], "cap": 1}],
        [
            {
                "points": ["The distance light travels in one year: 9.5 × 10¹⁵ m."],
                "cap": 1,
            }
        ],
        [{"points": ["The distance light travels in one second."], "cap": 1}],
        [{"points": ["The distance light travels.", "In one year."], "cap": 1}],
        [
            {"points": ["The distance that light travels in one year."], "cap": 1},
            {"points": ["Through space."], "cap": 1},
        ],
    ],
)
def test_ill_posed_draws_are_out_of_scope(points):
    assert light_year_define_explain_in_scope(_broken(points)) != []


def test_a_cap_past_the_points_is_refused_by_the_engine():
    with pytest.raises(PointsSpecError):
        _broken([{"points": ["a"], "cap": 2}])
