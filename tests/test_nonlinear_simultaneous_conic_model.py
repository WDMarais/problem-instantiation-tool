"""
``nonlinear_simultaneous_conic`` on the problem model: a letter from the line, put
into the second-degree equation, multiplied out, one side, roots, pairs. Worked from
the printed system.
"""

import sympy

from content.problems import nonlinear_simultaneous as fam
from placement.probes import items_for
from problem_instantiation_tool.model import check, replay, same
from tests.algebra_card import X, Y, read_equation
from worksheets.templates.algebra import (
    template_nonlinear_simultaneous_conic as template,
)
from worksheets.variants import variant

PID = "nonlinear_simultaneous_conic"
_SEEDS = range(1, 81)


def _drawn():
    for seed in _SEEDS:
        params = variant(PID, seed).params
        yield seed, params, fam.conic_model(params)


def _read(params):
    """The printed line and second-degree equation, each as its two sides."""
    line, conic = template(params).display_math.split(r" \quad \text{and} \quad ")
    return read_equation(line), read_equation(conic)


def _letters(m):
    return (X, Y) if m.givens["isolate"] == "x" else (Y, X)


def test_the_givens_are_the_printed_system():
    for seed, params, m in _drawn():
        (line, c), (conic, d) = _read(params)
        g = m.givens
        assert same(g["a"] * X + g["b"] * Y, line) and g["c"] == c, seed
        assert same(g["conic"], conic) and g["constant"] == d, seed


def test_each_step_to_the_quadratic_holds_on_the_printed_system():
    for seed, params, m in _drawn():
        (line, c), (conic, d) = _read(params)
        u, v = _letters(m)
        r = m.results()
        (sub,) = sympy.solve(line - c, u)
        assert same(r["sub"], sub), seed
        # no fractions in what is put in
        assert all(k.is_integer for k in sympy.Poly(r["sub"], v).coeffs()), seed
        assert same(r["in_one_letter"], conic.subs(u, sub)), seed
        # the bracket is still there, not multiplied out
        assert r["in_one_letter"].has(r["sub"]), seed
        left, right = (
            sum(k * v**n for k, n in zip(r[side], (2, 1, 0), strict=True))
            for side in ("left_terms", "right_terms")
        )
        assert same(left, conic.subs(u, sub)) and same(right, d), seed
        ratio = sympy.cancel(sympy.expand(conic.subs(u, sub) - d) / r["quadratic"])
        assert ratio.is_Rational and ratio != 0, seed


def test_the_answers_match_a_solve_of_the_printed_system():
    for seed, params, m in _drawn():
        (line, c), (conic, d) = _read(params)
        found = sympy.solve([line - c, conic - d], [X, Y], dict=True)
        _, v = _letters(m)
        r = m.results()
        assert r["values"] == frozenset(s[v] for s in found), seed
        assert r["x_values"] == frozenset(s[X] for s in found), seed
        assert r["y_values"] == frozenset(s[Y] for s in found), seed
        assert r["solution_pairs"] == frozenset((s[X], s[Y]) for s in found), seed


def test_the_memo_prints_the_models_subject_and_quadratic():
    for seed, params, m in _drawn():
        u, _ = _letters(m)
        steps = template(params).worked_steps
        r = m.results()
        assert sympy.latex(sympy.Eq(u, r["sub"])) in steps[0], seed
        assert sympy.latex(sympy.Eq(r["quadratic"], 0)) in steps[1], seed


def test_replay_and_the_graded_answers_agree():
    isolated = set()
    for seed, params, m in _drawn():
        got = replay(m, fam.CONIC_OPS)
        assert all(same(got[n], v) for n, v in m.results().items()), seed
        for name in ("x_values", "solution_pairs"):
            assert m.answers()[name] == params[name], seed
        isolated.add((m.givens["isolate"], m.givens["a"] < 0 or m.givens["b"] < 0))
    # each letter, from a line with and without a minus sign
    assert len(isolated) == 4


def test_a_sign_slip_in_the_subject_is_followed_through():
    # x − y = 1 and x² + xy + y² = 7: y = x − 1, slipped to y = 1 − x
    m = fam.conic_model({"a": 1, "b": -1, "c": 1, "A": 1, "B": 1, "C": 1, "D": 7})
    assert m.results()["solution_pairs"] == {(2, 1), (-1, -2)}
    typed = {"sub": 1 - X, "in_one_letter": X**2 + X * (1 - X) + (1 - X) ** 2}
    got = {v.name: v.status for v in check(m, fam.CONIC_OPS, typed)}
    assert got["sub"] == "wrong"
    assert got["in_one_letter"] == "follow_through"


def test_each_node_gives_an_item():
    for node, asked in (
        ("rearrange.make_subject", ("sub",)),
        ("substitute.eliminate", ("in_one_letter",)),
        ("rearrange.expand", ("left_terms", "right_terms")),
        ("algebra.collect_like_terms", ("left_terms", "right_terms")),
        ("rearrange.standard_form.quadratic", ("quadratic",)),
        ("substitute.back", ("solution_pairs",)),
    ):
        items = [i for i in items_for(node, 1) if i.model.problem_id == PID]
        assert [i.asked_names() for i in items] == [asked], node
