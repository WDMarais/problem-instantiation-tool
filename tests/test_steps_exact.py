"""``content.steps.exact``: the step ops' exact values pass through unchanged, and a
float is refused."""

import pytest
import sympy

from content.steps.exact import InexactValueError, exact


def test_an_exact_value_comes_back_unchanged():
    # nsimplify turns this one into a product of fractional powers
    assert exact(sympy.Rational(5307, 10000)) == sympy.Rational(5307, 10000)
    surd = sympy.Rational(5307, 10000) * sympy.sqrt(3)
    assert sympy.srepr(exact(surd)) == sympy.srepr(surd)
    assert exact(7) == sympy.Integer(7)


def test_a_float_is_refused():
    with pytest.raises(InexactValueError):
        exact(0.5)
    with pytest.raises(InexactValueError):
        exact(sympy.Float(0.5) * sympy.sqrt(2))
