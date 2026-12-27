"""
``nonlinear_simultaneous_words`` on the problem model: each sentence to an equation,
the first put into the second, multiplied out, one side, y, then the pairs. Worked
from the printed sentences.
"""

from __future__ import annotations

import sympy

from content.problems import nonlinear_simultaneous_words as fam
from placement.probes import items_for
from problem_instantiation_tool.model import check, replay, same
from tests.test_nonlinear_simultaneous_words import _read
from worksheets.templates.algebra import (
    template_nonlinear_simultaneous_words as template,
)
from worksheets.variants import variant

PID = "nonlinear_simultaneous_words"
X, Y = sympy.symbols("x y")
_SEEDS = range(1, 81)
# the source: x is 2 more than y; 5xy is 6 more than x²
SOURCE = {"n": 5, "k": 2, "d": 6, "square": "x"}


def _drawn():
    for seed in _SEEDS:
        params = variant(PID, seed).params
        yield seed, params, fam.model(params)


def test_the_first_two_moves_are_the_printed_sentences():
    seen = set()
    for seed, params, m in _drawn():
        line, product = _read(params["statement"])
        r = m.results()
        assert same(r["sub"], line.rhs), seed
        assert same(m.givens["product"], product.lhs), seed
        assert same(r["product_is"], product.rhs), seed
        seen.add((m.givens["x_how"], m.givens["product_how"]))
    assert {how for how, _ in seen} == {"more", "less"}
    assert {how for _, how in seen} == {"more", "less", "equal"}


def test_each_step_to_the_quadratic_holds_on_the_printed_equations():
    for seed, params, m in _drawn():
        line, product = _read(params["statement"])
        r = m.results()
        left, right = (s.subs(X, line.rhs) for s in (product.lhs, product.rhs))
        assert same(r["left_in_y"], left) and same(r["right_in_y"], right), seed
        # the bracket is still there, not multiplied out
        assert r["left_in_y"].has(line.rhs), seed
        for side, want in (("left_terms", left), ("right_terms", right)):
            a, b, c = r[side]
            assert same(a * Y**2 + b * Y + c, want), (seed, side)
        ratio = sympy.cancel(sympy.expand(left - right) / r["quadratic"])
        assert ratio.is_Rational and ratio != 0, seed


def test_the_answers_match_a_solve_of_the_printed_equations():
    for seed, params, m in _drawn():
        found = sympy.solve(list(_read(params["statement"])), [X, Y], dict=True)
        assert m.answers() == {
            "y_values": frozenset(s[Y] for s in found),
            "solution_pairs": frozenset((s[X], s[Y]) for s in found),
        }, seed
        assert all(same(v, params[k]) for k, v in m.answers().items()), seed


def test_the_memo_prints_the_models_line_and_quadratic():
    for seed, params, m in _drawn():
        steps = [str(getattr(s, "tex", s)) for s in template(params).worked_steps]
        r = m.results()
        assert any(sympy.latex(sympy.Eq(X, r["sub"])) in s for s in steps), seed
        assert any(sympy.latex(sympy.Eq(r["quadratic"], 0)) in s for s in steps), seed


def test_replay_gives_every_stored_result():
    for seed, _, m in _drawn():
        got = replay(m, fam.OPS)
        assert all(same(got[n], v) for n, v in m.results().items()), seed


def test_the_source_numbers():
    # 2025 November P1 1.2 (numbers only): (3; 1) and (−1/2; −5/2)
    r = fam.model(SOURCE).results()
    assert r["left_terms"] == (5, 10, 0) and r["right_terms"] == (1, 4, 10)
    assert same(r["quadratic"], 2 * Y**2 + 3 * Y - 5)
    half = sympy.Rational(1, 2)
    assert r["solution_pairs"] == {(3, 1), (-half, -5 * half)}


def test_a_sentence_read_the_wrong_way_round_is_followed_through():
    # "2 more than y" written x = y − 2, then worked honestly:
    # 5y(y − 2) = (y − 2)² + 6 is 5y² − 10y = y² − 4y + 10, so 2y² − 3y − 5 = 0
    typed = {
        "sub": Y - 2,
        "product_is": X**2 + 6,
        "left_in_y": 5 * Y * (Y - 2),
        "right_in_y": (Y - 2) ** 2 + 6,
        "left_terms": (5, -10, 0),
        "right_terms": (1, -4, 10),
        "quadratic": 2 * Y**2 - 3 * Y - 5,
        "y_values": frozenset({sympy.Rational(5, 2), sympy.Integer(-1)}),
    }
    got = {v.name: v.status for v in check(fam.model(SOURCE), fam.OPS, typed)}
    assert got.pop("sub") == "wrong"
    assert got.pop("product_is") == "correct"
    assert got.pop("solution_pairs") == "missing"
    assert got.pop("left_terms") == got.pop("right_terms") == "follow_through"
    assert set(got.values()) == {"follow_through"}


def test_brackets_sent_as_their_expansion_are_wrong():
    m = fam.model(SOURCE)
    r = m.results()
    typed = {"left_terms": r["left_in_y"], "right_terms": r["right_in_y"]}
    got = {v.name: v.status for v in check(m, fam.OPS, typed) if v.name in typed}
    assert set(got.values()) == {"wrong"}


def test_each_node_gives_an_item():
    for node, asked in (
        ("substitute.eliminate", ("left_in_y", "right_in_y")),
        ("rearrange.expand", ("left_terms", "right_terms")),
        ("rearrange.standard_form.quadratic", ("quadratic",)),
        ("substitute.back", ("solution_pairs",)),
    ):
        items = [i for i in items_for(node, 1) if i.model.problem_id == PID]
        assert [i.asked_names() for i in items] == [asked], node
