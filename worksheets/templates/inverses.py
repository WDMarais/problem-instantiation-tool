"""
Function-and-inverse templates: a graph, its image in y = x, and what is read or worked
out from the two. The exponential and parabola ones that a paper asks first are in
``functions.py`` and ``calculus.py``.
"""

from __future__ import annotations

import math
from itertools import pairwise

import sympy

from content.problems.line_and_inverse import line_and_inverse
from content.problems.log_graph_and_inverse import log_graph_and_inverse
from content.problems.parabola_and_inverse import parabola_and_inverse
from render.cartesian import (
    CartesianScene,
    Label,
    Point,
    Polyline,
    Region,
    render_scene,
)
from worksheets.cards import MemoLine, ProblemCard
from worksheets.conventions import NSC, Conventions
from worksheets.registration import registers
from worksheets.templates._compound import PartSpec, PartText, compose_parts

_G, _INVERSE, _MIRROR = "#2563EB", "#16A34A", "#6B7280"
_SHADE = "#D97706"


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


def _clear_spot(path, others, dots, lo: float, hi: float, off: float) -> tuple:
    """Where to write a graph's name: ``off`` (a share of the window) to one side of
    ``path``, at the place furthest from the other graphs (each a run of points), the
    dots with their letters and the window's edges."""
    size = hi - lo
    letters = [(x + 0.05 * size, y + 0.05 * size) for x, y in dots]
    pieces = [piece for run in others for piece in pairwise(run)]

    def room(q: tuple) -> float:
        edge = min(q[0] - lo, hi - q[0], q[1] - lo, hi - q[1])
        return min(
            edge, *(_gap(q, s) for s in pieces), *(math.dist(q, d) for d in letters)
        )

    spots = []
    for before, (x, y), after in zip(path, path[1:], path[2:]):
        dx, dy = after[0] - before[0], after[1] - before[1]
        step = off * size / math.hypot(dx, dy)
        spots += [(x - dy * step, y + dx * step), (x + dy * step, y - dx * step)]
    # more room than this is no clearer, so the first such spot from the graph's end
    return max(spots, key=lambda q: min(room(q), 0.12 * size))


def _along(line) -> tuple:
    """41 evenly spaced points of a segment."""
    (x1, y1), (x2, y2) = line
    return tuple((x1 + k / 40 * (x2 - x1), y1 + k / 40 * (y2 - y1)) for k in range(41))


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
    gx, gy = _clear_spot(_along(g), [g_inv, mirror, *axes], dots, lo, hi, 0.055)
    mx, my = _clear_spot(_along(mirror), [g, g_inv, *axes], dots, lo, hi, 0.085)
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


# ── a log graph, its inverse and a triangle between them (compound) ─────────


def _log_graph_svg(p: dict) -> str:
    """f, f⁻¹ and y = x on axes of one scale, with the triangle RTP′ shaded. Only the
    letters: the coordinates are asked for."""
    a, (x_p, t) = float(p["a"]), map(float, p["P"])
    hi = 1.15 * x_p
    lo = -0.25 * hi
    ys = [lo + k / 120 * (math.log(hi, a) - lo) for k in range(121)]
    f = tuple((a**y, y) for y in ys)
    f_inv = tuple((y, x) for x, y in f)
    mirror = (lo, lo), (hi, hi)
    axes = ((lo, 0.0), (hi, 0.0)), ((0.0, lo), (0.0, hi))
    big_p, image, r, t_ = (x_p, t), (t, x_p), (0.0, 1.0), (a, 1.0)
    corners = r, t_, image
    dots = [big_p, *corners]
    sides = (*corners, r)
    fx, fy = _clear_spot(f, [f_inv, mirror, sides, *axes], dots, lo, hi, 0.055)
    gx, gy = _clear_spot(f_inv, [f, mirror, sides, *axes], dots, lo, hi, 0.065)
    mx, my = _clear_spot(_along(mirror), [f, f_inv, sides, *axes], dots, lo, hi, 0.085)
    scene = CartesianScene(
        x_min=lo,
        x_max=hi,
        y_min=lo,
        y_max=hi,
        items=(
            Region(points=corners, color=_SHADE),
            Polyline(points=mirror, color=_MIRROR, width=1.2, dashed=True),
            Polyline(points=f, color=_G),
            Polyline(points=f_inv, color=_INVERSE),
            Polyline(points=sides, color=_SHADE, width=1.2),
            Label(mx, my, "y = x", color=_MIRROR),
            Label(fx, fy, "f", color=_G, italic=True),
            Label(gx, gy, "f⁻¹", color=_INVERSE, italic=True),
            Point(*big_p, label="P", color=_G),
            Point(*image, label="P′", color=_INVERSE),
            Point(*r, label="R", color=_INVERSE),
            Point(*t_, label="T", color=_G),
        ),
        equal_aspect=True,
    )
    return render_scene(scene, width=340, height=330)


