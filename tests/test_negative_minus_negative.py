"""
``negative_minus_negative`` (Cambridge 0580 2025 Specimen P1 11(b)). Numbers only.

The two numbers are read off the card and subtracted as signed integers; the marks go
through the verifier and the F1 predicate is exercised both ways.
"""

import re

import pytest

from content.problems.negative_minus_negative import negative_minus_negative
from content.scope.negative_minus_negative import negative_minus_negative_in_scope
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
from worksheets.templates.number import template_negative_minus_negative

_SEEDS = range(300)
_ENGINE = Engine(
    registry=InMemoryRegistry({negative_minus_negative.id: negative_minus_negative})
)


def _inst(seed):
    return _ENGINE.instantiate(negative_minus_negative.id, seed=seed)


def _card(seed, conv=CAMBRIDGE):
    return template_negative_minus_negative(_inst(seed).params, conv=conv)


def _marks(params, *typed):
    chain = build_verifier_chain(negative_minus_negative.verifier_spec, params)
    steps = [SubmittedStep(t) for t in typed]
    return chain.rate(SolutionAttempt(steps=steps)).marks_awarded


def _bad(**change):
    inst = _inst(1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


def test_every_answer_matches_an_independent_solve():
    signs = set()
    for seed in _SEEDS:
        card = _card(seed)
        x, y = map(
            int, re.fullmatch(r"(-\d+) - \((-\d+)\)", card.display_math).groups()
        )
        assert _inst(seed).params["value"] == x - y, seed
        assert card.worked_steps[-1].endswith(f"= {x} + {-y} = {x - y}"), seed
        signs.add((x > y) - (x < y))
    assert signs == {-1, 0, 1}  # the answer takes either sign, and 0


@pytest.mark.parametrize(("typed", "marks"), [("6", 1), ("-6", 0), ("-18", 0)])
def test_the_source_numbers_reproduce_its_marks(typed, marks):
    # -6 - (-12): 6
    assert _marks({"m": 6, "n": 12, "value": 6}, typed) == marks


def test_the_memo_ticks_add_up_to_the_marks():
    assert [line_ticks(ln) for ln in _card(1).worked_steps] == [(1, 0)]


@pytest.mark.parametrize("change", [{"m": 0}, {"n": 21}, {"m": -3}, {"n": 1.5}])
def test_the_predicate_rejects_out_of_scope_draws(change):
    assert negative_minus_negative_in_scope(_bad(**change))


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        assert negative_minus_negative_in_scope(_inst(seed)) == [], seed


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert (
        PROBLEMS[negative_minus_negative.id].template
        is template_negative_minus_negative
    )
