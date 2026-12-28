"""The ``ratio`` step kind: whole numbers a : b in lowest terms, in order. An equal
ratio left uncancelled is told apart from a wrong one, but earns nothing; text is
read by a pattern and never evaluated."""

import pytest

from problem_instantiation_tool.ratios import (
    RatioReadError,
    RatioSpecError,
    read_ratio,
)
from problem_instantiation_tool.schemas import (
    MistakeType,
    SolutionAttempt,
    SubmittedStep,
)
from problem_instantiation_tool.verifier import build_verifier_chain
from worksheets.grading import (
    LIMITS,
    UnreadableValueError,
    ValueOverLimitError,
    read_ratio_value,
)


def _rate(canonical, typed):
    chain = build_verifier_chain(
        {"kind": "ratio", "marks_possible": 2}, {"answer": canonical}
    )
    (step,) = chain.rate(SolutionAttempt(steps=[SubmittedStep(typed)])).steps
    return step.marks_awarded, step.mistake_type


@pytest.mark.parametrize(
    "typed",
    [
        "3 : 4",
        "3:4",
        " 3 :4 ",
        "3 \u2236 4",
        "3\uff1a4",
        "90 : 120 = 3 : 4",
        (3, 4),
        [3, 4],
    ],
)
def test_the_lowest_terms_earn_the_marks(typed):
    assert _rate((3, 4), typed) == (2, MistakeType.correct)


@pytest.mark.parametrize("typed", ["6 : 8", "90 : 120", (30, 40)])
def test_an_uncancelled_ratio_is_the_wrong_form(typed):
    assert _rate((3, 4), typed) == (0, MistakeType.semantic_error)


@pytest.mark.parametrize(
    "typed", ["4 : 3", "3 : 5", "3 : 4 : 5", "3/4", "0.75", "0 : 4", "-3 : -4", "", 3]
)
def test_anything_else_is_wrong(typed):
    assert _rate((3, 4), typed) == (0, MistakeType.computation_error)


def test_three_parts_are_graded_the_same_way():
    assert _rate((2, 3, 5), "2 : 3 : 5") == (2, MistakeType.correct)
    assert _rate((2, 3, 5), "4 : 6 : 10") == (0, MistakeType.semantic_error)
    assert _rate((2, 3, 5), "4 : 6 : 5") == (0, MistakeType.computation_error)


@pytest.mark.parametrize("canonical", [(6, 8), (3,), (0, 1), (3, 4.5), "three"])
def test_a_step_whose_own_answer_is_not_in_lowest_terms_is_refused(canonical):
    with pytest.raises(RatioSpecError):
        _rate(canonical, "3 : 4")


@pytest.mark.parametrize("typed", ["1.5 : 2", "a : b", "3 :", ": 4", "3 4", None, 0.75])
def test_text_that_is_not_a_ratio_is_not_read(typed):
    with pytest.raises(RatioReadError):
        read_ratio(typed)


def test_the_typed_door_keeps_the_limits():
    assert read_ratio_value("3 : 4") == (3, 4)
    with pytest.raises(UnreadableValueError):
        read_ratio_value("__import__('os')")
    with pytest.raises(UnreadableValueError):
        read_ratio_value(0.75)
    with pytest.raises(ValueOverLimitError):
        read_ratio_value("1 : " + "9" * (LIMITS["digits"] + 1))
    with pytest.raises(ValueOverLimitError):
        read_ratio_value("1 : 1" + " " * LIMITS["length"])
