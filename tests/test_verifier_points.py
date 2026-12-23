"""The points verifier: explain items marked by ticking the memo's points. Points in
groups with a cap each ("any two of"), the step's marks capping the sum, and a point
that counts only with another. The cases follow the mark shapes of Cambridge
0625/42's explain items; numbers only, the points' words are ours."""

from __future__ import annotations

import pytest

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.exceptions import AttemptValidationError
from problem_instantiation_tool.points import PointsSpecError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    MistakeType,
    Problem,
    SolutionAttempt,
    SubmittedStep,
)

EVAPORATION = [
    "the more energetic molecules escape from the surface",
    "the molecules left behind have less kinetic energy on average",
    "a lower average kinetic energy is a lower temperature",
    "the liquid takes thermal energy from what it touches",
]


def _instance(groups: list[dict], marks: int):
    problem = Problem(
        id="explain_item",
        type_id="explain",
        name="An explain item",
        artifact_type="practice",
        problem_spec=lambda rng: {"points": groups},
        verifier_spec={"kind": "points", "marks_possible": marks},
    )
    engine = Engine(registry=InMemoryRegistry({"explain_item": problem}))
    return engine.instantiate("explain_item", seed=1)


def _rate(inst, ticks):
    rating = inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(value=ticks)]))
    step = rating.steps[0]
    return step.marks_awarded, step.mistake_type


@pytest.mark.parametrize(
    "ticks, marks",
    [([], 0), ([3], 1), ([0, 2], 2), ([0, 1, 2], 2), ([0, 1, 2, 3], 2)],
)
def test_any_two_of_four_caps_at_two(ticks, marks):
    got, kind = _rate(_instance([{"points": EVAPORATION, "cap": 2}], 2), ticks)
    assert got == marks
    assert (kind == MistakeType.correct) == (marks == 2)


def test_separate_points_each_earn_their_own_mark():
    groups = [
        {"points": ["the wave slows down on entering the glass"], "cap": 1},
        {"points": ["so it bends towards the normal"], "cap": 1},
    ]
    inst = _instance(groups, 2)
    assert _rate(inst, [1]) == (1, MistakeType.computation_error)
    assert _rate(inst, [0, 1]) == (2, MistakeType.correct)


def test_the_step_marks_cap_the_sum_of_the_groups():
    """Two groups of any-two, worth three: four points ticked earn three."""
    groups = [
        {"points": EVAPORATION[:3], "cap": 2},
        {"points": ["wind carries the vapour away", "a larger surface"], "cap": 2},
    ]
    inst = _instance(groups, 3)
    assert _rate(inst, [0, 1, 3, 4])[0] == 3
    assert _rate(inst, [0, 1])[0] == 2
    assert _rate(inst, [3])[0] == 1


def test_a_point_counts_only_with_the_point_it_needs():
    groups = [
        {
            "points": [
                "the rays converge after the lens",
                {"text": "they meet at the principal focus", "needs": 0},
            ],
            "cap": 2,
        }
    ]
    inst = _instance(groups, 2)
    assert _rate(inst, [1])[0] == 0
    assert _rate(inst, [0])[0] == 1
    assert _rate(inst, [0, 1])[0] == 2


def test_needs_follow_a_chain():
    groups = [
        {
            "points": ["a", {"text": "b", "needs": 0}, {"text": "c", "needs": 1}],
            "cap": 3,
        }
    ]
    inst = _instance(groups, 3)
    assert _rate(inst, [0, 2])[0] == 1  # c needs b, which isn't ticked
    assert _rate(inst, [0, 1, 2])[0] == 3


@pytest.mark.parametrize("ticks", [[4], [-1], [0, 0], ["0"], [True], 0, None, "0,1"])
def test_ticks_that_are_not_point_numbers_are_refused(ticks):
    inst = _instance([{"points": EVAPORATION, "cap": 2}], 2)
    with pytest.raises(AttemptValidationError):
        _rate(inst, ticks)


@pytest.mark.parametrize(
    "groups, marks",
    [
        ([], 1),
        ([{"points": [], "cap": 1}], 1),
        ([{"points": ["a", "b"], "cap": 3}], 2),
        ([{"points": ["a", "b"], "cap": 0}], 1),
        ([{"points": ["a", "b"], "cap": 1}], 2),  # caps can't reach the marks
        ([{"points": ["a", " "], "cap": 1}], 1),
        ([{"points": ["a"]}], 1),
        ([{"points": [{"text": "a", "needs": 0}], "cap": 1}], 1),
        ([{"points": ["a", {"text": "b", "needs": 5}], "cap": 1}], 1),
        (
            [
                {
                    "points": [{"text": "a", "needs": 1}, {"text": "b", "needs": 0}],
                    "cap": 2,
                }
            ],
            2,
        ),
    ],
)
def test_malformed_points_are_refused_when_built(groups, marks):
    with pytest.raises(PointsSpecError):
        _instance(groups, marks)


@pytest.mark.parametrize(
    ("points", "message"),
    [
        ([{"text": "a", "needs": 0}], "point 0 needs itself"),
        (["a", {"text": "b", "needs": 5}], "point 1 needs point 5, which isn't there"),
        (
            [{"text": "a", "needs": 1}, {"text": "b", "needs": 0}],
            "point 0's needs go round in a loop",
        ),
    ],
)
def test_a_bad_need_is_named_for_what_it_is(points, message):
    with pytest.raises(PointsSpecError, match=message):
        _instance([{"points": points, "cap": 1}], 1)
