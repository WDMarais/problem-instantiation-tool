"""The ``number_words`` step kind: a whole number in words. "and", commas, hyphens,
capitals and spacing are free; the spelling and the number are not."""

import pytest

from problem_instantiation_tool.number_words import (
    NumberWordsSpecError,
    number_in_words,
    spoken,
)
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from problem_instantiation_tool.verifier import build_verifier_chain
from worksheets.grading import (
    LIMITS,
    UnreadableValueError,
    ValueOverLimitError,
    read_number_words,
)


def _marks(number, typed):
    chain = build_verifier_chain(
        {"kind": "number_words", "marks_possible": 1}, {"answer": number}
    )
    return chain.rate(SolutionAttempt(steps=[SubmittedStep(typed)])).marks_awarded


@pytest.mark.parametrize(
    "typed",
    [
        "seventeen thousand, eight hundred and seventy-five",
        "seventeen thousand eight hundred seventy five",
        "Seventeen Thousand and Eight Hundred and Seventyfive.",
        "  SEVENTEEN  THOUSAND eight hundred and seventy\u2013five ",
    ],
)
def test_the_ways_of_writing_one_number_all_earn_the_mark(typed):
    assert _marks(17875, typed) == 1


@pytest.mark.parametrize(
    "typed",
    [
        "seventeen thousand eight hundred and seventy-six",
        "seventy thousand eight hundred and seventy-five",
        "seventeen thousand eight hundred",
        "seventeen thousand eight hundred and sevety-five",  # misspelt
        "17 thousand 875",
        "17 875",
        "one seven eight seven five",
        "and",
        "",
        17875,
    ],
)
def test_another_number_a_misspelling_and_digits_earn_nothing(typed):
    assert _marks(17875, typed) == 0


def test_no_two_numbers_are_spoken_alike():
    # what is dropped (spaces, hyphens, "and") never tells two numbers apart
    numbers = [*range(2000), *range(2000, 100_000, 7)]
    assert len({spoken(number_in_words(n)) for n in numbers}) == len(numbers)


@pytest.mark.parametrize("canonical", [17875.0, -3, "17875", True])
def test_a_step_whose_own_answer_is_not_a_whole_number_is_refused(canonical):
    with pytest.raises(NumberWordsSpecError):
        _marks(canonical, "three")


def test_the_typed_door_takes_words_only():
    assert read_number_words("twelve thousand and six") == "twelve thousand and six"
    for typed in ("__import__('os')", "12", 12, "", "twelve = 12"):
        with pytest.raises(UnreadableValueError):
            read_number_words(typed)
    with pytest.raises(ValueOverLimitError):
        read_number_words("a" * (LIMITS["length"] + 1))
