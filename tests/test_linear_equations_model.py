"""
The linear-equation families on the problem model.

Every expected value is worked from what the card prints: the equation is parsed
back off it and solved or rearranged by SymPy, never read from the generator's
values. The stored results are then held to a replay of the ops. Numbers only.
"""

import functools
import re

import pytest
import sympy
from sympy.parsing.sympy_parser import (
    implicit_multiplication,
    parse_expr,
    standard_transformations,
)

from content.model_catalogue import MODELS
from content.problems import linear_equations as fam
from placement.probes import items_for
from problem_instantiation_tool.model import check, replay, same
from worksheets.generate import PROBLEMS
from worksheets.variants import _engine, variant

_SEEDS = range(1, 201)
_IDS = (
    "linear_expand",
    "linear_literal",
    "linear_rational",
    "linear_double_inequality",
)
x, q = sympy.symbols("x q")


@functools.cache
def _drawn(pid, seed):
    """The card's equation as printed, and the model."""
    params = variant(pid, seed).params
    return PROBLEMS[pid].template(params).display_math, MODELS[pid].model(params)


def _read(latex) -> sympy.Expr:
    """One printed side as an expression, its brackets left as they are."""
    text = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"((\1)/(\2))", latex)
    return parse_expr(
        text.replace("^", "**"),
        {"x": x, "q": q},
        standard_transformations + (implicit_multiplication,),
    )


def _sides(printed):
    return [_read(side) for side in printed.split(" = ")]


def _statuses(m, typed):
    return {v.name: v.status for v in check(m, fam.OPS, typed)}


def _items(node, pid):
    return [i.asked_names() for i in items_for(node, 1) if i.model.problem_id == pid]


