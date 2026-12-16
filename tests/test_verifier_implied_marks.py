"""
``implies_earlier`` — a correct answer that carries the method marks before it.

Cambridge marks a correct answer with the question's full marks unless the scheme
says otherwise: the M ticks are implied by it. NSC does not, so the rule is opt-in
on the answer step. These pin that a correct answer raises the earlier steps of its
own part, that a wrong one leaves each earlier step its own marks, and that the
steps of another part, and a problem that does not opt in, are untouched.
"""

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    MistakeType,
    Problem,
    SolutionAttempt,
    SubmittedStep,
)


def _problem(implies=True, parts=("a", "a", "a")):
    steps = [
        {"kind": "symbolic_equality", "param_key": "m1", "part": parts[0]},
        {"kind": "symbolic_equality", "param_key": "m2", "part": parts[1]},
        {
            "kind": "symbolic_equality",
            "param_key": "answer",
            "marks_possible": 2,
            "part": parts[2],
            "implies_earlier": implies,
        },
    ]
    return Problem(
        id="im",
        type_id="im",
        name="im",
        artifact_type="practice",
        problem_spec=lambda rng: {"m1": 3, "m2": 5, "answer": 8},
        verifier_spec=steps,
    )


def _rate(problem, *answers):
    eng = Engine(registry=InMemoryRegistry({problem.id: problem}))
    inst = eng.instantiate(problem.id, seed=0)
    steps = [SubmittedStep(a) for a in answers]
    return inst.verifier.rate(SolutionAttempt(steps=steps))


def test_a_correct_answer_earns_the_method_marks_it_implies():
    r = _rate(_problem(), "0", "0", "8")
    assert r.marks_awarded == r.marks_possible == 4
    assert r.is_correct
    assert all(s.mistake_type == MistakeType.correct for s in r.steps)


def test_a_wrong_answer_leaves_each_method_mark_its_own():
    assert _rate(_problem(), "3", "0", "9").marks_awarded == 1
    assert _rate(_problem(), "3", "5", "9").marks_awarded == 2


def test_another_parts_steps_are_not_implied():
    r = _rate(_problem(parts=("a", "b", "b")), "0", "0", "8")
    assert [s.marks_awarded for s in r.steps] == [0, 1, 2]


def test_without_the_flag_each_step_is_marked_alone():
    assert _rate(_problem(implies=False), "0", "0", "8").marks_awarded == 2
