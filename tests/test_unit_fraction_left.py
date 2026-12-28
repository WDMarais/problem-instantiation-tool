"""
``unit_fraction_left`` (Cambridge 0580 2025 Specimen P1 9). Numbers only.

The amount and the fraction are read off the card and the answer worked out as
(1 - 1/n) of the amount, not by the memo's two steps; the marks go through the
verifier and the F1 predicate is exercised both ways.
"""

import re
from fractions import Fraction

import pytest

from content.problems.unit_fraction_left import unit_fraction_left
from content.scope.unit_fraction_left import unit_fraction_left_in_scope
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
from worksheets.templates.number import template_unit_fraction_left

_SEEDS = range(300)
_ENGINE = Engine(registry=InMemoryRegistry({unit_fraction_left.id: unit_fraction_left}))


def _inst(seed):
    return _ENGINE.instantiate(unit_fraction_left.id, seed=seed)


def _card(seed, conv=CAMBRIDGE):
    return template_unit_fraction_left(_inst(seed).params, conv=conv)


def _marks(params, *typed):
    chain = build_verifier_chain(unit_fraction_left.verifier_spec, params)
    steps = [SubmittedStep(t) for t in typed]
    return chain.rate(SolutionAttempt(steps=steps)).marks_awarded


def _bad(**change):
    inst = _inst(1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


def _printed(card):
    amount = re.search(r"holds ([\d\u00a0]+?)\u00a0g", card.instruction)[1]
    n = re.search(r"\\frac\{1\}\{(\d+)\}", card.instruction)[1]
    return int(amount.replace("\u00a0", "")), int(n)


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        for conv in (CAMBRIDGE, NSC):
            card = _card(seed, conv)
            amount, n = _printed(card)
            left = (1 - Fraction(1, n)) * amount
            assert _inst(seed).params["left"] == left, seed
            memo = card.worked_steps[-1].split("= ")[1].replace(r"\,", "")
            assert memo == rf"{left}\ \text{{g}}", seed


@pytest.mark.parametrize(
    ("typed", "marks"),
    [(("120", "480"), 2), (("0", "480"), 2), (("120", "120"), 1), (("5", "595"), 0)],
)
def test_the_source_numbers_reproduce_its_marks(typed, marks):
    # 1/5 of 600 used: 120, then 480
    params = {"amount": 600, "n": 5, "taken": 120, "left": 480}
    assert _marks(params, *typed) == marks


def test_the_memo_ticks_add_up_to_the_marks():
    assert [line_ticks(ln) for ln in _card(1).worked_steps] == [(1, 0), (1, 0)]


@pytest.mark.parametrize(
    "change",
    [
        {"n": 2},
        {"n": 11},
        {"amount": 601, "n": 5},
        {"amount": 50, "n": 5},
        {"amount": 800, "n": 5},
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change):
    assert unit_fraction_left_in_scope(_bad(**change))


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        assert unit_fraction_left_in_scope(_inst(seed)) == [], seed


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[unit_fraction_left.id].template is template_unit_fraction_left