@registers(log_graph_and_inverse)
def template_log_graph_and_inverse(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for f(x) = log_a x and its inverse (2024 May/June P1
    Q5, 2021 Nov P1 6.2)."""
    p = params
    x, y = p["P"]
    return ProblemCard(
        instruction=(
            rf"The graph of $f(x) = \log_a x$ goes through $P({x};\ {y})$. It is drawn "
            r"below with its inverse $f^{-1}$ and the line $y = x$. $P'$ is the "
            r"reflection of $P$ in $y = x$, $R$ is the $y$-intercept of $f^{-1}$, and "
            r"$T$ is the point on $f$ for which $RT$ is parallel to the $x$-axis."
        ),
        display_math=r"f(x) = \log_a x",
        worked_steps=[],
        graph_svg=_log_graph_svg(p),
        subparts=compose_parts(LOG_GRAPH_PARTS, log_graph_and_inverse, p, detail),
    )


def _log_graph_image(p: dict) -> PartText:
    x, y = p["P"]
    return PartText(
        "Write down the coordinates of $P'$.",
        [
            r"\text{reflecting in } y = x \text{ swaps } x \text{ and } y",
            MemoLine(rf"P'({y};\ {x})", engine=2),
        ],
    )


def _log_graph_base(p: dict) -> PartText:
    x, y = p["P"]
    return PartText(
        "Calculate the value of $a$.",
        [
            MemoLine(rf"{y} = \log_a {x}", hand=1),
            rf"a^{{{y}}} = {x} = {p['a']}^{{{y}}}",
            MemoLine(rf"a = {p['a']} \quad \text{{(}}a > 0\text{{)}}", engine=1),
        ],
    )


def _log_graph_inverse(p: dict) -> PartText:
    a = p["a"]
    return PartText(
        r"Determine the equation of $f^{-1}$ in the form $y = \ldots$",
        [
            MemoLine(
                rf"x = \log_{{{a}}} y \quad \text{{(swap }} x \text{{ and }} y)", hand=1
            ),
            MemoLine(rf"y = {a}^{{x}}", engine=1),
        ],
    )


def _between(s: sympy.Interval, middle: str) -> str:
    """-1 \\leq f(x) < 2."""
    low, high = ("<" if is_open else r"\leq" for is_open in (s.left_open, s.right_open))
    return rf"{_tex(s.inf)} {low} {middle} {high} {_tex(s.sup)}"


def _log_graph_inequality(p: dict) -> PartText:
    a, asked, xs = p["a"], p["between"], p["xs"]
    ends = r" \quad \text{and} \quad ".join(
        rf"\log_{{{a}}} x = {c} \Rightarrow x = {a}^{{{c}}} = {_tex(x)}"
        for c, x in ((asked.inf, xs.inf), (asked.sup, xs.sup))
    )
    return PartText(
        rf"For which values of $x$ is ${_between(asked, 'f(x)')}$?",
        [
            MemoLine(ends, hand=1),
            MemoLine(
                rf"{_between(xs, 'x')} \quad \text{{(}}f \text{{ is increasing)}}",
                engine=1,
            ),
        ],
    )


def _log_graph_area(p: dict) -> PartText:
    a, (x, y) = p["a"], p["P"]
    return PartText(
        r"Calculate the area of $\triangle RTP'$.",
        [
            rf"R(0;\ 1) \quad \text{{since }} {a}^{{0}} = 1",
            MemoLine(
                rf"\text{{at }} T: \quad \log_{{{a}}} x = 1 \Rightarrow x = {a}, "
                rf"\quad T({a};\ 1)",
                hand=1,
            ),
            MemoLine(rf"RT = {a}", hand=1),
            MemoLine(
                rf"\text{{height from }} P'({y};\ {x}) \text{{ to }} RT: \quad "
                rf"{x} - 1 = {p['height']}",
                hand=1,
            ),
            MemoLine(
                rf"\text{{Area}} = \frac{{1}}{{2}} \times {a} \times {p['height']} = "
                rf"{_tex(p['area'])} \text{{ units}}^2",
                engine=1,
            ),
        ],
    )


LOG_GRAPH_PARTS = (
    PartSpec("image", _log_graph_image, default_marks=2),
    PartSpec("base", _log_graph_base, default_marks=2),
    PartSpec("inverse", _log_graph_inverse, default_marks=2),
    PartSpec("inequality", _log_graph_inequality, default_marks=2),
    PartSpec("area", _log_graph_area, default_marks=4),
)


# ── half a parabola and its inverse (compound) ──────────────────────────────


def _half_parabola_svg(p: dict, with_inverse: bool) -> str:
    """f and P on axes of one scale; the memo's figure adds y = x, f⁻¹ and P′."""
    a, (x_p, y_p) = float(p["a"]), map(float, p["P"])
    far = max(abs(x_p), abs(y_p))
    # f and f⁻¹ each stay on one side of both axes, so the window leans that way
    lo = -1.2 * far if min(x_p, y_p) < 0 else -0.3 * far
    hi = 1.2 * far if max(x_p, y_p) > 0 else 0.3 * far
    y_end = hi if a > 0 else lo
    x_end = math.copysign(min(math.sqrt(y_end / a), 1.2 * far), x_p)
    f = tuple((k / 80 * x_end, a * (k / 80 * x_end) ** 2) for k in range(81))
    f_inv = tuple((y, x) for x, y in f)
    axes = ((lo, 0.0), (hi, 0.0)), ((0.0, lo), (0.0, hi))
    mirror = (lo, lo), (hi, hi)
    itself = x_p == y_p
    dots = [(x_p, y_p)] + ([(y_p, x_p)] if with_inverse and not itself else [])
    others = [*axes, *([f_inv, mirror] if with_inverse else [])]
    fx, fy = _clear_spot(f, others, dots, lo, hi, 0.055)
    items = [
        Polyline(points=f, color=_G),
        Label(fx, fy, "f", color=_G, italic=True),
        Point(x_p, y_p, label="P", color=_G),
    ]
    if with_inverse:
        gx, gy = _clear_spot(f_inv, [f, mirror, *axes], dots, lo, hi, 0.065)
        mx, my = _clear_spot(_along(mirror), [f, f_inv, *axes], dots, lo, hi, 0.085)
        items = [
            Polyline(points=mirror, color=_MIRROR, width=1.2, dashed=True),
            Polyline(points=f_inv, color=_INVERSE),
            Label(mx, my, "y = x", color=_MIRROR),
            Label(gx, gy, "f⁻¹", color=_INVERSE, italic=True),
            *([] if itself else [Point(y_p, x_p, label="P′", color=_INVERSE)]),
            *items,
        ]
    scene = CartesianScene(
        x_min=lo, x_max=hi, y_min=lo, y_max=hi, items=tuple(items), equal_aspect=True
    )
    return render_scene(scene, width=320, height=310)


def _side(s: sympy.Interval, letter: str) -> str:
    """y \\geq 0 for the half from 0 up, y \\leq 0 for the half below it."""
    sign = r"\geq" if s.inf == 0 else r"\leq"
    return rf"{letter} {sign} 0"


@registers(parabola_and_inverse)
def template_parabola_and_inverse(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for half of y = ax² and its inverse."""
    p = params
    x, y = p["P"]
    half = _side(p["domain"], "x")
    return ProblemCard(
        instruction=(
            rf"The graph of $f(x) = ax^2$ for ${half}$ is drawn below. It goes "
            rf"through $P({x};\ {y})$."
        ),
        display_math=rf"f(x) = ax^2, \quad {half}",
        worked_steps=[],
        graph_svg=_half_parabola_svg(p, with_inverse=False),
        subparts=compose_parts(HALF_PARABOLA_PARTS, parabola_and_inverse, p, detail),
    )


def _half_parabola_a(p: dict) -> PartText:
    x, y = p["P"]
    square = f"({x})^2" if x < 0 else f"{x}^2"
    return PartText(
        "Calculate the value of $a$.",
        [
            MemoLine(rf"{y} = a \times {square}", hand=1),
            MemoLine(rf"a = {_tex(p['a'])}", engine=1),
        ],
    )


def _half_parabola_range(p: dict) -> PartText:
    way = "lowest" if p["a"] > 0 else "highest"
    return PartText(
        "Write down the range of $f$.",
        [
            MemoLine(
                rf"{_side(p['range'], 'y')} \quad "
                rf"\text{{(the {way} point is }} (0;\ 0))",
                engine=1,
            )
        ],
    )


def _over(a, letter: str = "x") -> str:
    """letter ÷ a as printed: \\frac{x}{3}, 2x, -x."""
    if (1 / a).is_Integer:
        return _line(1 / a, 0, letter)
    return rf"{'-' if a < 0 else ''}\frac{{{letter}}}{{{abs(a)}}}"


def _half_parabola_inverse(p: dict) -> PartText:
    a, up = p["a"], p["P"][0] > 0
    root = rf"\sqrt{{{_over(a)}}}"
    return PartText(
        r"Determine the equation of $f^{-1}$ in the form $y = \ldots$",
        [
            MemoLine(
                rf"x = {_line(a, 0, 'y^2')} \quad \text{{(swap }} x \text{{ and }} y)",
                hand=1,
            ),
            rf"y^2 = {_over(a)}",
            MemoLine(rf"y = \pm{root}", hand=1),
            MemoLine(
                rf"y = {'' if up else '-'}{root} \quad \text{{(}}"
                rf"{_side(p['domain'], 'x')} \text{{ on }} f \text{{, so }} "
                rf"{_side(p['domain'], 'y')} \text{{ on }} f^{{-1}})",
                engine=1,
            ),
        ],
    )


def _half_parabola_inv_domain(p: dict) -> PartText:
    return PartText(
        "Write down the domain of $f^{-1}$.",
        [
            MemoLine(
                rf"{_side(p['inv_domain'], 'x')} \quad \text{{(the range of }} f)",
                engine=1,
            )
        ],
    )


def _half_parabola_inv_range(p: dict) -> PartText:
    return PartText(
        "Write down the range of $f^{-1}$.",
        [
            MemoLine(
                rf"{_side(p['inv_range'], 'y')} \quad \text{{(the domain of }} f)",
                engine=1,
            )
        ],
    )


def _half_parabola_sketch(p: dict) -> PartText:
    (x, y), (u, v) = p["P"], p["image"]
    where = (
        rf"P({x};\ {y}) \text{{ is on }} y = x \text{{, so it is on }} f^{{-1}} "
        r"\text{ too}"
        if x == y
        else rf"P({x};\ {y}) \text{{ goes to }} P'({u};\ {v})"
    )
    return PartText(
        "Draw a sketch of $f^{-1}$. Show where it starts and the coordinates of one "
        "other point on it.",
        [
            MemoLine(r"\text{shape: } f \text{ reflected in the line } y = x", hand=1),
            MemoLine(r"\text{it starts at } (0;\ 0)", hand=1),
            MemoLine(where, hand=1),
        ],
        memo_svg=_half_parabola_svg(p, with_inverse=True),
    )


def _half_parabola_whole(p: dict) -> PartText:
    root = rf"\sqrt{{{_over(p['a'])}}}"
    return PartText(
        "Suppose the domain of $f$ is all the real numbers. Is the inverse of $f$ "
        "then a function? Give a reason.",
        [
            MemoLine(r"\text{No}", hand=1),
            MemoLine(
                rf"y = \pm{root} \text{{: one }} x \text{{ gives two values of }} y "
                r"\quad \text{(or: } f \text{ is many-to-one)}",
                hand=1,
            ),
        ],
    )


HALF_PARABOLA_PARTS = (
    PartSpec("a", _half_parabola_a, default_marks=2),
    PartSpec("range", _half_parabola_range, default_marks=1),
    PartSpec("inverse", _half_parabola_inverse, default_marks=3),
    PartSpec("inv_domain", _half_parabola_inv_domain, default_marks=1),
    PartSpec("inv_range", _half_parabola_inv_range, default_marks=1),
    PartSpec("sketch", _half_parabola_sketch, default_marks=3),
    PartSpec("whole", _half_parabola_whole, default_marks=2),
)
