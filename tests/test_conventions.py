"""
The display conventions. NSC must print exactly what the old ``_format`` helpers
print (the templates move onto it with no change to any page); Cambridge prints the
same numbers with a decimal point, a dollar and slanted inclusive signs.
"""

import pytest
import sympy

from worksheets.conventions import (
    CAMBRIDGE,
    NSC,
    UnknownCurriculumError,
    for_curriculum,
)
from worksheets.paper import CURRICULA
from worksheets.templates._format import (
    _dec,
    _dp2tex,
    _ineq,
    _num,
    _numtex,
    _rand,
    _zar,
)

_AMOUNTS = [
    0,
    0.5,
    7,
    12.345,
    999.995,
    1000,
    1500,
    9999.99,
    10000,
    68738.13,
    123456.789,
    1234567.5,
    -42.5,
    -1500,
    -123456.78,
]
_NUMBERS = [0, 3, -3, 13.5, 0.005, 1e-7, 2.0, -0.25, 100000.25, "4.475"]
_SETS = [
    sympy.Interval.open(-2, 4),
    sympy.Interval(-2, 4),
    sympy.Interval.Lopen(-2, 4),
    sympy.Interval(1, sympy.oo),
    sympy.Interval.open(1, sympy.oo),
    sympy.Interval(-sympy.oo, 3),
    sympy.Interval.open(-sympy.oo, 3),
    sympy.Union(sympy.Interval.open(-sympy.oo, -2), sympy.Interval(4, sympy.oo)),
]


@pytest.mark.parametrize("x", _AMOUNTS)
@pytest.mark.parametrize("dp", [0, 2, 4])
def test_nsc_money_is_the_old_helpers(x, dp):
    assert NSC.money_tex(x, dp) == _zar(x, dp)
    assert NSC.money_text(x, dp) == _rand(x, dp)


@pytest.mark.parametrize("x", _AMOUNTS + _NUMBERS[:-1])
def test_nsc_decimals_are_the_old_helpers(x):
    assert NSC.dec(x) == _dec(x)
    assert NSC.dp2tex(x) == _dp2tex(x)


@pytest.mark.parametrize("x", _AMOUNTS + _NUMBERS)
def test_nsc_numbers_are_the_old_helpers(x):
    assert NSC.num_text(x) == _num(x)
    assert NSC.num_tex(x) == _numtex(x)


@pytest.mark.parametrize("s", _SETS)
@pytest.mark.parametrize("var", ["x", "k"])
def test_nsc_inequalities_are_the_old_helper(s, var):
    assert NSC.ineq(s, var) == _ineq(s, var)


def test_cambridge_prints_a_point_a_dollar_and_slanted_signs():
    assert CAMBRIDGE.money_tex(3479.08) == r"\text{\textdollar}3479.08"
    assert CAMBRIDGE.money_text(3479.08) == "&#36;3479.08"
    assert CAMBRIDGE.money_text(12000, 0) == "&#36;12\u00a0000"
    assert CAMBRIDGE.money_tex(-12000.5) == r"\text{\textdollar}-12\,000.50"
    assert CAMBRIDGE.num_tex(13.5) == "13.5"
    assert CAMBRIDGE.dec(0.03375) == "0.03375"
    assert CAMBRIDGE.dp2tex(28) == "28.00"
    assert CAMBRIDGE.ineq(sympy.Interval.Lopen(-3, 2), "n") == r"-3 < n \leqslant 2"
    assert CAMBRIDGE.ineq(sympy.Interval(1, sympy.oo)) == r"x \geqslant 1"


def test_every_curriculum_has_conventions():
    assert {for_curriculum(c).name for c in CURRICULA} == set(CURRICULA)


def test_an_unknown_curriculum_is_refused():
    with pytest.raises(UnknownCurriculumError):
        for_curriculum("ib")


def test_a_template_that_cannot_take_conv_is_refused():
    from types import SimpleNamespace

    from worksheets.registration import TemplateSignatureError, register

    def old_style(params, detail="full"):
        raise AssertionError("never called")

    def positional(params, detail="full", conv=NSC):
        raise AssertionError("never called")

    for template in (old_style, positional):
        with pytest.raises(TemplateSignatureError):
            register(SimpleNamespace(id="not_a_problem"), template)


def test_every_registered_template_takes_conv():
    import inspect

    from worksheets.generate import PROBLEMS

    for pid, entry in PROBLEMS.items():
        conv = inspect.signature(entry.template).parameters["conv"]
        assert conv.kind is inspect.Parameter.KEYWORD_ONLY, pid
        assert conv.default is NSC, pid
