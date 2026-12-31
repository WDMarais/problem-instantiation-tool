"""
Hyperbola templates that start from the equation and end at the graph. The ones that
print the graph are in ``functions.py``.
"""

from __future__ import annotations

import dataclasses

import sympy

from content.problems.hyperbola_sketch import hyperbola_sketch
from render.cartesian import (
    _REFERENCE_COLOR,
    ConstantLine,
    Label,
    Point,
    _text_box,
    render_scene,
)
from render.hyperbola import hyperbola_scene
from worksheets.cards import MemoLine, ProblemCard, Ticked
from worksheets.conventions import NSC, Conventions
from worksheets.registration import registers
from worksheets.templates._compound import (
    PartSpec,
    PartText,
    bind_conv,
    compose_parts,
)
from worksheets.templates._format import _signed

_DOT = "#DC2626"
_WIDTH, _HEIGHT = 360, 290
_MARGINS = (16, 16, 12, 12)  # left, right, top, bottom


def _tex(v) -> str:
    return sympy.latex(sympy.sympify(v))


def _denominator(p: dict) -> str:
    return f"x {_signed(-p['m'])}"


def _f(p: dict) -> str:
    return rf"\dfrac{{{p['a']}}}{{{_denominator(p)}}} {_signed(p['q'])}"


def _through_origin(p: dict) -> bool:
    return p["x_int"] == 0


def _clear_label(
    at: tuple, text: str, run: list, taken: list, edge: tuple
) -> tuple[Label, tuple]:
    """A dot's label at whichever of its four corners covers least: the curve and the
    dashed and axis lines (``run``, pixel points), the other labels (``taken``, boxes)
    and the edge. Also returns the box it takes up."""
    x, y = at
    best = None
    for dx, dy in ((7, -7), (-7, -7), (7, 16), (-7, 16)):
        anchor = "start" if dx > 0 else "end"
        x1, y1, x2, y2 = box = _text_box(x + dx, y + dy, text, 12.5, anchor)
        over = sum(x1 - 2 < a < x2 + 2 and y1 - 2 < b < y2 + 2 for a, b in run)
        over += 1000 * sum(
            x1 < c2 and c1 < x2 and y1 < d2 and d1 < y2 for c1, d1, c2, d2 in taken
        )
        # sideways into the margin is fine: the box is wider than the text it is for
        if x1 < -12 or x2 > edge[0] + 12 or y1 < 0 or y2 > edge[1]:
            over += 10_000
        if best is None or over < best[0]:
            best = over, (x + dx, y + dy), anchor, box
    _, (lx, ly), anchor, box = best
    return Label(lx, ly, text, color=_DOT, anchor=anchor), box


def _sketch_svg(p: dict) -> str:
    """The memo's sketch: both branches, the asymptotes with their equations and the
    intercepts with their coordinates. The axes carry no other numbers.

    The branches leave two opposite corners between the asymptotes empty. Each
    asymptote's equation goes in one of them, on the side away from the axis it is
    parallel to."""
    a, m, q = p["a"], p["m"], p["q"]
    x_int, y_int = p["x_int"], p["y_int"]
    where = {(float(x_int), 0.0): f"({x_int}; 0)", (0.0, float(y_int)): f"(0; {y_int})"}
    base = hyperbola_scene(a, -m, q, hold=tuple(where), show_asymptotes=False)
    plot_w = _WIDTH - _MARGINS[0] - _MARGINS[1]
    plot_h = _HEIGHT - _MARGINS[2] - _MARGINS[3]
    x_unit = plot_w / (base.x_max - base.x_min)
    y_unit = plot_h / (base.y_max - base.y_min)

    def pixel(x: float, y: float) -> tuple[float, float]:
        return (x - base.x_min) * x_unit, (base.y_max - y) * y_unit

    def data(label: Label) -> Label:
        x, y = base.x_min + label.x / x_unit, base.y_max - label.y / y_unit
        return dataclasses.replace(label, x=x, y=y)

    mx, qy = pixel(m, q)
    top = (m > 0) == (a < 0)  # the empty corner on the far side of x = m
    right = (q > 0) == (a < 0)  # and the one on the far side of y = q
    vertical = Label(
        mx + (6 if m > 0 else -6),
        12 if top else plot_h - 6,
        f"x = {m}",
        color=_REFERENCE_COLOR,
        anchor="start" if m > 0 else "end",
    )
    horizontal = Label(
        plot_w - 4 if right else 4,
        qy + (-6 if q > 0 else 15),
        f"y = {q}",
        color=_REFERENCE_COLOR,
        anchor="end" if right else "start",
    )
    taken = [
        _text_box(t.x, t.y, t.text, 12.5, t.anchor) for t in (vertical, horizontal)
    ]
    zero_x, zero_y = pixel(0, 0)
    run = [(x, y) for x in (mx, zero_x) for y in range(0, plot_h, 3)]
    run += [(x, y) for y in (qy, zero_y) for x in range(0, plot_w, 3)]
    (curve,) = base.items
    run += [pixel(*point) for point in curve.points if point]
    labels = [vertical, horizontal]
    for at, text in where.items():
        label, box = _clear_label(pixel(*at), text, run, taken, (plot_w, plot_h))
        labels.append(label)
        taken.append(box)
    items = (
        curve,
        ConstantLine("v", float(m), color=_REFERENCE_COLOR),
        ConstantLine("h", float(q), color=_REFERENCE_COLOR),
        *(Point(*at, color=_DOT) for at in where),
        *(data(label) for label in labels),
    )
    scene = dataclasses.replace(base, items=items, x_ticks=(), y_ticks=())
    return render_scene(scene, width=_WIDTH, height=_HEIGHT, margins=_MARGINS)


