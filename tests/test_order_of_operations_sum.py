"""
``order_of_operations_sum`` (Cambridge 0580 2025 Specimen P1 11(a)). Numbers only.

The sum is read off the card and evaluated by Python's own precedence; the marks go
through the verifier and the F1 predicate is exercised both ways.
"""

import re

import pytest

from content.problems.order_of_operations_sum import order_of_operations_sum
from content.scope.order_of_operations_sum import order_of_operations_sum_in_scope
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
from worksheets.templates.number import template_order_of_operations_sum

_SEEDS = range(300)
_ENGINE = Engine(
    registry=InMemoryRegistry({order_of_operations_sum.id: order_of_operations_sum})
)


def _inst(seed):
    return _ENGINE.instantiate(order_of_operations_sum.id, seed=seed)


def _card(seed, conv=CAMBRIDGE):
    return template_order_of_operations_sum(_inst(seed).params, conv=conv)


def _marks(params, *typed):
    chain = build_verifier_chain(order_of_operations_sum.verifier_spec, params)
    steps = [SubmittedStep(t) for t in typed]
    return chain.rate(SolutionAttempt(steps=steps)).marks_awarded


def _bad(**change):
    inst = _inst(1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        card = _card(seed)
        a, b, c = map(
            int, re.fullmatch(r"(\d) \+ (\d) \\times (\d)", card.display_math).groups()
        )
        value = eval(f"{a} + {b} * {c}")
        assert _inst(seed).params["value"] == value, seed
        assert card.worked_steps[-1].endswith(f"= {a} + {b * c} = {value}"), seed
        assert (a + b) * c != value, seed  # left to right is never right by accident


@pytest.mark.parametrize(("typed", "marks"), [("34", 1), ("48", 0), ("34.01", 0)])
def test_the_source_numbers_reproduce_its_marks(typed, marks):
    # 7 + 9 x 3: 34 (left to right gives 48)
    params = {"a": 7, "b": 9, "c": 3, "product": 27, "value": 34}
    assert _marks(params, typed) == marks


def test_the_memo_ticks_add_up_to_the_marks():
    assert [line_ticks(ln) for ln in _card(1).worked_steps] == [(1, 0)]


@pytest.mark.parametrize("change", [{"a": 1}, {"c": 10}, {"b": 2.5}])
def test_the_predicate_rejects_out_of_scope_draws(change):
    assert order_of_operations_sum_in_scope(_bad(**change))


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        assert order_of_operations_sum_in_scope(_inst(seed)) == [], seed


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert (
        PROBLEMS[order_of_operations_sum.id].template
        is template_order_of_operations_sum
    )
