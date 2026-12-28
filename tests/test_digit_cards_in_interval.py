"""
``digit_cards_in_interval`` (Cambridge 0580 2025 Specimen P1 5). Numbers only.

The cards and the interval are read off the card, and the numbers that fit found by
trying every whole number inside; the marks go through the verifier and /grade, and
the F1 predicate is exercised both ways.
"""

import re

import pytest

from content.problems.digit_cards_in_interval import digit_cards_in_interval
from content.scope.digit_cards_in_interval import digit_cards_in_interval_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from problem_instantiation_tool.verifier import build_verifier_chain
from worksheets.cards import line_ticks
from worksheets.conventions import CAMBRIDGE, NSC
from worksheets.grading import grade
from worksheets.templates.number import template_digit_cards_in_interval

_SEEDS = range(300)
_ENGINE = Engine(
    registry=InMemoryRegistry({digit_cards_in_interval.id: digit_cards_in_interval})
)


def _inst(seed):
    return _ENGINE.instantiate(digit_cards_in_interval.id, seed=seed)


def _card(seed, detail="full", conv=CAMBRIDGE):
    return template_digit_cards_in_interval(_inst(seed).params, detail, conv=conv)


def _plain(text):
    """The text with the gaps between thousands closed up."""
    return re.sub(r"(?<=\d)(?:\\,|[\s\u00a0\u202f])(?=\d{3})", "", str(text))


def _printed(card):
    cards = re.findall(r"\\boxed\{(\d)\}", card.display_math)
    ends = re.search(r"between (\d+) and (\d+)\.", _plain(card.instruction))
    return cards, int(ends[1]), int(ends[2])


def _bad(**change):
    inst = _inst(1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        for conv in (CAMBRIDGE, NSC):
            for detail in ("full", "short"):
                card = _card(seed, detail, conv)
                cards, low, high = _printed(card)
                fit = [
                    n for n in range(low + 1, high) if sorted(str(n)) == sorted(cards)
                ]
                assert list(_inst(seed).params["answers"]) == fit, seed
                memo = re.findall(r"\d{4}", _plain(card.worked_steps[-1]))
                assert [int(n) for n in memo] == fit, seed


def test_the_memo_lists_every_number_with_that_first_digit():
    for seed in _SEEDS:
        card = _card(seed)
        cards, low, _ = _printed(card)
        lead = str(low)[0]
        first = 1000 * int(lead)
        want = [
            n for n in range(first, first + 1000) if sorted(str(n)) == sorted(cards)
        ]
        listed = re.findall(r"\d{4}", _plain(card.worked_steps[1]))
        assert [int(n) for n in listed] == want, seed
        assert f"first digit is {lead}" in str(card.worked_steps[0]), seed


@pytest.mark.parametrize(
    ("typed", "marks"),
    [(3051, 1), (3105, 1), (3150, 1), (3015, 0), (3501, 0), (3100, 0), (3200, 0)],
)
def test_the_source_numbers_reproduce_its_mark(typed, marks):
    params = {"answers": (3051, 3105, 3150)}
    chain = build_verifier_chain(digit_cards_in_interval.verifier_spec, params)
    rating = chain.rate(SolutionAttempt(steps=[SubmittedStep(typed)]))
    assert rating.marks_awarded == marks


def test_each_answer_grade_reveals_earns_the_mark_typed_back():
    pid = digit_cards_in_interval.id
    for seed in range(1, 21):
        (step,) = grade(pid, seed, [{"value": "0"}], reveal=True)["steps"]
        assert step["marks_awarded"] == 0
        for value in step["expected_value"].split(" or "):
            assert grade(pid, seed, [{"value": value}])["marks_awarded"] == 1, seed


def test_the_memo_ticks_add_up_to_the_marks():
    assert [line_ticks(ln) for ln in _card(1).worked_steps] == [(0, 0), (0, 0), (1, 0)]


def test_two_three_and_four_answers_are_all_drawn():
    assert {len(_inst(seed).params["answers"]) for seed in _SEEDS} == {2, 3, 4}


@pytest.mark.parametrize(
    "change",
    [
        {"low": 3050, "high": 3060},  # one number fits
        {"low": 3000, "high": 4000},  # all six
        {"low": 3020, "high": 3150},  # the cards make 3150
        {"low": 3025},
        {"low": 3020, "high": 5100},
        {"low": 3200, "high": 3020},
        {"low": 3020.0},
        {"cards": (3, 3, 1, 5)},
        {"cards": (3, 1, 5)},
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change):
    source = {"cards": (3, 1, 5, 0), "low": 3020, "high": 3200}
    assert digit_cards_in_interval_in_scope(_bad(**source)) == []
    assert digit_cards_in_interval_in_scope(_bad(**{**source, **change}))


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        assert digit_cards_in_interval_in_scope(_inst(seed)) == [], seed


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    entry = PROBLEMS[digit_cards_in_interval.id]
    assert entry.template is template_digit_cards_in_interval
