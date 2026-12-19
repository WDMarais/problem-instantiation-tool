"""
``linear_function_range`` (Cambridge 0580 2025 Specimen P4 4). Numbers only.

The generator's answers are never trusted: the range is recomputed by parsing the
rule and the domain as the card prints them and substituting each value. Every
mark is round-tripped through the verifier, and the F1 predicate is exercised both
ways.
"""

import re

import pytest

from content.problems.linear_function_range import linear_function_range
from content.scope.linear_function_range import linear_function_range_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import (
    ProblemInstance,
    SolutionAttempt,
    SubmittedStep,
)
from worksheets.conventions import CAMBRIDGE
from worksheets.templates.algebra import template_linear_function_range

_SEEDS = range(200)
_RULE = re.compile(r"^f\(x\) = (-?\d*)x(?: ([+-]) (\d+))?$")


def _eng():
    return Engine(
        registry=InMemoryRegistry({linear_function_range.id: linear_function_range})
    )


def _card(seed):
    p = _eng().instantiate(linear_function_range.id, seed=seed).params
    return p, template_linear_function_range(p, conv=CAMBRIDGE)


def _solve(display_math: str, instruction: str) -> frozenset:
    """The range from the printed rule and domain, by substituting each value."""
    m = _RULE.match(display_math)
    assert m, display_math
    a = {"": 1, "-": -1}.get(m[1], None)
    a = int(m[1]) if a is None else a
    b = 0 if m[2] is None else int(m[3]) * (1 if m[2] == "+" else -1)
    braces = re.search(r"\\\{(.*?)\\\}", instruction)
    assert braces, instruction
    domain = [int(v) for v in re.findall(r"-?\d+", braces[1])]
    assert len(domain) == 3, instruction
    return frozenset(a * x + b for x in domain)


def test_every_answer_matches_an_independent_solve():
    for seed in _SEEDS:
        p, card = _card(seed)
        assert _solve(card.display_math, card.instruction) == p["answer"], seed


def test_the_memo_shows_each_image_then_the_range():
    for seed in _SEEDS:
        p, card = _card(seed)
        *images, last = card.worked_steps
        assert len(images) == 3, seed
        assert {int(line.rsplit("= ", 1)[1]) for line in images} == p["answer"], seed
        listed = [int(v) for v in re.findall(r"-?\d+", last)]
        assert listed == sorted(p["answer"]), seed


def test_the_source_numbers_reproduce_its_answers():
    # Cambridge 0580 2025 Specimen P4 Q4: f(x) = 3x - 5 on {-3, 0, 2} → {-14, -5, 1}
    printed = template_linear_function_range(
        {"a": 3, "b": -5, "domain": (-3, 0, 2), "images": (-14, -5, 1)},
        conv=CAMBRIDGE,
    )
    assert printed.display_math == "f(x) = 3x - 5"
    assert _solve(printed.display_math, printed.instruction) == {-14, -5, 1}
    assert printed.worked_steps[0] == "f(-3) = 3(-3) - 5 = -14"


@pytest.mark.parametrize(
    ("a", "b", "rule", "first"),
    [
        (1, 0, "f(x) = x", "f(-1) = (-1) = -1"),
        (-1, 4, "f(x) = -x + 4", "f(-1) = -(-1) + 4 = 5"),
    ],
)
def test_a_unit_gradient_prints_without_its_one(a, b, rule, first):
    images = tuple(a * x + b for x in (-1, 0, 2))
    card = template_linear_function_range(
        {"a": a, "b": b, "domain": (-1, 0, 2), "images": images}, conv=CAMBRIDGE
    )
    assert card.display_math == rule
    assert card.worked_steps[0] == first


def test_a_positive_value_after_a_coefficient_is_bracketed():
    # -6 times 4 once printed as "-64 - 10": every value after a coefficient now
    # sits in brackets, a negative one as before
    card = template_linear_function_range(
        {"a": -6, "b": -10, "domain": (-4, -2, 4), "images": (14, 2, -34)},
        conv=CAMBRIDGE,
    )
    assert card.worked_steps[2] == "f(4) = -6(4) - 10 = -34"
    assert card.worked_steps[0] == "f(-4) = -6(-4) - 10 = 14"
    # the products, read back off every seed's memo, give its images
    for seed in _SEEDS:
        p, card = _card(seed)
        for line, y in zip(card.worked_steps, p["images"], strict=False):
            m = re.match(r"f\((-?\d+)\) = (-?\d*)\((-?\d+)\)", line)
            if m and m[2] not in ("", "-"):
                assert int(m[2]) * int(m[3]) + p["b"] == y, line


def test_both_signs_of_gradient_and_a_zero_intercept_occur():
    eng = _eng()
    signs, zero_b = set(), False
    for seed in range(2000):
        p = eng.instantiate(linear_function_range.id, seed=seed).params
        signs.add(p["a"] > 0)
        zero_b |= p["b"] == 0
    assert signs == {True, False}
    assert zero_b


def _rate(inst, answer):
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(answer)]))


def test_marks_round_trip_through_the_verifier():
    inst = _eng().instantiate(linear_function_range.id, seed=1)
    right = set(inst.params["answer"])
    wrong = max(right) + 100
    assert _rate(inst, right).marks_awarded == 2
    # the source's B1 for two of the three
    assert _rate(inst, right - {min(right)}).marks_awarded == 1
    assert _rate(inst, (right - {min(right)}) | {wrong}).marks_awarded == 1
    assert _rate(inst, {min(right)}).marks_awarded == 0


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(linear_function_range.id, seed=seed)
        assert linear_function_range_in_scope(inst) == [], seed


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"a": 0}, "constant"),
        ({"a": 12}, "outside [-9, 9]"),
        ({"b": -11}, "outside [-10, 10]"),
        ({"domain": (1, 1, 2)}, "three distinct"),
        ({"domain": (-6, 0, 2)}, "outside the integers"),
        ({"a": 1.5}, "not integers"),
    ],
)
def test_the_predicate_rejects_out_of_scope_draws(change, reason):
    inst = _eng().instantiate(linear_function_range.id, seed=1)
    bad = ProblemInstance.model_validate(
        {**inst.model_dump(), "params": {**inst.params, **change}}
    )
    assert any(reason in r for r in linear_function_range_in_scope(bad))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[linear_function_range.id].template is template_linear_function_range
