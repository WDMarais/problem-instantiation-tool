"""
symbolic_equality's decimal fallback (generous-by-default numeric acceptance).

A numeric answer graded by ``symbolic_equality`` accepts a calculator decimal
(7.07 for √50) as well as any exact/equivalent surd form — matching how DBE
memos mark a numerically-correct answer. A problem that tests exact/surd form
sets ``require_exact_form`` to opt back into strict grading. Crucially, the
fallback never loosens grading of *expression* answers (m·x + c), which are not
float-able.
"""

import sympy

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    Problem,
    SolutionAttempt,
    SubmittedStep,
)

_x = sympy.Symbol("x")


def _problem(pid, canonical, spec_extra=None):
    spec = {"kind": "symbolic_equality", "marks_possible": 1, "param_key": "ans"}
    spec.update(spec_extra or {})
    return Problem(
        id=pid,
        type_id=pid,
        name=pid,
        artifact_type="practice",
        problem_spec=lambda rng: {"ans": canonical},
        verifier_spec=[spec],
    )


def _rate(problem, answer):
    eng = Engine(registry=InMemoryRegistry({problem.id: problem}))
    inst = eng.instantiate(problem.id, seed=0)
    attempt = SolutionAttempt(steps=[SubmittedStep(answer)])
    return inst.verifier.rate(attempt)


# --- generous default: surds -----------------------------------------------


def test_surd_accepts_exact_and_equivalent_and_decimal():
    prob = _problem("surd_generous", sympy.sqrt(50))
    for good in ("sqrt(50)", "5*sqrt(2)", "7.07", "7.0710678"):
        assert _rate(prob, good).marks_awarded == 1, good


def test_surd_rejects_a_too_coarse_decimal():
    prob = _problem("surd_coarse", sympy.sqrt(50))
    assert _rate(prob, "7.1").marks_awarded == 0  # 1-dp is outside tolerance
    assert _rate(prob, "7.2").marks_awarded == 0


# --- generous default: rationals -------------------------------------------


def test_rational_accepts_fraction_and_two_dp_decimal():
    prob = _problem("rat_generous", sympy.Rational(1, 3))
    for good in ("1/3", "0.33", "0.3333333"):
        assert _rate(prob, good).marks_awarded == 1, good
    assert _rate(prob, "0.3").marks_awarded == 0  # 1-dp too coarse


def test_two_places_of_an_exact_half_hundredth_score():
    # 7/40 = 0.175 rounds to 0.18, off by exactly 0.005; in floats the difference
    # is 0.0050000000000000044, which the bound must not refuse
    prob = _problem("rat_half", sympy.Rational(7, 40))
    for good in ("7/40", "0.175", "0.18"):
        assert _rate(prob, good).marks_awarded == 1, good
    assert _rate(prob, "0.19").marks_awarded == 0
    assert _rate(prob, "0.1801").marks_awarded == 0  # just past the bound
    # a point's coordinate gets the same room
    assert (
        _rate(
            _problem("pt_half", (sympy.Rational(7, 40), 1)), "(0.18, 1)"
        ).marks_awarded
        == 1
    )


# --- a whole number is exact ------------------------------------------------


def test_a_whole_answer_has_no_room():
    for whole in (3267, sympy.Integer(3267), sympy.sqrt(3267**2)):
        prob = _problem("whole", whole)
        for good in ("3267", "3267.00", "6534/2", 3267.0):
            assert _rate(prob, good).marks_awarded == 1, good
        for bad in ("3268", "3266", "3267.004", "3266.996", "-3267"):
            assert _rate(prob, bad).marks_awarded == 0, bad


def test_a_large_whole_answer_is_exact_past_a_floats_digits():
    prob = _problem("whole_big", 2**60)
    assert _rate(prob, str(2**60)).marks_awarded == 1
    assert _rate(prob, str(2**60 + 1)).marks_awarded == 0


def test_a_whole_answer_forgives_only_float_error():
    prob = _problem("whole_float", 3)
    assert _rate(prob, 0.1 * 30.000000000000004).marks_awarded == 1
    assert _rate(prob, 3.00001).marks_awarded == 0


def test_a_whole_answer_keeps_the_band_its_step_sets():
    prob = _problem("whole_band", 200, {"rel_tol": 0.005})
    assert _rate(prob, "201").marks_awarded == 1
    assert _rate(prob, "202").marks_awarded == 0


def test_a_point_is_exact_in_its_whole_coordinate_only():
    prob = _problem("pt_whole", (sympy.Rational(1, 3), 2000))
    assert _rate(prob, "(0.33, 2000)").marks_awarded == 1
    assert _rate(prob, "(0.33, 2001)").marks_awarded == 0


def test_a_carried_whole_answer_is_exact_too():
    specs = [
        {"kind": "symbolic_equality", "param_key": "a"},
        {
            "kind": "symbolic_equality",
            "param_key": "b",
            "depends_on": [0],
            "symbolic_expr": "100*step0_result",
        },
    ]
    prob = Problem(
        id="whole_carried",
        type_id="whole_carried",
        name="whole_carried",
        artifact_type="practice",
        problem_spec=lambda rng: {"a": 40, "b": 4000},
        verifier_spec=specs,
    )
    inst = Engine(registry=InMemoryRegistry({prob.id: prob})).instantiate(
        prob.id, seed=0
    )

    def marks(*answers):
        steps = [SubmittedStep(a) for a in answers]
        return inst.verifier.rate(SolutionAttempt(steps=steps)).marks_awarded

    assert marks("40", "4000") == 2
    assert marks("40", "4001") == 1
    assert marks("41", "4100") == 1  # carried from the slip
    assert marks("41", "4101") == 0


