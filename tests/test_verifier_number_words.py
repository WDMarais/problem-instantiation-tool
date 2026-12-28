"""The ``number_words`` step kind: a whole number in words. "and", commas, hyphens,
capitals and spacing are free; the spelling and the number are not."""

import pytest

from problem_instantiation_tool.number_words import (
    NumberWordsReadError,
    NumberWordsSpecError,
    number_in_words,
    number_said,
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


def test_every_number_a_card_can_ask_for_reads_back():
    for n in [*range(50_001), 100_000, 999_999, 1_000_000, 2_000_017, 999_999_999]:
        assert number_said(number_in_words(n)) == n


@pytest.mark.parametrize(
    ("typed", "number"),
    [
        ("six hundred and seventy four", 674),
        ("six hundred seventy four", 674),
        ("Nineteen Thousand and twentysix", 19026),
        ("nineteen thousand", 19000),
    ],
)
def test_words_for_another_number_say_which(typed, number):
    assert number_said(typed) == number


@pytest.mark.parametrize(
    "typed",
    [
        "nineteen three hundred and twenty six",  # no "thousand"
        "hundred six thousand",
        "thousand",
        "million",
        "two million thousand",
        "one thousand two thousand",
        "nineteen hundred",
        "twenty eleven",
        "one nine three two six",
        "zero thousand",
        "sevnteen thousand",
        "and",
        "19 thousand",
    ],
)
def test_words_that_make_no_number_are_refused(typed):
    with pytest.raises(NumberWordsReadError):
        number_said(typed)
