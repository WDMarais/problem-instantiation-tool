"""
A typed degree sign is read as nothing: "40°" is the number 40.

Angle answers are written with the sign on paper and in the memo, so a student
types it too. Before this, "40°" failed to parse, fell back to a bare Symbol and
scored 0, while "40" scored. The sign is dropped (° and the look-alike º) before
parsing, for numbers, expressions and set elements alike; nothing else changes.
"""

import sympy

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import Problem, SolutionAttempt, SubmittedStep

_x = sympy.Symbol("x")


def _problem(pid, kind, canonical):
    return Problem(
        id=pid,
        type_id=pid,
        name=pid,
        artifact_type="practice",
        problem_spec=lambda rng: {"ans": canonical},
        verifier_spec=[{"kind": kind, "marks_possible": 1, "param_key": "ans"}],
    )


def _rate(problem, answer):
    eng = Engine(registry=InMemoryRegistry({problem.id: problem}))
    inst = eng.instantiate(problem.id, seed=0)
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(answer)]))


def test_a_whole_angle_scores_with_or_without_the_sign():
    prob = _problem("deg_whole", "symbolic_equality", sympy.Integer(40))
    for good in ("40", "40°", "40 °", " 40° ", "40º", "40.0°"):
        assert _rate(prob, good).marks_awarded == 1, good


def test_the_sign_does_not_rescue_a_wrong_value():
    prob = _problem("deg_wrong", "symbolic_equality", sympy.Integer(40))
    for bad in ("41°", "4°0", "°"):
        assert _rate(prob, bad).marks_awarded == 0, bad


def test_a_decimal_angle_scores_with_the_sign():
    prob = _problem("deg_decimal", "symbolic_equality", sympy.Rational(105, 2))
    assert _rate(prob, "52.5°").marks_awarded == 1


def test_an_expression_answer_reads_through_the_sign():
    prob = _problem("deg_expr", "symbolic_equality", 90 - _x)
    assert _rate(prob, "90° - x").marks_awarded == 1
    assert _rate(prob, "90° + x").marks_awarded == 0


def test_a_set_element_reads_through_the_sign():
    prob = _problem("deg_set", "set_equality", frozenset({sympy.Integer(40)}))
    assert _rate(prob, "40°").marks_awarded == 1