# --- expression answers stay strict ----------------------------------------


def test_expression_answer_is_not_loosened():
    prob = _problem("expr_strict", 2 * _x + 3)
    assert _rate(prob, 2 * _x + 3).marks_awarded == 1  # exact expression
    assert _rate(prob, sympy.expand((2 * _x + 3) * 1)).marks_awarded == 1  # equiv form
    assert _rate(prob, "5.01").marks_awarded == 0  # a bare number is not the line
    assert _rate(prob, 2 * _x + 3.0001).marks_awarded == 0  # wrong intercept


# --- require_exact_form opts out (the surd-form variant) --------------------


def test_require_exact_form_rejects_decimal_but_keeps_surds():
    prob = _problem("surd_strict", sympy.sqrt(50), {"require_exact_form": True})
    assert _rate(prob, "sqrt(50)").marks_awarded == 1
    assert _rate(prob, "5*sqrt(2)").marks_awarded == 1  # any exact form still ok
    assert _rate(prob, "7.07").marks_awarded == 0  # decimal now loses the mark
    assert _rate(prob, "7.0710678").marks_awarded == 0


def test_require_exact_form_rejects_typed_decimals_of_a_fraction():
    prob = _problem("rat_strict", sympy.Rational(1, 3), {"require_exact_form": True})
    assert _rate(prob, "1/3").marks_awarded == 1
    for typed in ("0.33", "0.333", "0.3333333", "0.3333333333333333"):
        assert _rate(prob, typed).marks_awarded == 0, typed


def test_require_exact_form_keeps_a_decimal_that_is_the_fraction():
    prob = _problem(
        "rat_strict_quarter", sympy.Rational(-1, 4), {"require_exact_form": True}
    )
    assert _rate(prob, "-0.25").marks_awarded == 1


def test_require_exact_form_quirk_a_python_float_at_full_precision_passes():
    # sympy compares a Float to a fraction at the Float's own 53 bits, so the
    # double nearest 1/3 equals 1/3. Nobody types a Python float; only test code
    # submits one, so tests hand the grader strings (tests/answer_entry.py).
    prob = _problem(
        "rat_strict_float", sympy.Rational(1, 3), {"require_exact_form": True}
    )
    assert _rate(prob, 1 / 3).marks_awarded == 1


# --- points: the fallback applies coordinate by coordinate ------------------

_POINT = (sympy.Rational(19, 8), -3)


def test_point_accepts_exact_and_decimal_coordinates():
    prob = _problem("point_generous", _POINT)
    for good in ("(19/8, -3)", "(2.375, -3)", "(2.38, -3)", "(2.375, -3.0)"):
        assert _rate(prob, good).marks_awarded == 1, good


def test_point_rejects_a_wrong_or_coarse_coordinate():
    prob = _problem("point_wrong", _POINT)
    for bad in ("(2.4, -3)", "(2.375, 3)", "(-3, 2.375)", "(2.375,)", "2.375"):
        assert _rate(prob, bad).marks_awarded == 0, bad
    assert _rate(prob, "(2.375, -3, 0)").marks_awarded == 0


def test_point_with_require_exact_form_takes_only_exact_coordinates():
    prob = _problem("point_strict", _POINT, {"require_exact_form": True})
    assert _rate(prob, "(19/8, -3)").marks_awarded == 1
    assert _rate(prob, "(2.38, -3)").marks_awarded == 0


def test_a_symbolic_coordinate_stays_strict():
    # each coordinate on its own terms: the number takes a decimal, the
    # expression does not loosen
    prob = _problem("point_symbolic", (2 * _x, sympy.Rational(1, 3)))
    assert _rate(prob, "(2*x, 0.33)").marks_awarded == 1
    assert _rate(prob, "(2.001*x, 1/3)").marks_awarded == 0


# --- explicit tolerance overrides the generous default ----------------------


def test_explicit_tolerance_widens_acceptance():
    prob = _problem("surd_wide", sympy.sqrt(50), {"tolerance": 0.1})
    assert _rate(prob, "7.1").marks_awarded == 1  # now inside the wider band


def test_far_wrong_number_still_zero():
    prob = _problem("surd_far", sympy.sqrt(50))
    assert _rate(prob, "8").marks_awarded == 0
    assert _rate(prob, "6.9").marks_awarded == 0


def test_zero_never_scores_for_an_answer_that_is_not_zero():
    # 0.00 is two places of 0.004, but it says the event can't happen
    prob = _problem("tiny_probability", sympy.Rational(1, 250))
    for bad in ("0", "0.00", "0.0"):
        assert _rate(prob, bad).marks_awarded == 0, bad
    assert _rate(prob, "0.004").marks_awarded == 1
    assert _rate(_problem("real_zero", sympy.Integer(0)), "0.00").marks_awarded == 1


def test_a_point_written_the_sa_way_scores():
    # (19/8; -3), and with a decimal comma (2,375; -3)
    prob = _problem("point_semicolon", _POINT)
    for good in ("(19/8; -3)", "(2,375; -3)", "(2.375; -3)", "(2,38; -3)"):
        assert _rate(prob, good).marks_awarded == 1, good
    for bad in ("(2,4; -3)", "(-3; 2,375)"):
        assert _rate(prob, bad).marks_awarded == 0, bad
