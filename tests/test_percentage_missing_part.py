"""
``percentage_missing_part`` (Cambridge 0580 2025 Specimen P1 4). Numbers only.

The two percentages are read off the card's table and the third found in whole tenths;
the marks go through the verifier and the F1 predicate is exercised both ways.
"""

import re
from fractions import Fraction

import pytest
import sympy

from content.problems.percentage_missing_part import percentage_missing_part
from content.scope.percentage_missing_part import percentage_missing_part_in_scope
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
from worksheets.templates.number import template_percentage_missing_part

_SEEDS = range(300)
_ENGINE = Engine(
    registry=InMemoryRegistry({percentage_missing_part.id: percentage_missing_part})
)


def _inst(seed):
    return _ENGINE.instantiate(percentage_missing_part.id, seed=seed)


def _card(seed, conv=CAMBRIDGE):
    return template_percentage_missing_part(_inst(seed).params, conv=conv)


def _marks(params, *typed):
    chain = build_verifier_chain(percentage_missing_part.verifier_spec, params)
    steps = [SubmittedStep(t) for t in typed]
    return chain.rate(SolutionAttempt(steps=steps)).marks_awarded


def _bad(**change):
    inst = _inst(1)
    return ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )


_CELL = re.compile(r"& ([\d.]+)\\%")


def _printed(card):
    return [Fraction(t) for t in _CELL.findall(card.display_math)]


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        params, card = _inst(seed).params, _card(seed)
        first, second = _printed(card)
        tenths = 1000 - int(first * 10) - int(second * 10)
        assert Fraction(str(params["missing"])) * 10 == tenths > 0, seed
        assert Fraction(card.worked_steps[-1].split("= ")[-1]) * 10 == tenths, seed
        assert Fraction(card.worked_steps[0].split("= ")[-1]) == first + second, seed


def _source():
    values = {"first": "0.4", "second": "96.5", "known": "96.9", "missing": "3.1"}
    return {k: sympy.Rational(v) for k, v in values.items()}


@pytest.mark.parametrize(
    ("typed", "marks"),
    [
        (("96.9", "3.1"), 2),
        (("0", "3.1"), 2),  # a correct answer earns the sum's mark with it
        (("96.9", "4.1"), 1),
        (("96.9", "3.101"), 1),
        (("95.9", "4.1"), 0),
    ],
)
def test_the_source_numbers_reproduce_its_marks(typed, marks):
    # 0.4 and 96.5: 96.9, then 3.1
    assert _marks(_source(), *typed) == marks


def test_the_large_part_comes_first_about_half_the_time():
    first = sum(a > b for a, b in (_printed(_card(s)) for s in _SEEDS))
    assert 100 < first < 200


def test_the_conventions_decide_the_decimal_mark():
    params = _source()
    nsc = template_percentage_missing_part(params, conv=NSC)
    assert r"& 96{,}5\%" in nsc.display_math
    assert nsc.worked_steps[-1].endswith("3{,}1")


def test_the_memo_ticks_add_up_to_the_marks():
    assert [line_ticks(ln) for ln in _card(1).worked_steps] == [(1, 0), (1, 0)]


@pytest.mark.parametrize(
    ("first", "second"),
    [("96.55", "0.4"), ("96.5", "0"), ("40", "30"), ("98.5", "0.5"), ("60", "40")],
)
def test_the_predicate_rejects_out_of_scope_draws(first, second):
    bad = _bad(first=sympy.Rational(first), second=sympy.Rational(second))
    assert percentage_missing_part_in_scope(bad)


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        assert percentage_missing_part_in_scope(_inst(seed)) == [], seed


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert (
        PROBLEMS[percentage_missing_part.id].template
        is template_percentage_missing_part
    )
