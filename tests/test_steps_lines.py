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
from worksheets.conventions import CAMBRIDGE, NSC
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


def test_the_newer_memos_print_their_steps_values():
    assert memo.midpoint_memo("P", S, N).endswith(r"= (1;\ 1)")
    assert memo.line_memo(None, sympy.Rational(4, 3), sympy.Rational(19, 3)) == (
        r"y = \frac{4}{3}x + \frac{19}{3}"
    )
    acute, obtuse = (
        memo.inclination_memo(sympy.Rational(4, 3), conv=NSC),
        memo.inclination_memo(-2, conv=NSC),
    )
    assert acute[-1].endswith(r"= 53{,}13^\circ")
    assert r"\text{ obtuse}" in obtuse[0] and obtuse[-1].endswith(r"= 116{,}57^\circ")
    # the angle at N from the two printed inclinations: 116.57 − 53.13
    line = memo.acute_between_memo(r"L\hat{N}S", ("a", 53.13), ("b", 116.57), conv=NSC)
    assert line.endswith(r"= 63{,}44^\circ") and "116{,}57^\\circ - 53{,}13" in line


def test_an_angle_takes_the_syllabuss_decimal_mark():
    line = memo.inclination_memo(sympy.Rational(4, 3), conv=CAMBRIDGE)[-1]
    assert line.endswith(r"= 53.13^\circ")


def test_a_surd_that_does_not_simplify_is_not_restated():
    # (0; 0) to (1; 3): √10 is the answer, not "√10 = √10"
    assert memo.length_memo("PQ", (0, 0), (1, 3)).endswith(r"(0 - 3)^2} = \sqrt{10}")
    assert memo.length_memo("PQ", (0, 0), (3, 4)).endswith(r"\sqrt{25} = 5")


def test_a_whole_angle_prints_whole():
    assert memo.inclination_memo(1, conv=NSC)[-1].endswith(r"= 45^\circ")
    assert memo.inclination_memo(-1, conv=NSC)[-1].endswith(
        r"180^\circ - 45^\circ = 135^\circ"
    )
    line = memo.acute_between_memo("x", ("a", 45.0), ("b", 135.0), conv=NSC)
    assert line.endswith(r"135^\circ - 45^\circ = 90^\circ")


def test_acute_between_folds_an_obtuse_difference():
    assert lines.acute_between(170.0, 20.0) == 30.0
    assert lines.acute_between(20.0, 110.0) == 90.0
