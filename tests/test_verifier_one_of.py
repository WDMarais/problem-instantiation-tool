"""The ``one_of`` step kind: several whole numbers, any one of which is a full
answer."""

import pytest
import sympy

from problem_instantiation_tool.exceptions import OneOfSpecError
from problem_instantiation_tool.schemas import (
    MistakeType,
    SolutionAttempt,
    SubmittedStep,
)
from problem_instantiation_tool.verifier import build_verifier_chain


def _rate(canonical, typed):
    chain = build_verifier_chain(
        {"kind": "one_of", "marks_possible": 2}, {"answer": canonical}
    )
    (step,) = chain.rate(SolutionAttempt(steps=[SubmittedStep(typed)])).steps
    return step.marks_awarded, step.mistake_type


@pytest.mark.parametrize("typed", [3051, 3105, "3150", sympy.Integer(3051)])
def test_any_one_of_them_earns_every_mark(typed):
    assert _rate((3051, 3105, 3150), typed) == (2, MistakeType.correct)


@pytest.mark.parametrize("typed", [3015, 3501, 0, "", (3051, 3105), sympy.Dummy("x")])
def test_anything_else_earns_nothing(typed):
    assert _rate((3051, 3105, 3150), typed) == (0, MistakeType.computation_error)


@pytest.mark.parametrize("canonical", [(3051,), (), (5, 5), (1, 2.5), 3051, "35"])
def test_a_step_without_several_whole_numbers_is_refused(canonical):
    with pytest.raises(OneOfSpecError):
        _rate(canonical, 3051)
