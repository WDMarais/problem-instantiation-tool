"""
``content.steps.lines`` — steps on points and lines, and their memo lines.

The values are checked against hand-worked cases (2023 Nov P2 Q3's own numbers where
they fit), the degenerate figures raise a named error, and each memo renderer prints
the value its step computes.
"""

import pytest
import sympy

from content.steps import lines
from content.steps.lines import DegenerateLineError
from worksheets.templates import _line_steps as memo

L, S, N = (-4, 1), (4, 5), (-2, -3)


def test_values_on_a_worked_triangle():
    assert lines.length(S, L) == 4 * sympy.sqrt(5)
    assert lines.distance_sq(S, L) == 80 and isinstance(lines.distance_sq(S, L), int)
    assert lines.gradient(S, N) == sympy.Rational(4, 3)
    assert lines.gradient(L, N) == -2
    assert lines.midpoint(S, N) == (1, 1)
    assert round(lines.inclination(sympy.Rational(4, 3)), 2) == 53.13
    assert round(lines.inclination(-2), 2) == 116.57
    assert round(lines.acute_angle(-2, sympy.Rational(4, 3)), 2) == 63.43
    assert lines.intercept(sympy.Rational(4, 3), L) == sympy.Rational(19, 3)
    assert lines.perpendicular(sympy.Rational(-2, 3)) == sympy.Rational(3, 2)


def test_gradient_is_the_same_either_way_round():
    assert lines.gradient(S, N) == lines.gradient(N, S)


def test_degenerate_figures_raise():
    with pytest.raises(DegenerateLineError, match="vertical"):
        lines.gradient((2, 1), (2, 5))
    with pytest.raises(DegenerateLineError, match="vertical"):
        lines.perpendicular(0)
    with pytest.raises(DegenerateLineError, match="parallel"):
        lines.acute_angle(sympy.Rational(1, 2), sympy.Rational(2, 4))


def test_the_memo_prints_the_steps_value():
    assert memo.gradient_memo("SN", S, N).endswith(r"= \frac{4}{3}")
    assert memo.gradient_memo("SN", S, N).startswith(r"m_{SN} = \frac{5 - (-3)}")
    assert memo.length_memo("SL", S, L).endswith(r"\sqrt{80} = 4 \sqrt{5}")
    assert memo.intercept_memo(sympy.Rational(4, 3), L).endswith(r"c = \frac{19}{3}")
    assert memo.line_memo("DC", 1, -3) == r"DC:\ y = x - 3"
    assert memo.on_line_memo("k", 2, 1, 3).endswith("= 7")
