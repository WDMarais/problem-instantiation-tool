"""
Memo lines for the steps in ``content.steps.lines``, for named points.

Each renderer takes the points (and names) the part is about and computes its value
through the step itself, so the line printed and the value graded cannot drift
apart. A point is ``(x, y)``; a name is the segment as the paper prints it ("DC").
"""

from __future__ import annotations

import sympy

from content.steps import lines
from worksheets.templates._format import _par, _signed


def _coef(m) -> str:
    """A coefficient as LaTeX, a unit one printed bare: '', '-', '\\frac{3}{4}'."""
    return {1: "", -1: "-"}.get(m, sympy.latex(m))


def gradient_memo(name: str, p, q) -> str:
    """m_PQ = (y_p − y_q)/(x_p − x_q) = m."""
    (x1, y1), (x2, y2) = p, q
    return (
        rf"m_{{{name}}} = \frac{{{y1} - {_par(y2)}}}{{{x1} - {_par(x2)}}} = "
        rf"{sympy.latex(lines.gradient(p, q))}"
    )


def length_memo(name: str, p, q) -> str:
    """PQ = √((x_p − x_q)² + (y_p − y_q)²) = √d² = PQ."""
    (x1, y1), (x2, y2) = p, q
    return (
        rf"{name} = \sqrt{{({x1} - {_par(x2)})^2 + ({y1} - {_par(y2)})^2}} = "
        rf"\sqrt{{{lines.distance_sq(p, q)}}} = {sympy.latex(lines.length(p, q))}"
    )


def perpendicular_memo(name: str, of: str, m) -> str:
    """m_name = −1/m_of, the gradient perpendicular to ``of``'s gradient ``m``."""
    return (
        rf"m_{{{name}}} = -\frac{{1}}{{m_{{{of}}}}} = "
        rf"{sympy.latex(lines.perpendicular(m))}"
    )


def intercept_memo(m, p) -> str:
    """y_p = (m)(x_p) + c ⇒ c: the line with gradient ``m`` through ``p``."""
    x, y = p
    return (
        rf"{y} = ({sympy.latex(m)})({x}) + c \Rightarrow c = "
        rf"{sympy.latex(lines.intercept(m, p))}"
    )


def line_memo(name: str, m, c) -> str:
    """name: y = mx + c."""
    return rf"{name}:\ y = {_coef(m)}x {_signed(c)}"


def on_line_memo(label: str, m, c, x) -> str:
    """label = (m)(x) + c = y: the y-value on y = mx + c at ``x``."""
    return rf"{label} = ({sympy.latex(m)})({x}) {_signed(c)} = {sympy.latex(m * x + c)}"
