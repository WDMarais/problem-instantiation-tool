"""The choices verifier: items answered by tapping. One blank per place a student
picks, marks per right pick or by thresholds, and the list rule on a blank that
takes several picks (a wrong pick cancels a right one). The cases follow the marks
of Cambridge 0625/42's recall items; numbers only, the words are ours."""

from __future__ import annotations

import pytest

from problem_instantiation_tool.choices import (
    Blank,
    ChoiceSpecError,
    count_right,
    marks_for,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.exceptions import AttemptValidationError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    MistakeType,
    Problem,
    SolutionAttempt,
    SubmittedStep,
)

QUANTITIES = ["acceleration", "electric field strength", "energy", "mass", "time"]
VECTORS = ["acceleration", "electric field strength", "weight"]


def _instance(blanks: list[dict], marks: int, **spec):
    problem = Problem(
        id="tap_item",
        type_id="recall",
        name="A tap item",
        artifact_type="practice",
        problem_spec=lambda rng: {"blanks": blanks},
        verifier_spec={"kind": "choices", "marks_possible": marks, **spec},
    )
    engine = Engine(registry=InMemoryRegistry({"tap_item": problem}))
    return engine.instantiate("tap_item", seed=1)


def _rate(inst, picks):
    rating = inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(value=picks)]))
    step = rating.steps[0]
    return step.marks_awarded, step.mistake_type


def _underline():
    """Underline every vector: one multi blank, B2, or B1 for 2 correct."""
    blank = {
        "options": QUANTITIES + ["weight"],
        "accepted": VECTORS,
        "multi": True,
    }
    return _instance([blank], 2, thresholds=[2, 3])


@pytest.mark.parametrize(
    "picks, marks",
    [
        (VECTORS, 2),
        (VECTORS[:2], 1),
        (VECTORS + ["mass"], 1),  # an extra wrong pick cancels a right one
        (VECTORS[:2] + ["mass"], 0),
        (["energy", "mass", "time"], 0),
        ([], 0),
    ],
)
def test_a_list_pick_follows_the_list_rule(picks, marks):
    got, kind = _rate(_underline(), [picks])
    assert got == marks
    assert (kind == MistakeType.correct) == (marks == 2 and len(picks) == 3)


def test_each_gap_earns_its_own_mark():
    """Three gaps, a mark each: a wrong word costs only its own."""
    gaps = [
        {"options": ["current", "voltage", "charge"], "accepted": ["current"]},
        {"options": ["magnet", "coil", "cone"], "accepted": ["magnet"]},
        {"options": ["air", "vacuum", "cone"], "accepted": ["air"]},
    ]
    inst = _instance(gaps, 3)
    assert _rate(inst, ["current", "magnet", "air"]) == (3, MistakeType.correct)
    assert _rate(inst, ["current", "coil", "air"])[0] == 2
    assert _rate(inst, [None, None, "air"])[0] == 1


def test_a_gap_may_accept_any_of_several():
    blank = {
        "options": ["radon", "cosmic rays", "the Moon", "radio waves"],
        "accepted": ["radon", "cosmic rays"],
    }
    inst = _instance([blank], 1)
    assert _rate(inst, ["cosmic rays"]) == (1, MistakeType.correct)
    assert _rate(inst, ["radio waves"])[0] == 0


def test_a_match_earns_b1_for_one_or_two_and_b2_for_all():
    """Three statements to place (one given): B2, or B1 for 1 or 2 correct."""
    times = ["8.3 minutes", "24 hours", "1 month"]
    gaps = [{"options": times, "accepted": [t]} for t in times]
    inst = _instance(gaps, 2, thresholds=[1, 3])
    assert _rate(inst, times)[0] == 2
    assert _rate(inst, [times[0], times[2], times[1]])[0] == 1
    assert _rate(inst, [times[1], times[2], times[0]])[0] == 0


def test_a_group_of_gaps_shares_one_mark():
    """Three marks over five gaps: a pair earns its mark only with both right, as
    0625/42 8(b)(ii) is marked."""
    gaps = [{"options": ["a", "b"], "accepted": ["a"]} for _ in range(5)]
    inst = _instance(gaps, 3, groups=[[0, 1], [2, 3], [4]])
    assert _rate(inst, ["a"] * 5) == (3, MistakeType.correct)
    assert _rate(inst, ["a", "b", "a", "a", "a"]) == (2, MistakeType.computation_error)
    assert _rate(inst, ["a", "b", "b", "a", "a"])[0] == 1  # two halves earn nothing
    assert _rate(inst, ["a", None, None, "a", None])[0] == 0
    with pytest.raises(AttemptValidationError):
        _rate(inst, ["a"] * 4)


_TWO_GAPS = [{"options": ["a", "b"], "accepted": ["a"]}] * 2


@pytest.mark.parametrize(
    "marks, spec",
    [
        (1, {"groups": [[0]]}),  # a gap in no group
        (2, {"groups": [[0, 1], [1]]}),  # a gap in two
        (2, {"groups": [[0, 1]]}),  # one group, two marks
        (2, {"groups": [[0, 1], []]}),  # an empty group earns for nothing
        (1, {"groups": [[0, 1]], "thresholds": [2]}),  # two rules
    ],
)
def test_malformed_groups_are_refused_when_built(marks, spec):
    with pytest.raises(ChoiceSpecError):
        _instance(_TWO_GAPS, marks, **spec)


def test_picks_that_do_not_fit_the_blanks_are_refused():
    inst = _underline()
    with pytest.raises(AttemptValidationError):
        _rate(inst, [["gravity"]])  # not an option
    with pytest.raises(AttemptValidationError):
        _rate(inst, [VECTORS, VECTORS])  # one blank, two answers
    single = _instance([{"options": ["a", "b"], "accepted": ["a"]}], 1)
    with pytest.raises(AttemptValidationError):
        _rate(single, [["a", "b"]])  # several picks on a single blank


@pytest.mark.parametrize(
    "blanks, marks, spec",
    [
        ([{"options": ["a", "b"], "accepted": ["c"]}], 1, {}),  # accepts unoffered
        ([{"options": ["a", "b"], "accepted": []}], 1, {}),  # accepts nothing
        ([{"options": ["a", "b"], "accepted": ["a"]}], 2, {}),  # 2 marks, 1 pick
        ([{"options": ["a", "b"], "accepted": ["a"]}], 1, {"thresholds": [1, 2]}),
        (
            [{"options": ["a", "b", "c"], "accepted": ["a", "b"], "multi": True}],
            2,
            {"thresholds": [2, 1]},
        ),  # not rising
    ],
)
def test_a_malformed_step_is_refused_when_built(blanks, marks, spec):
    with pytest.raises(ChoiceSpecError):
        _instance(blanks, marks, **spec)


def test_the_count_and_the_marks_apart():
    blank = Blank(options=("a", "b", "c", "d"), accepted=frozenset("ab"), multi=True)
    assert count_right([blank], [["a", "b", "c", "d"]]) == 0
    assert count_right([blank], [["a", "c"]]) == 0
    assert marks_for(5, 3, None) == 3
    assert marks_for(2, 2, (2, 3)) == 1
