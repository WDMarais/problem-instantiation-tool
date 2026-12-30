"""
Function-and-inverse templates: a graph, its image in y = x, and what is read or worked
out from the two. The exponential and parabola ones that a paper asks first are in
``functions.py`` and ``calculus.py``.
"""

from __future__ import annotations

import math

import sympy

from content.problems.line_and_inverse import line_and_inverse
from render.cartesian import CartesianScene, Label, Point, Polyline, render_scene
from worksheets.cards import MemoLine, ProblemCard
from worksheets.conventions import NSC, Conventions
from worksheets.registration import registers
from worksheets.templates._compound import PartSpec, PartText, compose_parts

_G, _INVERSE, _MIRROR = "#2563EB", "#16A34A", "#6B7280"


def _tex(v) -> str:
    return sympy.latex(sympy.sympify(v))


def _line(m, c, letter: str = "x") -> str:
    """mx + c as printed, a fraction gradient in front: \\frac{1}{2}x - 3."""
    m, c = sympy.sympify(m), sympy.sympify(c)
    size = "" if abs(m) == 1 else _tex(abs(m))
    const = f" {'+' if c > 0 else '-'} {_tex(abs(c))}" if c else ""
    return f"{'-' if m < 0 else ''}{size}{letter}{const}"


def _in_brackets(v) -> str:
    return rf"\left({_tex(v)}\right)" if v < 0 else _tex(v)


def _gap(q: tuple, segment: tuple) -> float:
    """How far q is from a segment."""
    (x1, y1), (x2, y2) = segment
    dx, dy = x2 - x1, y2 - y1
    along = ((q[0] - x1) * dx + (q[1] - y1) * dy) / (dx * dx + dy * dy)
    along = min(1.0, max(0.0, along))
    return math.dist(q, (x1 + along * dx, y1 + along * dy))


def _clear_spot(line, others, dots, lo: float, hi: float, off: float) -> tuple:
    """Where to write a line's name: ``off`` (a share of the window) to one side of it,
    at the place furthest from the other lines, the dots with their letters and the
    window's edges."""
    (x1, y1), (x2, y2) = line
    size, length = hi - lo, math.dist(*line)
    nx, ny = (y1 - y2) / length * off * size, (x2 - x1) / length * off * size
    letters = [(x + 0.05 * size, y + 0.05 * size) for x, y in dots]

    def room(q: tuple) -> float:
        edge = min(q[0] - lo, hi - q[0], q[1] - lo, hi - q[1])
        return min(
            edge, *(_gap(q, s) for s in others), *(math.dist(q, d) for d in letters)
        )

    spots = [
        (x1 + k / 40 * (x2 - x1) + side * nx, y1 + k / 40 * (y2 - y1) + side * ny)
        for k in range(2, 39)
        for side in (1, -1)
    ]
    # more room than this is no clearer, so the first such spot from the line's end
    return max(spots, key=lambda q: min(room(q), 0.12 * size))


def _line_and_inverse_svg(p: dict) -> str:
    """g, g⁻¹ and y = x on axes of one scale, so that the two are seen to be mirror
    images. A, B and C carry no numbers: they are asked for."""
    m, c, t = float(p["m"]), float(p["c"]), float(p["a_x"])
    lo, hi = min(0.0, c, t), max(0.0, c, t)
    pad = 0.3 * (hi - lo)
    lo, hi = lo - pad, hi + pad

    def ends(slope: float, const: float) -> tuple:
        """Where the line leaves the window."""
        xs = sorted([(lo - const) / slope, (hi - const) / slope])
        a, b = max(lo, xs[0]), min(hi, xs[1])
        return (a, slope * a + const), (b, slope * b + const)

    g, g_inv = ends(m, c), ends(1 / m, -c / m)
    axes = ((lo, 0.0), (hi, 0.0)), ((0.0, lo), (0.0, hi))
    mirror = (lo, lo), (hi, hi)
    dots = [(t, t), (0.0, c), (c, 0.0)]
    # g⁻¹'s name is g's mirror image, as clear of everything as g's own is
    gx, gy = _clear_spot(g, [g_inv, mirror, *axes], dots, lo, hi, 0.055)
    mx, my = _clear_spot(mirror, [g, g_inv, *axes], dots, lo, hi, 0.085)
    scene = CartesianScene(
        x_min=lo,
        x_max=hi,
        y_min=lo,
        y_max=hi,
        items=(
            Polyline(points=mirror, color=_MIRROR, width=1.2, dashed=True),
            Polyline(points=g, color=_G),
            Polyline(points=g_inv, color=_INVERSE),
            Label(mx, my, "y = x", color=_MIRROR),
            Label(gx, gy, "g", color=_G, italic=True),
            Label(gy, gx, "g⁻¹", color=_INVERSE, italic=True),
            Point(t, t, label="A", color="#333333"),
            Point(0.0, c, label="B", color=_G),
            Point(c, 0.0, label="C", color=_INVERSE),
        ),
        equal_aspect=True,
    )
    return render_scene(scene, width=300, height=290)


