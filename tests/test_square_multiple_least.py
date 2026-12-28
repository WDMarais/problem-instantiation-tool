"""
``square_multiple_least`` (Cambridge 0580 2025 Specimen P1 3). Numbers only.

k is read off the card and the answer found by trying squares in order; the marks go
through the verifier and the F1 predicate is exercised both ways.
"""

import re

import pytest

from content.problems.square_multiple_least import square_multiple_least
from content.scope.square_multiple_least import square_multiple_least_in_scope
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
from worksheets.templates.number import template_square_multiple_least

_SEEDS = range(300)
_ENGINE = Engine(
    registry=InMemoryRegistry({square_multiple_least.id: square_multiple_least})
)


def _inst(seed):
    return _ENGINE.instantiate(square_multiple_least.id, seed=seed)


def _card(seed, conv=CAMBRIDGE):
    return template_square_multiple_least(_inst(seed).params, conv=conv)


def _marks(params, *typed):
    chain = build_verifier_chain(square_multiple_least.verifier_spec, params)
    steps = [SubmittedStep(t) for t in typed]
    return chain.rate(SolutionAttempt(steps=steps)).marks_awarded


def _bad(**change):
    inst = _inst(1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


def _solve(k):
    root = 1
    while root * root % k:
        root += 1
    return root * root


def _printed(card):
    return int(re.search(r"multiple of (\d+)", card.instruction)[1])


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        card = _card(seed)
        square = _solve(_printed(card))
        assert _inst(seed).params["square"] == square, seed
        ticked = next(ln for ln in card.worked_steps if line_ticks(ln) != (0, 0))
        root = re.search(rf"\b{square} = (\d+)\^\{{2\}}$", ticked)
        assert root and int(root[1]) ** 2 == square, (seed, ticked)


def test_each_product_in_the_memo_is_true():
    for seed in _SEEDS:
        for line in _card(seed).worked_steps:
            if r"\times" not in line:
                continue
            values = {
                eval(re.sub(r"\^\{(\d+)\}", r"**\1", side).replace(r"\times", "*"))
                for side in line.split(" = ")
            }
            assert len(values) == 1, (seed, line)


def test_the_source_numbers_reproduce_its_answer():
    # k = 12: 36
    assert _solve(12) == 36
    assert _marks({"k": 12, "square": 36}, "36") == 2


@pytest.mark.parametrize("typed", ["144", "24", "35.99", "6"])
def test_another_square_or_multiple_is_not_the_answer(typed):
    assert _marks({"k": 12, "square": 36}, typed) == 0


@pytest.mark.parametrize(
    ("k", "says"),
    [
        (49, "itself a square"),
        (7, "is prime"),
        (8, "8 = 2^{3}"),
        (12, r"2^{2} \times 3"),
    ],
)
def test_the_memo_says_what_k_is(k, says):
    card = template_square_multiple_least({"k": k, "square": _solve(k)}, conv=NSC)
    assert says in card.worked_steps[0]


def test_the_memo_ticks_add_up_to_the_marks():
    assert sum(sum(line_ticks(ln)) for ln in _card(1).worked_steps) == 2


@pytest.mark.parametrize("k", [1, 61, 31, 12.5])
def test_the_predicate_rejects_out_of_scope_draws(k):
    assert square_multiple_least_in_scope(_bad(k=k))


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        assert square_multiple_least_in_scope(_inst(seed)) == [], seed


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[square_multiple_least.id].template is template_square_multiple_least
