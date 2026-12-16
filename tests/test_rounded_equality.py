"""
The ``rounded_equality`` step: Cambridge's accuracy rule (3 significant figures,
angles to 1 decimal place, or what the question names) and its mark schemes'
"the rounded value or a range of more accurate values". Numbers only: the
specimen's ranges, 49.4 or 49.39 to 49.40 and 22.4 or 22.36 to 22.37.
"""

import pytest
import sympy

from problem_instantiation_tool.exceptions import RoundingRuleError
from problem_instantiation_tool.schemas import (
    MistakeType,
    SolutionAttempt,
    SubmittedStep,
)
from problem_instantiation_tool.verifier import build_verifier_chain, rounded_text
from worksheets.grading import grade

BAC = sympy.atan(sympy.Rational(7, 6)) * 180 / sympy.pi  # 49.3987…°
BD = sympy.sqrt(369 - 360 * sympy.cos((BAC + 62) * sympy.pi / 180))  # 22.3684…


def _rate(canonical, typed, **accuracy):
    spec = {"kind": "rounded_equality", "param_key": "x"} | accuracy
    chain = build_verifier_chain([spec], {"x": canonical})
    (step,) = chain.rate(SolutionAttempt(steps=[SubmittedStep(typed)])).steps
    return step.mistake_type


@pytest.mark.parametrize("typed", ["49.4", "49.39", "49.40", "49.395", "49.3987"])
def test_an_angle_to_1_dp_or_in_the_range_one_figure_further(typed):
    assert _rate(BAC, typed, dp=1) is MistakeType.correct


@pytest.mark.parametrize("typed", ["22.4", "22.36", "22.37", "22.368"])
def test_a_length_to_3_sf_or_in_the_range(typed):
    assert _rate(BD, typed, sf=3) is MistakeType.correct


@pytest.mark.parametrize(
    ("typed", "mistake"),
    [
        # rounds to 49.4, but from a working value rounded too early
        ("49.35", MistakeType.semantic_error),
        ("49.3", MistakeType.semantic_error),  # the right number, wrongly rounded
        ("49.41", MistakeType.semantic_error),
        ("48", MistakeType.computation_error),
        ("x", MistakeType.computation_error),
    ],
)
def test_outside_the_range_the_mark_goes(typed, mistake):
    assert _rate(BAC, typed, dp=1) is mistake


def test_the_exact_value_typed_is_the_true_value():
    assert _rate(sympy.sqrt(180), "sqrt(180)", sf=3) is MistakeType.correct
    assert _rate(sympy.sqrt(180), "6*sqrt(5)", sf=3) is MistakeType.correct
    assert _rate(sympy.sqrt(180), "sqrt(181)", sf=3) is MistakeType.computation_error
    assert _rate(sympy.Rational(15, 2), "15/2", sf=3) is MistakeType.correct


def test_an_exact_value_needs_no_extra_figures():
    # 7.5 is exact: "7.50" and "7.5" are the same answer
    assert _rate(sympy.Rational(15, 2), "7.5", sf=3) is MistakeType.correct
    assert _rate(sympy.Rational(15, 2), "7.50", sf=3) is MistakeType.correct


def test_a_float_is_read_through_its_digits():
    assert _rate(BAC, 49.4, dp=1) is MistakeType.correct
    assert _rate(BAC, 49.35, dp=1) is MistakeType.semantic_error


def test_rounding_is_half_up_and_may_gain_a_figure():
    assert rounded_text(sympy.Rational(2245, 1000), ("sf", 3)) == "2.25"
    assert rounded_text(sympy.Rational(-2245, 1000), ("sf", 3)) == "-2.25"
    # 99.96 to 3 sf is 100.0, written as the paper would accept it
    assert rounded_text(sympy.Rational(9996, 100), ("sf", 3)) == "100.0"
    assert _rate(sympy.Rational(9996, 100), "100", sf=3) is MistakeType.correct


def test_negative_values_use_the_same_range():
    neg = -BD
    for typed in ("-22.4", "-22.36", "-22.37"):
        assert _rate(neg, typed, sf=3) is MistakeType.correct
    assert _rate(neg, "-22.38", sf=3) is MistakeType.semantic_error


def test_the_rounded_text():
    assert rounded_text(BAC, ("dp", 1)) == "49.4"
    assert rounded_text(BD, ("sf", 3)) == "22.4"
    assert rounded_text(BD**2, ("sf", 3)) == "500"


def test_the_rounded_text_stays_positional_past_the_units():
    # a kept figure in the tens or beyond: Decimal alone would print 1.50E+3
    assert rounded_text(sympy.Rational(149986, 100), ("sf", 3)) == "1500"
    assert rounded_text(sympy.Integer(123456), ("sf", 3)) == "123000"
    assert rounded_text(sympy.Rational(-4567, 1), ("sf", 2)) == "-4600"


@pytest.mark.parametrize(
    "spec",
    [
        {"kind": "rounded_equality"},
        {"kind": "rounded_equality", "sf": 3, "dp": 1},
        {"kind": "rounded_equality", "sf": 0},
        {"kind": "rounded_equality", "dp": -1},
        {"kind": "rounded_equality", "sf": 2.5},
        {"kind": "rounded_equality", "sf": True},
        {"kind": "symbolic_equality", "sf": 3},
        {"kind": "numeric_equality", "dp": 2},
    ],
)
def test_a_step_names_exactly_one_accuracy_and_only_on_this_kind(spec):
    with pytest.raises(RoundingRuleError):
        build_verifier_chain([spec | {"param_key": "x"}], {"x": BAC})


@pytest.mark.parametrize("canonical", [sympy.I, sympy.oo, sympy.Symbol("y")])
def test_the_canonical_is_a_finite_real_number(canonical):
    spec = {"kind": "rounded_equality", "sf": 3, "param_key": "x"}
    with pytest.raises(RoundingRuleError):
        build_verifier_chain([spec], {"x": canonical})


def test_a_reveal_shows_the_rounded_answer():
    body = grade("quadrilateral_two_triangles", 1, [{"value": "0"}] * 6, reveal=True)
    shown = [s["expected_value"] for s in body["steps"]]
    assert all("atan" not in v and "sqrt" not in v for v in shown), shown
    assert all(v.replace(".", "").replace("/", "").isdigit() for v in shown), shown
