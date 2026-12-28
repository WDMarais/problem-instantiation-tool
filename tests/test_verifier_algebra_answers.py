"""The ``common_factor`` and ``named_values`` step kinds, at the verifier and through
the typed door of /grade."""

import pytest
import sympy

from problem_instantiation_tool.algebra_answers import (
    AlgebraAnswerSpecError,
    split_factor,
    split_named,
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
    read_factored,
    read_named_values,
)

_x, _y = sympy.symbols("x y")
_PAIR = (3, 3 * _x + 4)
# Cambridge 0580 2025 Specimen P1 23
_SOLUTION = ((("x", 4), ("y", -2)), (3 * _x - 5 * _y - 22, 7 * _x + 10 * _y - 8))


def _rate(kind, canonical, value, marks):
    chain = build_verifier_chain(
        {"kind": kind, "marks_possible": marks}, {"answer": canonical}
    )
    (step,) = chain.rate(SolutionAttempt(steps=[SubmittedStep(value)])).steps
    return step.marks_awarded, step.mistake_type


def _factor(typed, canonical=_PAIR):
    return _rate("common_factor", canonical, read_factored(typed), 1)


def _values(typed):
    return _rate("named_values", _SOLUTION, read_named_values(typed), 3)


@pytest.mark.parametrize(
    "typed",
    [
        "3(3x + 4)",
        "3 (4 + 3x)",
        "3*(3x+4)",
        "3 \u00d7 (3x + 4)",
        "(3x + 4)3",
        "(3x + 4) \u00d7 3",
        "9x + 12 = 3(3x + 4)",
        "-3(-3x - 4)",
        "\u22123(\u22123x \u2212 4)",
        "3((3x + 4))",
    ],
)
def test_the_factor_and_its_bracket_earn_the_mark(typed):
    assert _factor(typed) == (1, MistakeType.correct)


def test_equal_but_not_fully_factorised_is_the_wrong_form():
    wrong = (0, MistakeType.semantic_error)
    assert _factor("9x + 12") == wrong
    assert _factor("9(x + 4/3)") == wrong
    twelve = (12, _x + 2)
    for typed in ("6(2x + 4)", "2(6x + 12)", "1(12x + 24)", "12x + 24"):
        assert _factor(typed, twelve) == wrong, typed
    assert _factor("12(x + 2)", twelve) == (1, MistakeType.correct)


@pytest.mark.parametrize("typed", ["3(3x + 12)", "3(3x - 4)", "3x + 4", "3(x+1)(x+2)"])
def test_a_wrong_factorisation_earns_nothing(typed):
    assert _factor(typed) == (0, MistakeType.computation_error)


def test_the_verifier_reads_the_text_itself_too():
    assert _rate("common_factor", _PAIR, "3(3*x + 4)", 1) == (1, MistakeType.correct)
    assert _rate("named_values", _SOLUTION, "x = 4, y = -2", 3)[0] == 3


@pytest.mark.parametrize(
    "canonical",
    [(3, 6 * _x + 4), (1, 3 * _x + 4), (3, _x / 2 + 1), 9 * _x + 12, (3, 4)],
)
def test_a_step_whose_own_answer_is_not_factorised_is_refused(canonical):
    with pytest.raises(AlgebraAnswerSpecError):
        _rate("common_factor", canonical, "3(3x + 4)", 1)


@pytest.mark.parametrize(
    ("typed", "marks"),
    [
        ("x = 4, y = -2", 3),
        ("y = -2 and x = 4", 3),
        ("x=4;y=-2", 3),
        ("x = 4 y = -2", 3),
        ("x = 8/2\ny = \u22122", 3),
        ("x = 4, y = 2", 1),  # A1, one right
        ("y = -2", 1),
        ("x = 9, y = 1", 1),  # SC1: 27 - 5 = 22
        ("x = -2, y = 4", 0),
        ("x = 0, y = 0", 0),
    ],
)
def test_named_values_earn_the_schemes_marks(typed, marks):
    assert _values(typed)[0] == marks


def test_an_extra_letter_is_not_a_full_answer():
    assert _values("x = 4, y = -2, z = 1") == (1, MistakeType.computation_error)


@pytest.mark.parametrize("typed", ["4, -2", "(4, -2)", "x = 4, x = 5", "x = ", "", 4])
def test_values_without_their_letters_are_not_read(typed):
    with pytest.raises(UnreadableValueError):
        read_named_values(typed)


@pytest.mark.parametrize(
    "canonical",
    [
        ((("x", 4), ("y", 2)), _SOLUTION[1]),  # misses its equations
        ((("x", 4),), (_x - 4,)),
        ((("x", 4), ("x", 4)), (_x - 4,)),
        (_SOLUTION[0], ()),
        7,
    ],
)
def test_a_step_whose_own_values_do_not_solve_is_refused(canonical):
    with pytest.raises(AlgebraAnswerSpecError):
        _rate("named_values", canonical, "x = 4, y = -2", 3)


def test_the_typed_door_keeps_the_limits():
    with pytest.raises(UnreadableValueError):
        read_factored("__import__('os')")
    with pytest.raises(UnreadableValueError):
        read_named_values("x = __import__('os')")
    long = "9" * (LIMITS["digits"] + 1)
    with pytest.raises(ValueOverLimitError):
        read_factored(f"{long}(x + 1)")
    with pytest.raises(ValueOverLimitError):
        read_named_values(f"x = {long}, y = 1")
    with pytest.raises(ValueOverLimitError):
        read_named_values("x = 1" + " " * LIMITS["length"])


def test_the_splits():
    assert split_factor("3(3x + 4)") == (3, "3x + 4")
    assert split_factor("9x + 12") is None
    assert split_named("x = 4, y = -2") == {"x": "4", "y": "-2"}
    assert split_named("x = 4 = y") is None
