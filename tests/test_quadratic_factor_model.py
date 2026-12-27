"""
``quadratic_factor`` on the problem model: the factorising line, then the roots.

The equation is read back from what the card prints, and the model's factors and
roots are held to it by multiplying out and by substituting, not to the generator's
roots. Numbers only.
"""

from __future__ import annotations

import re
from functools import cache

import pytest
import sympy

from content.problems.quadratic_roots import OPS, model
from content.steps import factorising as fz
from placement.next_lines import grade, next_lines
from problem_instantiation_tool.model import check, replay, same
from worksheets.model_check import checked
from worksheets.templates.algebra import template_quadratic_factor
from worksheets.variants import variant

x = sympy.Symbol("x")
_SEEDS = range(1, 301)
# the first seeds of each shape (test_every_shape_is_drawn holds them to the card)
MONIC, SCALED, SQUARES, COMMON, REPEATED = 1, 3, 6, 7, 26
_EACH = (MONIC, SCALED, SQUARES, COMMON, REPEATED)


@cache
def _drawn(seed: int):
    """(the printed quadratic, the model)."""
    params = variant("quadratic_factor", seed).params
    left, right = template_quadratic_factor(params).display_math.split("=")
    assert right.strip() == "0"
    text = re.sub(r"(\d)x", r"\1*x", left).replace("^", "**")
    return sympy.Poly(sympy.sympify(text), x), model(params)


def _shape(poly: sympy.Poly) -> str:
    a, b, c = poly.all_coeffs()
    if c == 0:
        return "common_factor"
    if b == 0:
        return "difference_of_squares"
    if a == 1:
        return "monic_trinomial"
    assert b % a == 0 and c % a == 0, poly  # 2x² + 5x + 3 would need an op of its own
    return "scaled_trinomial"


def test_the_givens_are_the_printed_coefficients():
    for seed in _SEEDS:
        poly, m = _drawn(seed)
        assert [m.givens[k] for k in "abc"] == poly.all_coeffs(), seed


def test_the_factorising_move_is_the_printed_quadratics_shape():
    for seed in _SEEDS:
        poly, m = _drawn(seed)
        ops = [mv.op for mv in m.ask("solve").moves]
        assert ops == [_shape(poly), "each_zero"], seed


def test_the_factors_multiply_back_to_the_printed_quadratic():
    for seed in _SEEDS:
        poly, m = _drawn(seed)
        got = m.answers()
        factors = list(got["factors"])
        if len(factors) == 1:  # a repeated factor is in the set once
            factors *= 2
        assert sympy.Poly(got["k"] * sympy.prod(factors), x) == poly, seed


def test_the_roots_are_every_whole_number_that_solves_the_printed_equation():
    for seed in _SEEDS:
        poly, m = _drawn(seed)
        assert m.answers()["roots"] == {
            n for n in range(-60, 61) if poly.eval(n) == 0
        }, seed


def test_replaying_the_ops_gives_every_stored_result():
    for seed in _SEEDS:
        _, m = _drawn(seed)
        got = replay(m, OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_every_shape_is_drawn():
    shapes = {s: _shape(_drawn(s)[0]) for s in _EACH}
    assert shapes == {
        MONIC: "monic_trinomial",
        SCALED: "scaled_trinomial",
        SQUARES: "difference_of_squares",
        COMMON: "common_factor",
        REPEATED: "scaled_trinomial",
    }
    assert len(_drawn(REPEATED)[1].answers()["roots"]) == 1


# ── what a student can type for the factorising line ──────────────────────────


def _factor_item(seed: int):
    poly, m = _drawn(seed)
    return poly, next_lines(m, "solve", 0)


@pytest.mark.parametrize("seed", _EACH)
def test_the_printed_quadratic_copied_back_is_not_a_factorisation(seed):
    poly, item = _factor_item(seed)
    a, b, c = poly.all_coeffs()
    copied = {"k": a, "factors": frozenset({x**2 + b / a * x + c / a})}
    status = {v.name: v.status for v in grade(item, OPS, copied)}
    assert status == {"k": "correct", "factors": "wrong"}


def test_sign_slips_in_the_brackets_are_followed_through_to_the_roots():
    # (x + r) written for (x − r), then solved honestly from those brackets
    _, m = _drawn(MONIC)
    want = m.answers()
    flipped = frozenset(x + r for r in want["roots"])
    typed = {
        "k": want["k"],
        "factors": flipped,
        "roots": frozenset(-r for r in want["roots"]),
    }
    status = {v.name: v.status for v in check(m, OPS, typed)}
    assert status == {"k": "correct", "factors": "wrong", "roots": "follow_through"}


@pytest.mark.parametrize("seed", _EACH)
def test_typed_brackets_and_roots_are_read_and_correct(seed):
    # through /api/check's reader, as text: the brackets an array, in any order
    _, m = _drawn(seed)
    want = m.answers()
    typed = {
        "k": str(want["k"]),
        "factors": sorted(map(str, want["factors"]), reverse=True),
        "roots": " or ".join(map(str, sorted(want["roots"]))),
    }
    got = checked("quadratic_factor", seed, typed)["verdicts"]
    assert [v["status"] for v in got] == ["correct"] * 3


# ── the ops on their own (worked by hand) ─────────────────────────────────────


def test_the_trinomials_worked_by_hand():
    # x² − 2x − 48 = (x − 8)(x + 6) and 2x² + 4x − 6 = 2(x + 3)(x − 1)
    assert fz.monic_trinomial(1, -2, -48) == (1, {x - 8, x + 6})
    assert fz.scaled_trinomial(2, 4, -6) == (2, {x + 3, x - 1})


@pytest.mark.parametrize(
    "op, args",
    [
        (fz.monic_trinomial, (1, 0, -4)),
        (fz.monic_trinomial, (1, -4, 0)),
        (fz.monic_trinomial, (2, 4, -6)),
        (fz.scaled_trinomial, (2, 0, -8)),
        (fz.scaled_trinomial, (1, -2, -48)),
        (fz.scaled_trinomial, (2, 5, 3)),
        (fz.scaled_trinomial, (0, 1, 2)),
        (fz.common_factor, (2, 0)),
        (fz.difference_of_squares, (2, 0)),
    ],
)
def test_an_op_refuses_another_shape(op, args):
    with pytest.raises(fz.FactoriseShapeError):
        op(*args)


@pytest.mark.parametrize(
    "op, args", [(fz.monic_trinomial, (1, 1, 1)), (fz.difference_of_squares, (1, 4))]
)
def test_no_rational_factors_is_loud(op, args):
    with pytest.raises(fz.NotFactorisableError):
        op(*args)
