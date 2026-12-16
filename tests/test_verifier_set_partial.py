"""
``set_partial`` — how a set answer earns part marks.

The default ("per_element") gives a mark per right element, so two right of three
earn both marks of a 2-mark set. Cambridge's "B1 for 2 correct" takes a mark off
per error instead, opt-in as "mark_off_per_error": a value wrong in place of a
right one is one error, a missing value one, an extra value one. An unknown rule
raises when the step is built.
"""

import pytest

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.exceptions import SetPartialRuleError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import Problem, SolutionAttempt, SubmittedStep

_ANSWER = frozenset({-14, -5, 1})


def _problem(rule=None, marks=2):
    step = {"kind": "set_equality", "marks_possible": marks, "param_key": "answer"}
    if rule is not None:
        step["set_partial"] = rule
    return Problem(
        id="sp",
        type_id="sp",
        name="sp",
        artifact_type="practice",
        problem_spec=lambda rng: {"answer": _ANSWER},
        verifier_spec=[step],
    )


def _marks(problem, answer):
    eng = Engine(registry=InMemoryRegistry({problem.id: problem}))
    inst = eng.instantiate(problem.id, seed=0)
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(answer)])
    ).marks_awarded


@pytest.mark.parametrize(
    ("answer", "marks"),
    [
        ({-14, -5, 1}, 2),
        ({-14, -5, 7}, 1),  # one wrong in place of a right one
        ({-14, -5}, 1),  # one missing
        ({-14, -5, 1, 7}, 1),  # one extra
        ({-14, 4, 7}, 0),  # two wrong
        ({-14}, 0),  # two missing
        ({-14, -5, 1, 7, 8}, 0),  # two extra
        (set(), 0),
    ],
)
def test_a_mark_off_per_error(answer, marks):
    assert _marks(_problem("mark_off_per_error"), answer) == marks


def test_the_default_still_counts_right_elements():
    # unchanged: two right of three earn both marks of a 2-mark step
    assert _marks(_problem(), {-14, -5, 7}) == 2
    assert _marks(_problem("per_element"), {-14, -5, 7}) == 2


def test_a_one_mark_step_is_lost_at_the_first_error():
    assert _marks(_problem("mark_off_per_error", marks=1), {-14, -5}) == 0


def test_an_unknown_rule_raises_when_built():
    with pytest.raises(SetPartialRuleError):
        _marks(_problem("generous"), set(_ANSWER))
