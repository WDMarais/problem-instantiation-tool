"""
``negative_index_value`` (Cambridge 0580 2025 Specimen P1 11(c)). Numbers only.

The base and the index are read off the card and the value found by dividing 1 by the
base again and again; the marks go through the verifier and the F1 predicate is
exercised both ways.
"""

import re
from fractions import Fraction

import pytest
import sympy

from content.problems.negative_index_value import negative_index_value
from content.scope.negative_index_value import negative_index_value_in_scope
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
from worksheets.templates.number import template_negative_index_value

_SEEDS = range(300)
_ENGINE = Engine(
    registry=InMemoryRegistry({negative_index_value.id: negative_index_value})
)


def _inst(seed):
    return _ENGINE.instantiate(negative_index_value.id, seed=seed)


def _card(seed, conv=CAMBRIDGE):
    return template_negative_index_value(_inst(seed).params, conv=conv)


def _marks(params, *typed):
    chain = build_verifier_chain(negative_index_value.verifier_spec, params)
    steps = [SubmittedStep(t) for t in typed]
    return chain.rate(SolutionAttempt(steps=steps)).marks_awarded


def _bad(**change):
    inst = _inst(1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


def _solve(b, n):
    value = Fraction(1)
    for _ in range(n):
        value /= b
    return value


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        card = _card(seed)
        b, n = map(int, re.fullmatch(r"(\d+)\^\{-(\d)\}", card.display_math).groups())
        value = _solve(b, n)
        assert Fraction(str(_inst(seed).params["value"])) == value, seed
        assert card.worked_steps[0].endswith(rf"= \frac{{1}}{{{value.denominator}}}")


@pytest.mark.parametrize(
    ("b", "n", "typed", "marks"),
    [
        # the source, 10 to the -2: 1/100 or 0.01
        (10, 2, "1/100", 2),
        (10, 2, "0.01", 2),
        (10, 2, "100", 0),
        (10, 2, "-100", 0),
        (10, 2, "0.011", 0),
        (3, 2, "1/9", 2),
        (3, 2, "0.11", 0),  # not 1/9
        (2, 3, "0.125", 2),
        (10, 3, "0", 0),
    ],
)
def test_a_fraction_or_its_exact_decimal_earns_the_marks(b, n, typed, marks):
    params = {"b": b, "n": n, "power": b**n, "value": sympy.Rational(1, b**n)}
    assert _marks(params, typed) == marks


def test_the_memo_ticks_add_up_to_the_marks():
    assert sum(sum(line_ticks(ln)) for ln in _card(1).worked_steps) == 2


@pytest.mark.parametrize("change", [{"b": 1}, {"b": 11}, {"n": 0}, {"b": 6, "n": 4}])
def test_the_predicate_rejects_out_of_scope_draws(change):
    assert negative_index_value_in_scope(_bad(**change))


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        assert negative_index_value_in_scope(_inst(seed)) == [], seed


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[negative_index_value.id].template is template_negative_index_value