@registers(line_and_inverse)
def template_line_and_inverse(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for a line and its inverse (2022 Nov P1 Q5)."""
    p = params
    return ProblemCard(
        instruction=(
            r"The graphs of $g$ and its inverse $g^{-1}$ are drawn below, with the "
            r"line $y = x$. $A$ is the point where $g$ and $g^{-1}$ meet, $B$ is the "
            r"$y$-intercept of $g$ and $C$ is the $x$-intercept of $g^{-1}$."
        ),
        display_math=f"g(x) = {_line(p['m'], p['c'])}",
        worked_steps=[],
        graph_svg=_line_and_inverse_svg(p),
        subparts=compose_parts(LINE_AND_INVERSE_PARTS, line_and_inverse, p, detail),
    )


def _y_intercept(p: dict) -> PartText:
    return PartText(
        "Write down the $y$-coordinate of $B$.",
        [MemoLine(rf"y = {_tex(p['b_y'])} \quad \text{{(}}x = 0\text{{)}}", engine=1)],
    )


def _inverse(p: dict) -> PartText:
    m, c = p["m"], p["c"]
    lead = _line(m, 0, "y")
    return PartText(
        r"Determine the equation of $g^{-1}$ in the form $y = \ldots$",
        [
            MemoLine(
                rf"x = {_line(m, c, 'y')} \quad \text{{(swap }} x \text{{ and }} y)",
                hand=1,
            ),
            f"{lead} = {_line(1, -c)}",
            MemoLine(rf"y = {_line(1 / m, -c / m)}", engine=1),
        ],
    )


def _meet(p: dict) -> PartText:
    m, c, t = p["m"], p["c"], p["a_x"]
    return PartText(
        "Calculate the coordinates of $A$.",
        [
            MemoLine(
                rf"{_line(m, c)} = x \quad \text{{(}}g \text{{ and }} g^{{-1}} "
                r"\text{ meet on } y = x)",
                hand=1,
            ),
            *([rf"{_line(m - 1, 0)} = {_tex(-c)}"] if m != 2 else []),
            MemoLine(rf"x = {_tex(t)}", engine=1),
            MemoLine(rf"y = {_tex(t)}, \quad A({_tex(t)};\ {_tex(t)})", engine=1),
        ],
    )


def _length(p: dict) -> PartText:
    t, c = p["a_x"], p["b_y"]
    dx, dy = t, t - c
    return PartText(
        "Calculate the length of $AB$. Leave your answer in surd form.",
        [
            MemoLine(
                rf"AB = \sqrt{{({_tex(t)} - 0)^2 + ({_tex(t)} - {_in_brackets(c)})^2}}"
                rf" = \sqrt{{{_tex(dx**2 + dy**2)}}}",
                hand=1,
            ),
            MemoLine(rf"AB = {_tex(p['ab'])}", engine=1),
        ],
    )


def _area(p: dict) -> PartText:
    mx, my = p["mid"]
    ab, bc, height = p["ab"], p["bc"], p["height"]
    half = bc / 2
    return PartText(
        r"Calculate the area of $\triangle ABC$.",
        [
            MemoLine(
                rf"C({_tex(p['b_y'])};\ 0), \quad BC = {_tex(bc)}",
                hand=1,
            ),
            MemoLine(
                r"AB = AC \quad "
                r"\text{(}C \text{ is the image of } B \text{ in } y = x)",
                hand=1,
            ),
            rf"\text{{so the height from }} A \text{{ meets }} BC "
            rf"\text{{ at its midpoint }} ({_tex(mx)};\ {_tex(my)})",
            MemoLine(
                rf"h = \sqrt{{AB^2 - \left({_tex(half)}\right)^2}} = "
                rf"\sqrt{{{_tex(ab**2)} - {_tex(half**2)}}} = {_tex(height)}",
                hand=1,
            ),
            MemoLine(
                rf"\text{{Area}} = \frac{{1}}{{2}} \times BC \times h "
                rf"= \frac{{1}}{{2}} \times {_tex(bc)} \times {_tex(height)}",
                hand=1,
            ),
            MemoLine(rf"= {_tex(p['area'])} \text{{ units}}^2", engine=1),
        ],
    )


LINE_AND_INVERSE_PARTS = (
    PartSpec("y_intercept", _y_intercept, default_marks=1),
    PartSpec("inverse", _inverse, default_marks=2),
    PartSpec("meet", _meet, default_marks=3),
    PartSpec("length", _length, default_marks=2),
    PartSpec("area", _area, default_marks=5),
)
