"""
``quadratic_inequality`` and its p/q-roots sibling on the problem model: factors,
critical values, the sign analysis. Checked against the printed inequality, not the
generator.
"""

import re

import pytest
import sympy

from content.problems import quadratic_inequality as fam
from content.steps.quadratics import NotFactorableError
from placement.probes import items_for
from problem_instantiation_tool.model import check, replay, same
from tests.algebra_card import X, read_expr
from worksheets.templates.algebra import template_quadratic_inequality as template
from worksheets.variants import variant

MODEL = {
    "quadratic_inequality": fam.model,
    "quadratic_inequality_rational": fam.rational_model,
}
both = pytest.mark.parametrize("pid", MODEL)
_SEEDS = range(1, 81)
_PRINTED = {"<": "lt", r"\le": "le", ">": "gt", r"\ge": "ge"}
_HOLDS = {
    "lt": lambda v: v < 0,
    "le": lambda v: v <= 0,
    "gt": lambda v: v > 0,
    "ge": lambda v: v >= 0,
}


def _drawn(pid):
    for seed in _SEEDS:
        params = variant(pid, seed).params
        yield seed, params, MODEL[pid](params)


def _read(tex: str) -> tuple[sympy.Expr, str]:
    """The printed inequality as (left − right, relation)."""
    left, rel, right = re.split(r"(<|>|\\le|\\ge)", tex)
    return read_expr(left) - read_expr(right), _PRINTED[rel]


@both
def test_the_given_is_the_printed_inequality_in_either_display(pid):
    for seed, params, m in _drawn(pid):
        for display in ("standard", "rearrange"):
            expr, rel = _read(template(params, display=display).display_math)
            assert same(m.givens["quadratic"], expr), (seed, display)
            assert m.givens["relation"] == rel, (seed, display)


@both
def test_the_factors_multiply_back_and_the_zeros_are_the_critical_values(pid):
    for seed, params, m in _drawn(pid):
        expr, _ = _read(template(params).display_math)
        r = m.results()
        assert len(r["factors"]) == 2, seed
        assert same(r["constant"] * sympy.prod(r["factors"]), expr), seed
        assert r["critical_values"] == frozenset(sympy.solve(expr, X)), seed


@both
def test_the_solution_set_holds_exactly_where_the_inequality_does(pid):
    # tried at each critical value and at a point in each region
    for seed, params, m in _drawn(pid):
        expr, rel = _read(template(params).display_math)
        lo, hi = sorted(sympy.solve(expr, X))
        for at in (lo - 1, lo, (lo + hi) / 2, hi, hi + 1):
            want = bool(_HOLDS[rel](expr.subs(X, at)))
            assert (at in m.results()["solution_set"]) == want, (seed, at)


@both
def test_replay_and_the_graded_answers_agree(pid):
    seen = set()
    for seed, params, m in _drawn(pid):
        got = replay(m, fam.OPS)
        assert all(same(got[n], v) for n, v in m.results().items()), seed
        for name in ("critical_values", "solution_set"):
            assert m.answers()[name] == params[name], seed
        seen.add((params["a"] > 0, m.givens["relation"]))
    assert len(seen) == 8  # each relation, with the parabola opening each way


def test_fractional_critical_values_and_their_region():
    # 8x² − 2x > 0 (2025 Nov P1 1.1.3, numbers only): 2·x·(4x − 1)
    r = fam.rational_model({"a": 8, "b": -2, "c": 0, "direction": ">"}).results()
    quarter = sympy.Rational(1, 4)
    assert (r["constant"], r["factors"]) == (2, {X, 4 * X - 1})
    assert r["critical_values"] == {0, quarter}
    assert r["solution_set"] == sympy.Union(
        sympy.Interval.open(-sympy.oo, 0), sympy.Interval.open(quarter, sympy.oo)
    )


def test_the_question_copied_out_is_not_its_factors():
    # x² + 10x + 24 < 0
    m = fam.model({"a": 1, "b": 10, "c": 24, "direction": "<"})
    copied = {"constant": 1, "factors": frozenset({X**2 + 10 * X + 24})}
    got = {v.name: v.status for v in check(m, fam.OPS, copied)}
    assert got["factors"] == "wrong"


def test_wrong_critical_values_are_followed_through_to_the_region():
    # x² + 10x + 24 < 0, the factors' signs slipped: x = 4 or 6, so 4 < x < 6
    m = fam.model({"a": 1, "b": 10, "c": 24, "direction": "<"})
    typed = {
        "constant": 1,
        "factors": frozenset({X + 4, X + 6}),
        "critical_values": frozenset({4, 6}),
        "solution_set": sympy.Interval.open(4, 6),
    }
    got = {v.name: v.status for v in check(m, fam.OPS, typed)}
    assert got == {
        "constant": "correct",
        "factors": "correct",
        "critical_values": "wrong",
        "solution_set": "follow_through",
    }


@both
def test_both_inequality_nodes_give_an_item(pid):
    for node, asked in (
        ("inequality.critical_values", ("critical_values",)),
        ("inequality.sign_analysis", ("solution_set",)),
    ):
        items = [i for i in items_for(node, 1) if i.model.problem_id == pid]
        assert [i.asked_names() for i in items] == [asked]


def test_a_quadratic_without_rational_factors_is_refused():
    with pytest.raises(NotFactorableError):
        fam.OPS["factorised"](X**2 - 2)
