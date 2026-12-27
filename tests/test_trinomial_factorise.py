"""
``trinomial_factorise``: ax² + bx + c, a > 1, no common factor. Not from a paper.

The generator's answers are never trusted: the printed trinomial is read back from the
card and its brackets found by trying every pair of whole-number brackets; the memo's
lines must read back to the same trinomial. The mark is round-tripped through the
verifier, the model is held to the same brackets, and the F1 predicate is exercised
both ways.
"""

from __future__ import annotations

import math
import re
from functools import cache

import pytest
import sympy
from sympy.parsing.sympy_parser import (
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

from content.problems.trinomial_factorise import OPS, model, trinomial_factorise
from content.scope.trinomial_factorise import trinomial_factorise_in_scope
from content.steps import factorising as fz
from placement.probes import items_for
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import check, replay
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.model_check import checked
from worksheets.templates.algebra import template_trinomial_factorise

x = sympy.Symbol("x")
_SEEDS = range(1, 301)
_READ = (*standard_transformations, implicit_multiplication_application)
_ENGINE = Engine(
    registry=InMemoryRegistry({trinomial_factorise.id: trinomial_factorise})
)


@cache
def _inst(seed: int):
    return _ENGINE.instantiate(trinomial_factorise.id, seed=seed)


def _read(tex: str) -> sympy.Expr:
    """A printed line, its note and leading '=' dropped, read into SymPy."""
    text = re.sub(r" \\quad \\text\{\(.*\)\}$", "", str(tex))
    text = text.removeprefix("= ").replace("^", "**").strip("{").replace("}", "")
    assert "\\" not in text, text
    return parse_expr(text, local_dict={"x": x}, transformations=_READ)


@cache
def _printed(seed: int) -> tuple[int, int, int]:
    card = template_trinomial_factorise(_inst(seed).params)
    return tuple(int(k) for k in sympy.Poly(_read(card.display_math), x).all_coeffs())


def _brackets(a: int, b: int, c: int) -> list[frozenset]:
    """Every {(p, q), (r, s)}, p and r positive, with (px + q)(rx + s) the trinomial."""
    found = {
        frozenset({(p, q), (a // p, c // q)})
        for p in range(1, a + 1)
        if a % p == 0
        for q in range(-abs(c), abs(c) + 1)
        if q and c % q == 0 and p * (c // q) + q * (a // p) == b
    }
    return list(found)


def _as_exprs(pairs) -> frozenset:
    return frozenset(p * x + q for p, q in pairs)


def test_the_printed_trinomial_has_one_factorisation_and_it_is_the_answer():
    for seed in _SEEDS:
        a, b, c = _printed(seed)
        assert a > 1 and b and c and math.gcd(a, b, c) == 1, seed
        (only,) = _brackets(a, b, c)  # no other whole brackets to be marked wrong
        brackets = list(_as_exprs(only)) * (3 - len(only))  # a square's one, twice
        answer = _inst(seed).params["answer"]
        assert sympy.expand(answer - sympy.prod(brackets)) == 0, seed
        assert model(_inst(seed).params).answers() == {"factors": _as_exprs(only)}, seed


def test_every_memo_line_reads_back_to_the_printed_trinomial():
    for seed in _SEEDS:
        card = template_trinomial_factorise(_inst(seed).params)
        printed = _read(card.display_math)
        for line in card.worked_steps[2:]:
            assert sympy.expand(_read(line) - printed) == 0, (seed, line)


def test_the_two_numbers_have_the_printed_product_and_sum():
    for seed in _SEEDS:
        a, b, c = _printed(seed)
        params = _inst(seed).params
        for detail in ("full", "short"):
            steps = template_trinomial_factorise(params, detail).worked_steps
            assert steps[0] == rf"ac = {a * c}, \quad b = {b}", seed
            product, total = str(steps[1]).split(r" \quad \text{and} \quad ")
            m, n = re.match(r"\(?(-?\d+)\)? \\times \(?(-?\d+)\)? =", product).groups()
            assert (int(m) * int(n), int(m) + int(n)) == (a * c, b), (seed, product)
            assert product.endswith(f"= {a * c}"), (seed, product)
            left, right = total.split(" = ")
            assert _read(left) == int(right) == b, (seed, total)


def test_a_card_worked_by_hand():
    # 6x² + 11x − 10: 15 × (−4) = −60, 15 − 4 = 11
    card = template_trinomial_factorise(
        {"a": 6, "b": 11, "c": -10, "p": 2, "q": 5, "r": 3, "s": -2}
    )
    assert card.display_math == "6x^2 + 11x - 10"
    assert [str(s) for s in card.worked_steps] == [
        r"ac = -60, \quad b = 11",
        r"(-4) \times 15 = -60 \quad \text{and} \quad {-4} + 15 = 11",
        r"6x^2 - 4x + 15x - 10 \quad \text{(split the middle term)}",
        "= 2x(3x - 2) + 5(3x - 2)",
        "= (2x + 5)(3x - 2)",
    ]


def test_perfect_squares_both_signs_and_a_bare_x_all_occur():
    drawn = [_inst(s).params for s in _SEEDS]
    squares = [p for p in drawn if (p["p"], p["q"]) == (p["r"], p["s"])]
    assert squares
    line = str(template_trinomial_factorise(squares[0]).worked_steps[-1])
    assert line.endswith(")^2")
    assert {p["c"] > 0 for p in drawn} == {p["b"] > 0 for p in drawn} == {True, False}
    assert any(1 in (p["p"], p["r"]) for p in drawn)
    assert any(1 not in (p["p"], p["r"]) for p in drawn)


def _mark(seed: int, value) -> int:
    attempt = SolutionAttempt(steps=[SubmittedStep(value)])
    return _inst(seed).verifier.rate(attempt).marks_awarded


def test_the_product_earns_the_mark_and_the_trinomial_copied_back_does_not():
    for seed in range(1, 41):
        p = _inst(seed).params
        assert _mark(seed, p["answer"]) == 1, seed
        assert _mark(seed, sympy.expand(p["answer"])) == 0, seed
        swapped = (p["p"] * x - p["q"]) * (p["r"] * x - p["s"])  # both signs flipped
        assert _mark(seed, swapped) == 0, seed


# ── the model ─────────────────────────────────────────────────────────────────


def test_the_givens_are_the_printed_coefficients_and_replay_gives_the_brackets():
    for seed in _SEEDS:
        m = model(_inst(seed).params)
        assert tuple(m.givens[k] for k in "abc") == _printed(seed), seed
        assert replay(m, OPS)["factors"] == m.answers()["factors"], seed


def test_the_trinomial_copied_back_is_not_its_brackets():
    a, b, c = _printed(1)
    copied = {"factors": frozenset({a * x**2 + b * x + c})}
    assert check(model(_inst(1).params), OPS, copied)[0].status == "wrong"


def test_typed_brackets_are_read_and_correct():
    typed = {"factors": sorted(map(str, _as_exprs(_brackets(*_printed(1))[0])))}
    got = checked("trinomial_factorise", 1, typed)["verdicts"]
    assert [v["status"] for v in got] == ["correct"]


def test_it_gives_the_trinomial_node_its_item():
    items = items_for("factorise.trinomial", 1)
    assert [i.model.problem_id for i in items] == ["trinomial_factorise"]


def test_the_op_worked_by_hand():
    # 2x² + 5x + 3 = (2x + 3)(x + 1); 4x² + 12x + 9 = (2x + 3)²
    assert fz.trinomial(2, 5, 3) == {2 * x + 3, x + 1}
    assert fz.trinomial(4, 12, 9) == {2 * x + 3}


@pytest.mark.parametrize(
    "args", [(1, 5, 6), (2, 4, -6), (6, 10, 4), (4, 0, -9), (2, 5, 0), (-2, 5, 3)]
)
def test_the_op_refuses_another_shape(args):
    with pytest.raises(fz.FactoriseShapeError):
        fz.trinomial(*args)


def test_the_op_is_loud_when_there_are_no_brackets():
    with pytest.raises(fz.NotFactorisableError):
        fz.trinomial(2, 1, 1)


# ── scope ─────────────────────────────────────────────────────────────────────


def test_every_draw_is_in_scope():
    for seed in _SEEDS:
        assert trinomial_factorise_in_scope(_inst(seed)) == [], seed


@pytest.mark.parametrize(
    "abc, reason",
    [
        ((1, 5, 6), "not above 1"),
        ((4, 0, -9), "a term is missing"),
        ((6, 10, 4), "share the factor 2"),
        ((2, 1, 1), "not a perfect square"),
        ((25, 50, 9), "ac = 225"),
        ((2.0, 5, 3), "not all integers"),
    ],
)
def test_the_predicate_names_what_is_out_of_scope(abc, reason):
    inst = _inst(1)
    bad = inst.model_copy(update={"params": {**inst.params, **dict(zip("abc", abc))}})
    assert any(reason in r for r in trinomial_factorise_in_scope(bad)), abc
