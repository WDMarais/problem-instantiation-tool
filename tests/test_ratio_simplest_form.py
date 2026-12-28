"""
``ratio_simplest_form`` (Cambridge 0580 2025 Specimen P1 6). Numbers only.

The two numbers are read off the card and cancelled through ``Fraction``, not by the
memo's common factor; the marks go through the verifier and through /grade's typed
text, and the F1 predicate is exercised both ways.
"""

import re
from fractions import Fraction

import pytest

from content.problems.ratio_simplest_form import ratio_simplest_form
from content.scope.ratio_simplest_form import ratio_simplest_form_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from problem_instantiation_tool.verifier import build_verifier_chain
from worksheets.cards import line_ticks
from worksheets.conventions import CAMBRIDGE
from worksheets.grading import grade
from worksheets.templates.number import template_ratio_simplest_form

_SEEDS = range(300)
_ENGINE = Engine(
    registry=InMemoryRegistry({ratio_simplest_form.id: ratio_simplest_form})
)


def _inst(seed):
    return _ENGINE.instantiate(ratio_simplest_form.id, seed=seed)


def _card(seed, detail="full"):
    return template_ratio_simplest_form(_inst(seed).params, detail, conv=CAMBRIDGE)


def _printed(card):
    first, second = re.fullmatch(r"(\d+) : (\d+)", card.display_math).groups()
    return int(first), int(second)


def _bad(**change):
    inst = _inst(1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        for detail in ("full", "short"):
            card = _card(seed, detail)
            first, second = _printed(card)
            cancelled = Fraction(first, second)
            answer = (cancelled.numerator, cancelled.denominator)
            assert _inst(seed).params["simplest"] == answer, seed
            memo = str(card.worked_steps[-1])
            assert memo == f"{first} : {second} = {answer[0]} : {answer[1]}", seed


def test_the_memo_divides_both_numbers_by_the_same_factor():
    for seed in _SEEDS:
        card = _card(seed)
        divisions = re.findall(r"(\d+) \\div (\d+) = (\d+)", card.worked_steps[1])
        assert [int(a) for a, _, _ in divisions] == list(_printed(card)), seed
        assert all(int(a) == int(f) * int(r) for a, f, r in divisions), seed
        assert len({f for _, f, _ in divisions}) == 1, seed


@pytest.mark.parametrize(
    ("typed", "marks"),
    [("3 : 4", 1), ("3:4", 1), ("6 : 8", 0), ("4 : 3", 0), ("9 : 12", 0)],
)
def test_the_source_numbers_reproduce_its_mark(typed, marks):
    params = {"first": 90, "second": 120, "simplest": (3, 4)}
    chain = build_verifier_chain(ratio_simplest_form.verifier_spec, params)
    rating = chain.rate(SolutionAttempt(steps=[SubmittedStep(typed)]))
    assert rating.marks_awarded == marks


def test_the_answer_grade_reveals_earns_the_mark_typed_back():
    for seed in range(1, 21):
        blank = grade(ratio_simplest_form.id, seed, [{"value": "0"}], reveal=True)
        (step,) = blank["steps"]
        assert (step["marks_awarded"], step["value_read"]) == (0, False)
        shown = grade(ratio_simplest_form.id, seed, [{"value": step["expected_value"]}])
        assert shown["marks_awarded"] == shown["marks_possible"] == 1, seed


def test_the_memo_ticks_add_up_to_the_marks():
    assert [line_ticks(ln) for ln in _card(1).worked_steps] == [(0, 0), (0, 0), (1, 0)]


@pytest.mark.parametrize(
    "change",
    [
        {"first": 9, "second": 12},  # common factor 3
        {"first": 111, "second": 148},  # 37
        {"first": 21, "second": 28},  # 7
        {"first": 100, "second": 110},  # 10 : 11
        {"first": 0},
        {"first": 4.5},
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change):
    assert ratio_simplest_form_in_scope(_bad(**change))


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        assert ratio_simplest_form_in_scope(_inst(seed)) == [], seed


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[ratio_simplest_form.id].template is template_ratio_simplest_form