@pytest.mark.parametrize("pid", _IDS)
def test_replaying_the_ops_gives_every_stored_result(pid):
    for seed in _SEEDS:
        _, m = _drawn(pid, seed)
        got = replay(m, fam.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


@pytest.mark.parametrize("pid", _IDS)
def test_the_answers_are_what_the_verifier_grades(pid):
    for seed in _SEEDS:
        inst = _engine().instantiate(pid, seed=seed)
        got = list(MODELS[pid].model(inst.params).answers().values())
        assert got == list(inst.verifier.canonicals), seed


# ── linear_expand ─────────────────────────────────────────────────────────────


def test_expand_each_line_holds_the_printed_equation():
    for seed in _SEEDS:
        printed, m = _drawn("linear_expand", seed)
        left, right = _sides(printed)
        g, r = m.givens, m.results()
        # the givens are the printed sides
        assert sympy.expand(g["a"] + g["left_factor"] * g["left_bracket"] - left) == 0
        assert sympy.expand(g["right_factor"] * g["right_bracket"] - right) == 0
        # each line's two sides are the printed ones, term by term
        left, right = sympy.Poly(left, x), sympy.Poly(right, x)
        assert [r["left_x"], r["left_total"]] == left.all_coeffs(), seed
        assert r["left_const"] == left.eval(0) - g["a"], seed
        assert [r["right_x"], r["right_const"]] == right.all_coeffs(), seed
        assert [r["x_coeff"], -r["rest"]] == (left - right).all_coeffs(), seed
        assert [r["answer"]] == sympy.solve(left - right, x), seed


def test_expand_a_sign_slip_in_the_bracket_is_followed_through():
    # −b(cx − d) with the second sign dropped, −bcx − bd; the rest worked honestly
    _, m = _drawn("linear_expand", 1)
    r, g = m.results(), m.givens
    total = g["a"] - r["left_const"]
    rest = r["right_const"] - total
    typed = {
        "left_x": r["left_x"],
        "left_const": -r["left_const"],
        "right_x": r["right_x"],
        "right_const": r["right_const"],
        "left_total": total,
        "x_coeff": r["x_coeff"],
        "rest": rest,
        "answer": sympy.Rational(rest, r["x_coeff"]),
    }
    assert _statuses(m, typed) == {
        "left_x": "correct",
        "left_const": "wrong",
        "right_x": "correct",
        "right_const": "correct",
        "left_total": "follow_through",
        "x_coeff": "correct",
        "rest": "follow_through",
        "answer": "follow_through",
    }


def test_expand_gives_items_for_its_nodes():
    pid = "linear_expand"
    assert _items("rearrange.expand", pid) == [
        ("left_x", "left_const"),
        ("right_x", "right_const"),
    ]
    assert _items("algebra.collect_like_terms", pid) == [("x_coeff", "rest")]
    assert _items("equation.balance", pid) == [("x_coeff", "rest"), ("answer",)]


# ── linear_literal ────────────────────────────────────────────────────────────


def test_literal_each_line_holds_the_printed_equation():
    for seed in _SEEDS:
        printed, m = _drawn("linear_literal", seed)
        left, right = _sides(printed)
        g, r = m.givens, m.results()
        assert sympy.expand(g["left_x"] * x + g["left_rest"] - left) == 0, seed
        assert sympy.expand(g["right_x"] * x + g["right_rest"] - right) == 0, seed
        moved = sympy.Poly(left - right, x)
        assert [r["x_coeff"], -r["rest"]] == moved.all_coeffs(), seed
        assert [r["answer"]] == sympy.solve(left - right, x), seed


def test_literal_x_terms_added_across_the_equals_are_followed_through():
    # (a + c)x = bq, then x made the subject honestly
    _, m = _drawn("linear_literal", 1)
    k, rest = m.givens["left_x"] + m.givens["right_x"], m.results()["rest"]
    assert _statuses(m, {"x_coeff": k, "rest": rest, "answer": rest / k}) == {
        "x_coeff": "wrong",
        "rest": "correct",
        "answer": "follow_through",
    }


def test_literal_gives_items_for_its_nodes():
    pid = "linear_literal"
    assert _items("rearrange.make_subject", pid) == [("answer",)]
    assert _items("equation.balance", pid) == [("x_coeff", "rest")]


# ── linear_rational ───────────────────────────────────────────────────────────


def test_rational_each_line_holds_the_printed_equation():
    for seed in _SEEDS:
        printed, m = _drawn("linear_rational", seed)
        left, right = _sides(printed)
        g, r = m.givens, m.results()
        shown = g["num_1"] / g["den_1"] + g["num_2"] / g["den_2"]
        assert sympy.cancel(shown - left) == 0, seed
        lcd = sympy.denom(sympy.together(right))
        assert sympy.cancel(right * lcd - g["right_num"]) == 0, seed
        assert set(r["restrictions"]) == set(sympy.solve(lcd, x)), seed
        # times the printed right side's denominator, the left side has no fractions
        cleared = sympy.Poly(sympy.cancel(left * lcd), x)
        assert sympy.expand(r["cleared_left"] - cleared.as_expr()) == 0, seed
        assert [r["square_coeff"], r["left_x"], 0] == cleared.all_coeffs(), seed
        line = cleared - sympy.Poly(g["right_num"], x)
        assert [r["x_coeff"], -r["rest"]] == line.all_coeffs(), seed
        # the cleared line is linear, so its one root that is allowed is the answer
        assert line.degree() == 1 and line.eval(r["answer"]) == 0, seed
        assert r["answer"] not in r["restrictions"], seed
        assert left.subs(x, r["answer"]) == right.subs(x, r["answer"]), seed


def test_rational_a_wrong_x_coefficient_is_followed_through():
    # the brackets multiplied out with a plus: +(Aq + Bp)x; the rest worked honestly
    _, m = _drawn("linear_rational", 1)
    r = m.results()
    typed = {n: v for n, v in r.items() if n not in ("left_x", "x_coeff", "answer")}
    typed |= {"left_x": -r["left_x"], "x_coeff": -r["left_x"], "answer": -r["answer"]}
    got = _statuses(m, typed)
    assert got.pop("left_x") == "wrong"
    assert got.pop("x_coeff") == got.pop("answer") == "follow_through"
    assert set(got.values()) == {"correct"}


def test_rational_squares_that_do_not_cancel_leave_nothing_to_follow():
    # a wrong x² coefficient leaves a quadratic, so the linear line can't follow it
    _, m = _drawn("linear_rational", 1)
    r = m.results()
    typed = {**r, "square_coeff": r["square_coeff"] + 1, "x_coeff": r["x_coeff"] + 1}
    verdicts = {v.name: v for v in check(m, fam.OPS, typed)}
    assert verdicts["square_coeff"].status == verdicts["x_coeff"].status == "wrong"
    assert verdicts["x_coeff"].followed is None


def test_rational_gives_items_for_its_nodes():
    pid = "linear_rational"
    assert _items("rearrange.clear_fractions", pid) == [("cleared_left",)]
    assert _items("rearrange.expand", pid) == [("square_coeff", "left_x")]
    assert _items("equation.balance", pid) == [("x_coeff", "rest"), ("answer",)]


# ── linear_double_inequality ──────────────────────────────────────────────────


def test_inequality_each_line_holds_the_printed_inequality():
    kinds = set()
    for seed in _SEEDS:
        printed, m = _drawn("linear_double_inequality", seed)
        p, middle, q = (_read(part) for part in printed.split(" < "))
        a, b = sympy.Poly(middle, x).all_coeffs()
        g, r = m.givens, m.results()
        assert (g["p"], g["a"], g["b"], g["q"]) == (p, a, b, q), seed
        # no line for b = 0: there is nothing to subtract
        assert ("first_part" in r) is (b != 0), seed
        if b != 0:
            assert (r["first_part"], r["second_part"]) == (p - b, q - b), seed
        # each end is where the middle part meets the outer part beside it
        assert middle.subs(x, r["first_end"]) == p, seed
        assert middle.subs(x, r["second_end"]) == q, seed
        assert r["signs"] == ("reversed" if a < 0 else "kept"), seed
        # ax + b is linear, so p < ax + b < q holds exactly between those two ends
        lower, upper = r["answer_lower"], r["answer_upper"]
        assert {lower, upper} == {r["first_end"], r["second_end"]}, seed
        assert lower < upper, seed
        assert p < middle.subs(x, (lower + upper) / 2) < q, seed
        kinds.add((bool(a < 0), bool(b == 0)))
    assert len(kinds) == 4  # both signs of a, with and without b


def _negative_a():
    """A draw divided by a negative, so its signs reverse."""
    return next(
        m
        for seed in _SEEDS
        for _, m in [_drawn("linear_double_inequality", seed)]
        if m.givens["a"] < 0
    )


def test_inequality_signs_not_reversed_leave_no_range_to_follow():
    m = _negative_a()
    r = m.results()
    typed = {
        **r,
        "signs": "kept",
        "answer_lower": r["first_end"],
        "answer_upper": r["second_end"],
    }
    got = _statuses(m, typed)
    assert got["first_end"] == got["second_end"] == "correct"
    assert got["signs"] == got["answer_lower"] == got["answer_upper"] == "wrong"


def test_inequality_a_wrong_end_is_followed_through():
    m = _negative_a()
    r = m.results()
    # reversed, so the first end is the upper one: one too big, and carried on
    wrong = r["first_end"] + 1
    got = _statuses(m, {**r, "first_end": wrong, "answer_upper": wrong})
    assert got["first_end"] == "wrong"
    assert got["answer_upper"] == "follow_through"
    assert got["answer_lower"] == "correct"


def test_inequality_gives_an_item_for_its_node():
    assert _items("inequality.notation", "linear_double_inequality") == [
        ("answer_lower", "answer_upper")
    ]
