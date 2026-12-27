"""
``quadratic_formula`` on the problem model: the discriminant, the roots by the
formula, each rounded. Checked against the printed equation, not the generator.
"""

import sympy

from content.problems import quadratic_formula as fam
from content.steps.quadratics import NotQuadraticError
from placement.next_lines import grade, next_lines
from placement.probes import items_for
from problem_instantiation_tool.model import check, replay, same
from tests.algebra_card import X, read_equation
from worksheets.templates.algebra import template_quadratic_formula as template
from worksheets.variants import variant

PID = "quadratic_formula"
_SEEDS = range(1, 81)


def _drawn():
    for seed in _SEEDS:
        params = variant(PID, seed).params
        yield seed, params, fam.model(params)


def test_the_given_is_the_printed_equation_in_either_display():
    for seed, params, m in _drawn():
        left, right = read_equation(template(params).display_math)
        assert right == 0 and same(m.givens["quadratic"], left), seed
        left, right = read_equation(template(params, display="rearrange").display_math)
        assert same(m.givens["quadratic"], left - right), seed


def test_every_move_matches_a_solve_of_the_printed_equation():
    for seed, params, m in _drawn():
        left, _ = read_equation(template(params).display_math)
        r = m.results()
        assert r["discriminant"] == sympy.discriminant(left, X), seed
        small, large = sorted(sympy.solve(left, X))
        assert same(r["exact_small"], small) and same(r["exact_large"], large), seed
        assert r["root_small"] == float(f"{float(small):.2f}"), seed
        assert r["root_large"] == float(f"{float(large):.2f}"), seed


def test_replay_and_the_graded_answers_agree():
    for seed, params, m in _drawn():
        got = replay(m, fam.OPS)
        assert all(same(got[n], v) for n, v in m.results().items()), seed
        assert m.answers() == {n: params[n] for n in ("root_small", "root_large")}, seed


def test_a_slip_in_the_discriminant_is_followed_through():
    # 2x² − 4x − 9 = 0 with −4ac read as −72: D = 16 − 72 has no root to follow;
    # D = 100 gives x = (4 ± 10)/4
    m = fam.model({"a": 2, "b": -4, "c": -9})
    typed = {
        "discriminant": 100,
        "exact_small": sympy.Rational(-3, 2),
        "exact_large": sympy.Rational(7, 2),
        "root_small": -1.5,
        "root_large": 3.5,
    }
    got = [v.status for v in check(m, fam.OPS, typed)]
    assert got == ["wrong"] + ["follow_through"] * 4
    bad = check(m, fam.OPS, {"discriminant": -56, "root_small": 1})
    assert {v.name: v.status for v in bad}["root_small"] == "wrong"


def test_the_formula_node_gives_an_item():
    (item,) = [
        i for i in items_for("solve.quadratic_formula", 1) if i.model.problem_id == PID
    ]
    left, _ = read_equation(template(variant(PID, 1).params).display_math)
    small, large = sorted(sympy.solve(left, X))
    got = grade(item, fam.OPS, {"exact_small": small, "exact_large": large})
    assert [v.status for v in got] == ["correct", "correct"]
    assert set(item.shown) == {"discriminant"}
    assert next_lines(item.model, "solve", 0).asked_names() == ("discriminant",)


def test_an_op_refuses_what_is_not_a_quadratic():
    for bad in (3 * X + 1, sympy.Integer(4), X**2 + sympy.Symbol("y")):
        try:
            fam.OPS["discriminant"](bad)
        except NotQuadraticError:
            continue
        raise AssertionError(bad)
