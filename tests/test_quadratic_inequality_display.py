"""
``quadratic_inequality``'s ``display="unrearranged"``: terms on both sides.

The printed form must be the same inequality as the stored one (not just look
untidy), the right-hand side must not be 0 (else collecting is no step), the memo
must gain the collecting line, and the draw must not move any seed's numbers.
"""

import pytest
import sympy

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from worksheets.generate import PROBLEMS, REGISTRY

_ENTRY = PROBLEMS["quadratic_inequality"]
_x = sympy.Symbol("x")
_REL = {"<": "<", "<=": r"\le", ">": ">", ">=": r"\ge"}


def _params(seeds):
    eng = Engine(registry=InMemoryRegistry(REGISTRY))
    return [eng.instantiate("quadratic_inequality", seed=s).params for s in seeds]


def _parse(side):
    # sympy's own latex for an integer quadratic: "- 2 x^{2} + 18 x", "40 - 18 x"
    from sympy.parsing.sympy_parser import (
        implicit_multiplication,
        parse_expr,
        standard_transformations,
    )

    text = side.replace("x^{2}", "x**2")
    return parse_expr(
        text, {"x": _x}, standard_transformations + (implicit_multiplication,)
    )


def _sides(latex, rel):
    lhs, rhs = latex.split(f" {rel} ")
    return _parse(lhs), _parse(rhs)


def test_the_printed_form_is_the_same_inequality_with_terms_moved():
    for p in _params(range(60)):
        lhs, rhs = _sides(p["unrearranged_latex"], _REL[p["direction"]])
        poly = p["a"] * _x**2 + p["b"] * _x + p["c"]
        assert sympy.expand(lhs - rhs - poly) == 0, p["unrearranged_latex"]
        assert rhs != 0  # a right-hand side of 0 would leave nothing to collect


def test_every_way_of_moving_terms_is_drawn():
    moved = set()
    for p in _params(range(200)):
        _, rhs = _sides(p["unrearranged_latex"], _REL[p["direction"]])
        moved.add((rhs.has(_x), rhs.subs(_x, 0) != 0))
    assert moved == {(True, False), (False, True), (True, True)}


def test_the_memo_gains_the_collecting_line_and_keeps_the_rest():
    for p in _params(range(20)):
        card = _ENTRY.template(p, display="unrearranged")
        plain = _ENTRY.template(p)
        assert card.display_math == p["unrearranged_latex"]
        assert p["polynomial_latex"] in card.worked_steps[0]
        assert card.worked_steps[1:] == plain.worked_steps


def test_the_draw_leaves_the_numbers_alone():
    # drawn last, so the params every other slot already prints are unchanged;
    # pinned for a few seeds as they were before the display existed
    got = [(p["a"], p["root1"], p["root2"], p["direction"]) for p in _params([0, 1])]
    assert got == [(-2, 4, 5, ">"), (1, -6, -4, "<")]


def test_an_unknown_display_raises():
    with pytest.raises(ValueError, match="no display"):
        _ENTRY.template(_params([0])[0], display="stated")
