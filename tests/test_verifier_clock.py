"""The ``clock_time`` and ``time_difference`` step kinds, and ``implies_from``: typed
text is read by patterns, never evaluated; the size of a difference is paid apart from
its direction."""

from fractions import Fraction

import pytest

from problem_instantiation_tool.clock import (
    ClockReadError,
    ClockSpecError,
    clock_text,
    difference_text,
    read_clock,
    read_difference,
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
    read_clock_value,
)


def _rate(kind, canonical, typed, marks=2):
    chain = build_verifier_chain(
        {"kind": kind, "marks_possible": marks}, {"answer": canonical}
    )
    (step,) = chain.rate(SolutionAttempt(steps=[SubmittedStep(typed)])).steps
    return step.marks_awarded, step.mistake_type


@pytest.mark.parametrize(
    "typed",
    [
        "21 45",
        "21:45",
        "21.45",
        "2145",
        "21h45",
        "9:45 pm",
        "9.45 p.m.",
        "9 45PM",
        "Saturday 21 45",
        "21:45 on Saturday",
        "08 20 + 13 25 = 21 45",
    ],
)
def test_a_time_of_day_is_read_as_it_is_written(typed):
    assert read_clock(typed) == 21 * 60 + 45


@pytest.mark.parametrize(
    ("typed", "minutes"),
    [("00 05", 5), ("24 00", 0), ("12:10 am", 10), ("12 pm", 720), ("9 45", 585)],
)
def test_midnight_and_noon(typed, minutes):
    assert read_clock(typed) == minutes


@pytest.mark.parametrize(
    "typed", ["", "21", "21 60", "24 01", "13 pm", "0 am", "21 45 h", "x", None, 21.45]
)
def test_what_is_not_a_time_of_day_is_not_read(typed):
    with pytest.raises(ClockReadError):
        read_clock(typed)


def test_any_of_the_steps_times_is_right():
    assert _rate("clock_time", (1305, 770), "21 45") == (2, MistakeType.correct)
    assert _rate("clock_time", (1305, 770), "12 50") == (2, MistakeType.correct)
    assert _rate("clock_time", 1305, "9:45") == (0, MistakeType.computation_error)


@pytest.mark.parametrize(
    "typed",
    [
        "4 hours 30 minutes ahead",
        "Ahead 4 hours 30 min",
        "ahead by 4 h 30",
        "4h30m ahead",
        "4 hours and 30 minutes, ahead",
        "4:30 ahead",
        "4 30 ahead",
        "4.5 hours ahead",
        "4\u00bd hours ahead",
        "4 1/2 hrs ahead",
        "9/2 h ahead",
        "270 minutes ahead",
    ],
)
def test_a_difference_is_right_in_any_wording(typed):
    assert _rate("time_difference", 270, typed) == (2, MistakeType.correct)


@pytest.mark.parametrize("typed", ["4 hours 30 minutes", "4.5 h behind"])
def test_the_size_alone_loses_one_mark(typed):
    assert _rate("time_difference", 270, typed) == (1, MistakeType.semantic_error)


@pytest.mark.parametrize(
    "typed", ["ahead", "4 hours ahead", "4.30 hours ahead", "4.5 ahead", "", 270]
)
def test_the_wrong_size_earns_nothing(typed):
    assert _rate("time_difference", 270, typed) == (0, MistakeType.computation_error)


@pytest.mark.parametrize(
    "typed",
    [
        "London is 4 hours 30 minutes behind",  # true, but turned round
        "4 h 30 ahead or behind",
        "4 hours 90 minutes ahead",
        "1/0 hours ahead",
        "4 5 hours ahead",
        "-4:30",
    ],
)
def test_what_is_not_one_difference_is_not_read(typed):
    with pytest.raises(ClockReadError):
        read_difference(typed)


@pytest.mark.parametrize("minutes", [270, -270, 60, -90, 45, -1, 135])
def test_the_memos_wording_reads_back(minutes):
    size, named = read_difference(difference_text(minutes))
    assert (size, named) == (
        Fraction(abs(minutes)),
        "ahead" if minutes > 0 else "behind",
    )
    assert read_clock(clock_text(abs(minutes))) == abs(minutes)


@pytest.mark.parametrize(
    ("kind", "canonical"),
    [
        ("clock_time", 1440),
        ("clock_time", ()),
        ("clock_time", (5, -1)),
        ("clock_time", 4.5),
        ("time_difference", 0),
        ("time_difference", 4.5),
    ],
)
def test_a_step_whose_own_answer_cannot_be_right_is_refused(kind, canonical):
    with pytest.raises(ClockSpecError):
        _rate(kind, canonical, "21 45")


def _two_steps(typed, **last):
    spec = [
        {"kind": "clock_time", "marks_possible": 1, "param_key": "t"},
        {"kind": "time_difference", "marks_possible": 2, "param_key": "d", **last},
    ]
    chain = build_verifier_chain(spec, {"t": 1305, "d": 270})
    rating = chain.rate(SolutionAttempt(steps=[SubmittedStep(t) for t in typed]))
    return [s.marks_awarded for s in rating.steps]


def test_implies_from_gives_the_earlier_marks_from_part_of_its_own():
    assert _two_steps(["", "4.5 h"], implies_from=1) == [1, 1]
    assert _two_steps(["", "4.5 h ahead"], implies_from=1) == [1, 2]
    assert _two_steps(["", "4 h ahead"], implies_from=1) == [0, 0]
    # implies_earlier alone still wants every mark
    assert _two_steps(["", "4.5 h"], implies_earlier=True) == [0, 1]
    assert _two_steps(["", "4.5 h"]) == [0, 1]


def test_the_typed_door_keeps_the_limits():
    assert read_clock_value("clock_time", "21 45") == "21 45"
    assert read_clock_value("clock_time", 2145) == "2145"
    assert read_clock_value("time_difference", "4 h ahead") == "4 h ahead"
    for kind in ("clock_time", "time_difference"):
        for typed in ("__import__('os')", 4.5):
            with pytest.raises(UnreadableValueError):
                read_clock_value(kind, typed)
        with pytest.raises(ValueOverLimitError):
            read_clock_value(kind, "9" * (LIMITS["digits"] + 1))
        with pytest.raises(ValueOverLimitError):
            read_clock_value(kind, " " * (LIMITS["length"] + 1))
