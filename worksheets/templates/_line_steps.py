"""
Memo lines for the steps in ``content.steps.lines``, for named points.

Each renderer takes the points (and names) the part is about and computes its value
through the step itself, so the line printed and the value graded cannot drift
apart. A point is ``(x, y)``; a name is the segment as the paper prints it ("DC").
"""

from __future__ import annotations

import sympy

from content.steps import lines
from worksheets.conventions import Conventions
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
    """PQ = √((x_p − x_q)² + (y_p − y_q)²) = √d², then = PQ only when the surd
    simplifies (√80 = 4√5, √25 = 5; √10 stays as it is)."""
    (x1, y1), (x2, y2) = p, q
    d2 = lines.distance_sq(p, q)
    line = (
        rf"{name} = \sqrt{{({x1} - {_par(x2)})^2 + ({y1} - {_par(y2)})^2}} = "
        rf"\sqrt{{{d2}}}"
    )
    if lines.length(p, q) != sympy.sqrt(d2, evaluate=False):
        line += rf" = {sympy.latex(lines.length(p, q))}"
    return line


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


def line_memo(name: str | None, m, c) -> str:
    """name: y = mx + c (just y = mx + c when the line has no name)."""
    label = rf"{name}:\ " if name else ""
    return rf"{label}y = {line_rhs(m, c)}"


def line_rhs(m, c) -> str:
    """mx + c as LaTeX, read as written: '3x - 2', '-x', '\\frac{1}{2}x + 4', '5'."""
    if m == 0:
        return sympy.latex(c)
    return f"{_coef(m)}x {_signed(c)}" if c != 0 else f"{_coef(m)}x"


def midpoint_memo(label: str, p, q) -> str:
    """label = ((x_p + x_q)/2; (y_p + y_q)/2) = (x; y)."""
    (x1, y1), (x2, y2) = p, q
    mx, my = lines.midpoint(p, q)
    return (
        rf"{label} = \left(\frac{{{x1} + {_par(x2)}}}{{2}};\ "
        rf"\frac{{{y1} + {_par(y2)}}}{{2}}\right) = "
        rf"({sympy.latex(mx)};\ {sympy.latex(my)})"
    )


def inclination_memo(
    m, m_label: str = "m", angle: str = r"\theta", *, conv: Conventions
) -> list[str]:
    """tan θ = m, then θ, to two decimals; an obtuse θ (m < 0) as 180° + tan⁻¹ m."""
    deg = conv.dp2_trim
    m_tex = sympy.latex(m)
    theta = round(lines.inclination(m), 2)
    if m >= 0:
        return [
            rf"\tan{angle} = {m_label} = {m_tex}",
            rf"{angle} = \tan^{{-1}}({m_tex}) = {deg(theta)}^\circ",
        ]
    raw = round(theta - 180, 2)
    return [
        rf"\tan{angle} = {m_label} = {m_tex}\quad({m_label}<0 \Rightarrow "
        rf"{angle}\text{{ obtuse}})",
        rf"{angle} = 180^\circ + \tan^{{-1}}({m_tex}) = "
        rf"180^\circ - {deg(-raw)}^\circ = {deg(theta)}^\circ",
    ]


def acute_between_memo(
    label: str, first: tuple, second: tuple, *, conv: Conventions
) -> str:
    """label = θ₁ − θ₂ (or 180° − that, when it's obtuse), from two inclinations
    given as ``(symbol, degrees)`` pairs, the larger subtracted from."""
    deg = conv.dp2_trim
    (s1, t1), (s2, t2) = sorted((first, second), key=lambda st: -st[1])
    angle = round(lines.acute_between(t1, t2), 2)
    diff = rf"{s1} - {s2} = {deg(t1)}^\circ - {deg(t2)}^\circ"
    if t1 - t2 <= 90:
        return rf"{label} = {diff} = {deg(angle)}^\circ"
    return rf"{label} = 180^\circ - ({diff}) = {deg(angle)}^\circ"


def on_line_memo(label: str, m, c, x) -> str:
    """label = (m)(x) + c = y: the y-value on y = mx + c at ``x``."""
    return rf"{label} = ({sympy.latex(m)})({x}) {_signed(c)} = {sympy.latex(m * x + c)}"