@registers(hyperbola_sketch)
def template_hyperbola_sketch(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for a hyperbola sketched from its equation (2021 Nov
    P1 Q5, 2024 May/June P1 4.3 and 4.4)."""
    return ProblemCard(
        instruction="The equation of a hyperbola $f$ is given below.",
        display_math=f"f(x) = {_f(params)}",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(HYPERBOLA_SKETCH_PARTS, conv), hyperbola_sketch, params, detail
        ),
    )


def _asymptotes(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        "Write down the equations of the asymptotes of $f$.",
        [
            MemoLine(
                rf"x = {p['m']} \quad \text{{(}}{_denominator(p)} = 0\text{{)}}",
                engine=1,
            ),
            MemoLine(
                rf"y = {p['q']} \quad \text{{(the fraction is never 0)}}", engine=1
            ),
        ],
    )


def _domain(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        "Write down the domain of $f$.",
        [MemoLine(rf"x \in \mathbb{{R}},\ x \ne {p['m']}", engine=1)],
    )


def _x_intercept(p: dict, *, conv: Conventions) -> PartText:
    a, q = p["a"], p["q"]
    return PartText(
        "Calculate the coordinates of the $x$-intercept of $f$.",
        [
            MemoLine(rf"0 = {_f(p)} \quad \text{{(}}y = 0\text{{)}}", hand=1),
            rf"\dfrac{{{a}}}{{{_denominator(p)}}} = {-q}",
            rf"{_denominator(p)} = {_tex(sympy.Rational(-a, q))}",
            MemoLine(
                rf"x = {_tex(p['x_int'])}, \quad \left({_tex(p['x_int'])};\ 0\right)",
                engine=1,
            ),
        ],
    )


def _y_intercept(p: dict, *, conv: Conventions) -> PartText:
    y = _tex(p["y_int"])
    note = r"\text{Both intercepts are the origin: } f \text{ goes through } (0;\ 0)."
    return PartText(
        "Calculate the coordinates of the $y$-intercept of $f$.",
        [
            MemoLine(
                rf"f(0) = \dfrac{{{p['a']}}}{{0 {_signed(-p['m'])}}} {_signed(p['q'])}",
                hand=1,
            ),
            MemoLine(rf"y = {y}, \quad \left(0;\ {y}\right)", engine=1),
            # a coincidence, not a slip: say so, so the answer isn't doubted
            *([note] if _through_origin(p) else []),
        ],
    )


def _sketch(p: dict, *, conv: Conventions) -> PartText:
    up, down, sign = (
        ("right", "left", "a > 0") if p["a"] > 0 else ("left", "right", "a < 0")
    )
    cuts = (
        r"\text{the graph goes through the origin}"
        if _through_origin(p)
        else r"\text{both intercepts}"
    )
    return PartText(
        "Draw a sketch of $f$, showing its asymptotes and where it cuts the axes.",
        [
            MemoLine(
                rf"\text{{both asymptotes: }} x = {p['m']} \text{{ and }} y = {p['q']}",
                hand=1,
            ),
            MemoLine(cuts, hand=1),
            MemoLine(
                rf"\text{{shape: a branch at the top {up} and one at the bottom "
                rf"{down}}} \quad ({sign})",
                hand=1,
            ),
        ],
        memo_svg=_sketch_svg(p),
    )


def _solution(p: dict, conv: Conventions) -> str:
    """The x-values as inequalities: one piece from the intercept to the asymptote, or
    the two rays outside them. Closed at the intercept, open at the asymptote."""
    m, x_int = p["m"], p["x_int"]
    if isinstance(p["xs"], sympy.Interval):
        if x_int < m:
            return rf"{_tex(x_int)} {conv.le} x < {m}"
        return rf"{m} < x {conv.le} {_tex(x_int)}"
    if x_int < m:
        return rf"x {conv.le} {_tex(x_int)} \text{{ or }} x > {m}"
    return rf"x < {m} \text{{ or }} x {conv.ge} {_tex(x_int)}"


def _inequality(p: dict, *, conv: Conventions) -> PartText:
    rel, side = (conv.ge, "above") if p["relation"] == "ge" else (conv.le, "below")
    return PartText(
        rf"Use your sketch to determine the values of $x$ for which $f(x) {rel} 0$.",
        [
            rf"\text{{where }} f \text{{ is on or {side} the }} x\text{{-axis:}}",
            MemoLine(_solution(p, conv), engine=2),
        ],
    )


def _axis(p: dict, *, conv: Conventions) -> PartText:
    m, q, c = p["m"], p["q"], p["c"]
    return PartText(
        "Determine the equation of the axis of symmetry of $f$ that has a negative "
        r"gradient, in the form $y = \ldots$",
        [
            rf"\text{{the axis goes through }} ({m};\ {q})\text{{, where the "
            rf"asymptotes cross, with gradient }} -1",
            MemoLine.of(
                Ticked(
                    rf"y = -x + c: \quad {q} = {f'-{m}' if m > 0 else f'-({m})'} + c",
                    hand=1,
                ),
                rf" \;\Rightarrow\; c = {c}",
            ),
            MemoLine(f"y = -x {_signed(c)}" if c else "y = -x", engine=1),
        ],
    )


HYPERBOLA_SKETCH_PARTS = (
    PartSpec("asymptotes", _asymptotes, default_marks=2),
    PartSpec("domain", _domain, default_marks=1),
    PartSpec("x_intercept", _x_intercept, default_marks=2),
    PartSpec("y_intercept", _y_intercept, default_marks=2),
    PartSpec("sketch", _sketch, default_marks=3),
    PartSpec("inequality", _inequality, default_marks=2),
    PartSpec("axis", _axis, default_marks=2),
)
