"""
``monic_factorise`` on the problem model: m + n and mn, m and n, the brackets, the
roots.

The equation is read back from what the card prints, and every step is held to it by
search, by multiplying out and by substituting, not to the generator's roots.
Numbers only.
"""

from __future__ import annotations

import re
from functools import cache

import pytest
import sympy

from content.problems.monic_factorise import OPS, model
from content.steps import factorising as fz
from placement.next_lines import grade, next_lines
from problem_instantiation_tool.model import check, replay, same
from worksheets.model_check import checked
from worksheets.templates.algebra import template_monic_factorise
from worksheets.variants import variant

x = sympy.Symbol("x")
_SEEDS = range(1, 301)


@cache
def _drawn(seed: int):
    """(b and c as printed, the model)."""
    params = variant("monic_factorise", seed).params
    left, right = template_monic_factorise(params).display_math.split("=")
    assert right.strip() == "0"
    text = re.sub(r"(\d)x", r"\1*x", left).replace("^", "**")
    a, b, c = sympy.Poly(sympy.sympify(text), x).all_coeffs()
    assert a == 1
    return (b, c), model(params)


def _repeated_seed() -> int:
    return next(s for s in _SEEDS if _drawn(s)[0][0] ** 2 == 4 * _drawn(s)[0][1])


def test_the_givens_are_the_printed_coefficients():
    for seed in _SEEDS:
        (b, c), m = _drawn(seed)
        assert m.givens == {"b": b, "c": c}, seed


def test_every_step_holds_for_the_printed_equation():
    for seed in _SEEDS:
        (b, c), m = _drawn(seed)
        got = m.results()
        # every way to split c into two whole numbers that add to −b
        n = abs(int(c))
        pairs = {
            frozenset({p, c / p})
            for p in range(-n, n + 1)
            if p and c % p == 0 and p + c / p == -b
        }
        assert pairs == {got["pair"]}, seed
        assert (got["m_plus_n"], got["mn"]) == (-b, c), seed
        factors = list(got["factors"])
        if len(factors) == 1:  # a repeated bracket is in the set once
            factors *= 2
        assert sympy.expand(sympy.prod(factors)) == x**2 + b * x + c, seed
        assert got["roots"] == {r for r in range(-n, n + 1) if r**2 + b * r + c == 0}, (
            seed
        )


def test_replaying_the_ops_gives_every_stored_result():
    for seed in _SEEDS:
        _, m = _drawn(seed)
        got = replay(m, OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_the_moves_are_the_memos_lines_in_order():
    _, m = _drawn(1)
    assert [mv.op for mv in m.ask("solve").moves] == [
        "sum_and_product",
        "m_and_n",
        "brackets",
        "each_zero",
    ]


def test_m_plus_n_read_as_b_is_followed_through_to_the_roots():
    # the slip the card's memo warns of: m + n = b, the sign not flipped. m and n
    # then both come out with the wrong sign, and so do the brackets and the roots.
    (b, c), m = _drawn(1)
    want = m.answers()["roots"]
    minus = frozenset(-r for r in want)
    typed = {
        "m_plus_n": b,
        "mn": c,
        "pair": minus,
        "factors": frozenset(x - r for r in minus),
        "roots": minus,
    }
    assert {v.name: v.status for v in check(m, OPS, typed)} == {
        "m_plus_n": "wrong",
        "mn": "correct",
        "pair": "follow_through",
        "factors": "follow_through",
        "roots": "follow_through",
    }


def test_the_quadratic_copied_back_is_not_its_brackets():
    (b, c), m = _drawn(1)
    item = next_lines(m, "solve", 2)
    (v,) = grade(item, OPS, {"factors": frozenset({x**2 + b * x + c})})
    assert v.status == "wrong"


def test_typed_lines_are_read_and_correct():
    # through /api/check's reader, as text, for two roots and for a repeated one
    for seed in (1, _repeated_seed()):
        _, m = _drawn(seed)
        got = m.results()
        typed = {
            "m_plus_n": str(got["m_plus_n"]),
            "mn": str(got["mn"]),
            "pair": " ; ".join(map(str, sorted(got["pair"]))),
            "factors": sorted(map(str, got["factors"]), reverse=True),
            "roots": " or ".join(f"{r}" for r in sorted(got["roots"])),
        }
        verdicts = checked("monic_factorise", seed, typed)["verdicts"]
        assert [v["status"] for v in verdicts] == ["correct"] * 5, seed


@pytest.mark.parametrize("mn, m_plus_n", [(6, 4), (1, 1), (sympy.Rational(1, 4), 1)])
def test_no_whole_pair_is_loud(mn, m_plus_n):
    with pytest.raises(fz.NoWholePairError):
        fz.m_and_n(mn, m_plus_n)
