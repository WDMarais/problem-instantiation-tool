"""
Functions & graphs templates: reading parabolas, hyperbolas, exponentials, lines
and circles off their graphs, and the hyperbola, parabola and exponential-inverse
compounds.
"""

from __future__ import annotations

import dataclasses
import math
from dataclasses import dataclass

import sympy

from content.problems.circle_from_graph import circle_from_graph
from content.problems.circle_from_graph import model as circle_from_graph_model
from content.problems.exponential_and_line import exponential_and_line
from content.problems.exponential_from_graph import exponential_from_graph
from content.problems.exponential_inverse import exponential_inverse
from content.problems.exponential_point_image import exponential_point_image
from content.problems.hyperbola_and_line import hyperbola_and_line
from content.problems.hyperbola_and_line import model as and_line_model
from content.problems.hyperbola_from_features import hyperbola_from_features
from content.problems.hyperbola_from_features import model as features_model
from content.problems.hyperbola_from_graph import hyperbola_from_graph
from content.problems.hyperbola_from_graph import model as from_graph_model
from content.problems.hyperbola_from_line_meetings import hyperbola_from_line_meetings
from content.problems.hyperbola_properties import hyperbola_properties
from content.problems.hyperbola_properties import model as hyperbola_model
from content.problems.line_from_graph import line_from_graph
from content.problems.lines_region_draw import lines_region_draw
from content.problems.log_inverse_shifted_range import log_inverse_shifted_range
from content.problems.parabola_and_exponential import model as parabola_exp_model
from content.problems.parabola_and_exponential import parabola_and_exponential
from content.problems.parabola_and_line import model as parabola_line_model
from content.problems.parabola_and_line import parabola_and_line
from content.problems.parabola_at_hyperbola_centre import parabola_at_hyperbola_centre
from content.problems.parabola_from_graph import model as roots_model
from content.problems.parabola_from_graph import parabola_from_graph
from content.problems.parabola_from_turning_point import model as vertex_model
from content.problems.parabola_from_turning_point import parabola_from_turning_point
from content.problems.parabola_hyperbola import parabola_hyperbola
from content.problems.parabola_properties import model as parabola_model
from content.problems.parabola_properties import parabola_properties
from content.problems.speed_time_decelerate import speed_time_decelerate
from problem_instantiation_tool.model import ProblemModel
from render.cartesian import (
    CartesianScene,
    ConstantLine,
    Label,
    Polyline,
    Region,
    render_scene,
)
from render.cartesian import Point as ScenePoint
from render.circle import circle_scene
from render.exponential import exponential_scene
from render.hyperbola import hyperbola_scene
from render.line import line_scene
from render.parabola import parabola_scene, parabola_vertex_scene
from worksheets.cards import MemoLine, ProblemCard, Ticked
from worksheets.conventions import NSC, Conventions
from worksheets.registration import registers
from worksheets.templates._compound import (
    PartSpec,
    PartText,
    bind_conv,
    compose_parts,
)
from worksheets.templates._format import (
    _par,
    _signed,
)

# ── functions & graphs (W3 renderer) ──────────────────────────────────────────


def _factor_tex(r: int) -> str:
    """'(x - 3)' / '(x + 2)' — a linear factor with the sign normalised."""
    return f"(x - {r})" if r >= 0 else f"(x + {abs(r)})"


@registers(parabola_from_graph)
def template_parabola_from_graph(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = roots_model(params)
    equation = m.ask("equation")
    a = equation.result("a")
    r1, r2 = m.givens["roots"]
    c = m.givens["point"][1]  # the y-intercept, = a·r1·r2
    prod = r1 * r2  # r1·r2 = c / a
    factors = _factor_tex(r1) + _factor_tex(r2)
    a_tex = "" if a == 1 else "-" if a == -1 else str(a)
    # coefficient of `a` in f(0) = (r1·r2)·a — render ±1 as (−)a, not "±1a"
    prod_a = "a" if prod == 1 else "-a" if prod == -1 else f"{prod}a"
    expanded = sympy.latex(params["answer"])

    svg = render_scene(parabola_scene(a, r1, r2, show_intercepts=True))

    steps = [
        # 1. read the x-intercepts off the sketch → factored form with unknown a
        rf"x\text{{-intercepts }} x = {r1},\ x = {r2}"
        rf"\;\Rightarrow\; f(x) = a{factors}",
        # 2. use the y-intercept (0; c) to pin a — always shown, so a = 1 is a
        #    value the student verifies here, never one assumed by reading roots
        rf"f(0) = a({-r1})({-r2}) = {prod_a} = {c}"
        rf"\;\Rightarrow\; a = {a}",
        # 3. substitute a and expand
        rf"f(x) = {a_tex}{factors} = {expanded}",
    ]
    return ProblemCard(
        instruction=(
            "Determine the equation of the parabola $f$ from its graph, "
            "in the form $f(x) = ax^2 + bx + c$."
        ),
        display_math=r"f(x) = a(x - x_1)(x - x_2)",
        worked_steps=steps if detail == "full" else steps[-1:],
        graph_svg=svg,
    )


@registers(parabola_from_turning_point)
def template_parabola_from_turning_point(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = vertex_model(params)
    equation = m.ask("equation")
    a = equation.result("a")
    p, q = m.givens["turning_point"]
    c = m.givens["point"][1]  # the y-intercept, = a·p² + q
    p2 = p * p  # coefficient of a in f(0)
    vtx = _factor_tex(p) + "^2"  # (x - p)^2, sign normalised
    a_tex = "" if a == 1 else "-" if a == -1 else str(a)
    # coefficient of `a` in f(0) = p²·a + q — render 1·a as "a", never "1a"
    p2_a = "a" if p2 == 1 else f"{p2}a"
    expanded = sympy.latex(params["answer"])

    svg = render_scene(parabola_vertex_scene(a, p, q, show_vertex=True))

    steps = [
        # 1. read the turning point off the sketch → vertex form with unknown a
        rf"\text{{turning point }} ({p};\ {q})"
        rf"\;\Rightarrow\; f(x) = a{vtx} {_signed(q)}",
        # 2. use the y-intercept (0; c) to pin a — always shown, so a = 1 is a
        #    value the student verifies here, never one assumed from the vertex
        rf"f(0) = a({-p})^2 {_signed(q)} = {p2_a} {_signed(q)} = {c}"
        rf"\;\Rightarrow\; a = {a}",
        # 3. substitute a and expand
        rf"f(x) = {a_tex}{vtx} {_signed(q)} = {expanded}",
    ]
    return ProblemCard(
        instruction=(
            "Determine the equation of the parabola $f$ from its graph, "
            "in the form $f(x) = ax^2 + bx + c$."
        ),
        display_math=r"f(x) = a(x - p)^2 + q",
        worked_steps=steps if detail == "full" else steps[-1:],
        graph_svg=svg,
    )


@registers(hyperbola_from_graph)
def template_hyperbola_from_graph(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = from_graph_model(params)
    equation = m.ask("equation")
    a, p, q = equation.result("a"), equation.result("p"), equation.result("q")
    x0, y0 = m.givens["point"]
    xa = m.givens["x_asymptote"]
    # bare denominator "x + p" (sign normalised); no parens — the fraction bar groups
    denom = f"x + {p}" if p > 0 else f"x - {abs(p)}"

    svg = render_scene(hyperbola_scene(a, p, q, point=(x0, y0)))

    steps = [
        # 1. read the asymptotes off the sketch → form with unknown a
        rf"\text{{asymptotes }} x = {xa},\ y = {q}"
        rf"\;\Rightarrow\; y = \dfrac{{a}}{{{denom}}} {_signed(q)}",
        # 2. substitute the labelled point to pin a
        rf"\text{{sub }}({x0};\ {y0}):\quad "
        rf"a = ({y0} {_signed(-q)})({x0} {_signed(p)}) = {a}",
        # 3. state the equation
        rf"y = \dfrac{{{a}}}{{{denom}}} {_signed(q)}",
    ]
    return ProblemCard(
        instruction=(
            "Determine the equation of the hyperbola $f$ from its graph, "
            r"in the form $y = \frac{a}{x + p} + q$."
        ),
        display_math=r"y = \dfrac{a}{x + p} + q",
        worked_steps=steps if detail == "full" else steps[-1:],
        graph_svg=svg,
    )


# The stem diagram's layers (group → words), for a page that lets a student hide
# some of them: picture the asymptotes yourself, find D without its dot.
HYPERBOLA_LAYERS = {
    "asymptotes": "asymptotes",
    "M": "M",
    "C": "C",
    "D": "D",
    "A": "A",
    "numbers": "axis numbers and grid",
}


def _hyperbola_props_scene(
    v: _HyperbolaValues, layered: bool = False
) -> CartesianScene:
    """The P1 Q4 stem diagram: the curve and its asymptotes, then the four named
    points M, C, D, A (by letter, no coordinates), in a window that holds all
    four — C and D can sit well off the curve's bend. ``layered`` puts each
    feature in its group (``HYPERBOLA_LAYERS``); the paper draws it without."""
    mx, my = v.mx, v.my
    cx, dy = v.cx, v.dy
    ax, ay = v.ax, v.ay
    named = ((float(cx), 0.0), (0.0, float(dy)), (float(ax), float(ay)))
    scene = hyperbola_scene(v.a, v.p, v.q, hold=named)
    marks_pts = [
        ScenePoint(float(mx), float(my), label="M", color="#2563EB"),
        ScenePoint(float(cx), 0.0, label="C", color="#059669"),
        ScenePoint(0.0, float(dy), label="D", color="#059669"),
        ScenePoint(float(ax), float(ay), label="A", droplines=True, color="#DC2626"),
    ]
    items = scene.items + tuple(marks_pts)
    if not layered:
        return dataclasses.replace(scene, items=items)
    # the only constant lines in this scene are the two asymptotes
    items = tuple(
        dataclasses.replace(it, group="asymptotes")
        if isinstance(it, ConstantLine)
        else dataclasses.replace(it, group=it.label)
        if isinstance(it, ScenePoint)
        else it
        for it in items
    )
    return dataclasses.replace(scene, items=items, tick_group="numbers")


def hyperbola_properties_diagram(model: ProblemModel, layered: bool = False) -> str:
    """The stem diagram as SVG, read from the problem model (see
    ``_hyperbola_props_scene``)."""
    return render_scene(_hyperbola_props_scene(_hyperbola_values(model), layered))


@registers(hyperbola_properties)
def template_hyperbola_properties(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the NSC Q4 hyperbola. The stem draws f once
    with M, C, D, A marked (positions given, coordinates asked); the six sub-parts
    read/compute the coupled properties off it. Marks split per sub-part into an
    engine-graded portion (auto) + hand-marked method lines; the auto totals sum to
    the generator's canonical 9 (paper layer enforces it). It reads the problem
    model, not the params."""
    v = _hyperbola_values(hyperbola_model(params))
    return ProblemCard(
        instruction=(
            "The graph of $f$ is drawn below. M is the intersection of the "
            "asymptotes; C and D are the $x$- and $y$-intercepts; A is the point "
            "on $f$ closest to M."
        ),
        display_math=rf"f(x) = \dfrac{{{v.a}}}{{{v.denom}}} {_signed(v.q)}",
        worked_steps=[],
        graph_svg=render_scene(_hyperbola_props_scene(v)),
        subparts=compose_parts(
            bind_conv(HYPERBOLA_PARTS, conv), hyperbola_properties, v, detail
        ),
    )


@dataclass(frozen=True)
class _HyperbolaValues:
    """The values the hyperbola stem shares with its parts."""

    a: int  # f(x) = a/(x − p) + q
    p: int
    q: int
    mx: int  # M, the asymptotes' intersection
    my: int
    cx: sympy.Integer  # C, the x-intercept
    dy: sympy.Rational  # D, the y-intercept
    t: int  # the symmetry axis y = x + t
    ax: int  # A, the point on f closest to M
    ay: int
    sqrt_a: int
    aap: int  # the length AA′
    denom: str  # f's denominator as printed, "x - m" / "x + m"
    le: bool  # 4.4 asks f(x) ≤ 0 (q > 0), else f(x) ≥ 0 (q < 0)


def _hyperbola_values(model: ProblemModel) -> _HyperbolaValues:
    f = model.givens["f"]
    mx = f["m"]
    region = model.ask("f_le_0")
    return _HyperbolaValues(
        a=f["a"],
        p=-mx,
        q=f["q"],
        mx=mx,
        my=model.ask("M").result("m_y"),
        cx=region.result("c_x"),
        dy=model.ask("D").result("d_y"),
        t=model.ask("t").result("t"),
        ax=model.ask("A").result("a_x"),
        ay=model.ask("A").result("a_y"),
        sqrt_a=model.ask("A").result("u"),
        aap=model.ask("AA'").result("aa_prime"),
        denom=f"x - {mx}" if mx >= 0 else f"x + {-mx}",
        le={"le": True, "ge": False}[region.givens["rel"]],
    )


def _hyperbola_m(v: _HyperbolaValues, *, conv: Conventions) -> PartText:
    mx, my = v.mx, v.my
    return PartText(
        "Write down the coordinates of M.",
        [
            MemoLine.of(  # a tick per coordinate
                rf"\text{{asymptotes }} x = {mx},\ y = {my}\;\Rightarrow\; M = (",
                Ticked(f"{mx}", engine=1),
                r";\ ",
                Ticked(f"{my})", engine=1),
            )
        ],
    )


def _hyperbola_d(v: _HyperbolaValues, *, conv: Conventions) -> PartText:
    a, p, q = v.a, v.p, v.q
    dy_tex = sympy.latex(v.dy)
    return PartText(
        "Calculate the coordinates of D, the $y$-intercept of $f$.",
        [
            MemoLine(
                rf"x = 0:\quad f(0) = \dfrac{{{a}}}{{0 {_signed(p)}}} {_signed(q)} "
                rf"= {dy_tex}",
                hand=1,
            ),
            MemoLine(rf"D = (0;\ {dy_tex})", engine=1),
        ],
    )


def _hyperbola_t(v: _HyperbolaValues, *, conv: Conventions) -> PartText:
    mx, my = v.mx, v.my
    return PartText(
        "If $y = x + t$ is an axis of symmetry of $f$, calculate the value of $t$.",
        [
            # the substitution (by hand) and t (graded) on the one line
            MemoLine.of(
                Ticked(
                    rf"\text{{through }} M({mx};\ {my}):\quad {my} = {mx} + t",
                    hand=1,
                ),
                r" \;\Rightarrow\; ",
                Ticked(rf"t = {v.t}", engine=1),
            )
        ],
    )


def _hyperbola_f_le_0(v: _HyperbolaValues, *, conv: Conventions) -> PartText:
    # closed at the intercept, open at the asymptote, on the intercept's side of it
    cx_tex = sympy.latex(v.cx)
    rel = conv.le if v.le else conv.ge
    region = (
        rf"{cx_tex} {conv.le} x < {v.mx}"
        if v.q > 0
        else rf"{v.mx} < x {conv.le} {cx_tex}"
    )
    return PartText(
        rf"Determine the values of $x$ for which $f(x) {rel} 0$.",
        [
            MemoLine(
                rf"\dfrac{{{v.a}}}{{{v.denom}}} {_signed(v.q)} {rel} 0 "
                rf"\;\Rightarrow\; x\text{{-intercept }} C = {cx_tex}",
                hand=2,
            ),
            MemoLine(rf"\therefore\; {region}", engine=2),
        ],
    )


def _hyperbola_a(v: _HyperbolaValues, *, conv: Conventions) -> PartText:
    a = v.a
    return PartText(
        "Calculate the coordinates of A, the point on $f$ closest to M.",
        [
            MemoLine(
                rf"\text{{minimise }} D^2 = {_factor_tex(v.mx)}^2 + "
                rf"\left(\dfrac{{{a}}}{{{v.denom}}}\right)^2",
                hand=1,
            ),
            MemoLine.of(  # a tick per coordinate
                rf"u^4 = {a}^2 \;\Rightarrow\; u = {v.sqrt_a},\quad A = (",
                Ticked(f"{v.ax}", engine=1),
                r";\ ",
                Ticked(f"{v.ay})", engine=1),
            ),
        ],
    )


def _hyperbola_aa(v: _HyperbolaValues, *, conv: Conventions) -> PartText:
    mx, ax = v.mx, v.ax
    # h(x) = f(-x) = -a/(x + m) + q: the asymptote's sign flips with x
    h_denom = f"x + {mx}" if mx >= 0 else f"x - {-mx}"
    return PartText(
        rf"A single transformation maps $f$ to "
        rf"$h(x) = \dfrac{{-{v.a}}}{{{h_denom}}} {_signed(v.q)}$. "
        r"If $A'$ is the image of A, calculate the length of $AA'$.",
        [
            MemoLine(r"h(x) = f(-x):\ \text{reflection in the }y\text{-axis}", hand=1),
            MemoLine(
                rf"A' = ({-ax};\ {v.ay}) \;\Rightarrow\; "
                rf"AA' = 2\lvert {ax} \rvert = {v.aap}",
                engine=1,
            ),
        ],
    )


HYPERBOLA_PARTS = (
    PartSpec("M", _hyperbola_m, default_marks=2),
    PartSpec("D", _hyperbola_d, default_marks=2),
    PartSpec("t", _hyperbola_t, default_marks=2),
    PartSpec("f_le_0", _hyperbola_f_le_0, default_marks=4),
    PartSpec("A", _hyperbola_a, default_marks=3),
    PartSpec("AA'", _hyperbola_aa, default_marks=2),
)


@registers(hyperbola_from_features)
def template_hyperbola_from_features(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound card for a hyperbola whose equation is unknown: the stem gives the
    excluded x, an axis of symmetry and the y-intercept; the parts find p, q and a
    in turn, then the region where f has the sign opposite to q. No diagram — the
    student is working towards the equation a sketch would need. It reads the
    problem model, not the params."""
    v = _features_values(features_model(params))
    return ProblemCard(
        instruction=(
            r"The function $f(x) = \dfrac{a}{x + p} + q$ is defined for all real "
            rf"$x$ except $x = {v.mx}$. The line ${v.line_tex}$ is an axis of "
            rf"symmetry of $f$, and the graph of $f$ cuts the $y$-axis at "
            rf"$(0;\ {v.y0})$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(FEATURES_PARTS, conv), hyperbola_from_features, v, detail
        ),
    )


@dataclass(frozen=True)
class _FeaturesValues:
    """The values the from-features stem shares with its parts."""

    a: int
    p: int
    q: int
    mx: int  # the excluded x, −p
    y0: int  # the y-intercept
    rising: bool  # the given axis is y = x + c (else y = −x + c)
    c: int  # that axis's constant
    line_tex: str
    cx: sympy.Rational  # the x-intercept
    le: bool  # asks f(x) ≤ 0 (else ≥ 0)
    denom: str  # "x + p" as printed


def _features_values(model: ProblemModel) -> _FeaturesValues:
    gradient, c = model.givens["axis"]
    rising = gradient == 1
    p = model.ask("p").result("p")
    sign = model.ask("sign")
    lhs = "y = x" if rising else "y = -x"
    return _FeaturesValues(
        a=model.ask("a").result("a"),
        p=p,
        q=model.ask("q").result("q"),
        mx=model.givens["excluded_x"],
        y0=model.givens["y_intercept"][1],
        rising=rising,
        c=c,
        line_tex=lhs if c == 0 else f"{lhs} {_signed(c)}",
        cx=sign.result("c_x"),
        le=sign.givens["rel"] == "le",
        denom=f"x + {p}" if p > 0 else f"x - {-p}",
    )


def _features_p(v: _FeaturesValues, *, conv: Conventions) -> PartText:
    return PartText(
        "Write down the value of $p$.",
        [
            MemoLine(
                rf"x + p = 0 \text{{ at }} x = {v.mx} \;\Rightarrow\; p = {v.p}",
                engine=1,
            )
        ],
    )


def _features_q(v: _FeaturesValues, *, conv: Conventions) -> PartText:
    through = (
        rf"q = {v.mx} {_signed(v.c)}" if v.rising else rf"q = -({v.mx}) {_signed(v.c)}"
    )
    return PartText(
        "Determine the value of $q$.",
        [
            MemoLine(
                rf"\text{{the asymptotes meet at }} ({v.mx};\ q)"
                rf"\text{{, which lies on }} {v.line_tex}",
                hand=1,
            ),
            MemoLine(rf"{through} = {v.q}", engine=1),
        ],
    )


def _features_a(v: _FeaturesValues, *, conv: Conventions) -> PartText:
    return PartText(
        "Calculate the value of $a$.",
        [
            MemoLine(rf"f(0) = \dfrac{{a}}{{{v.p}}} {_signed(v.q)} = {v.y0}", hand=1),
            MemoLine(
                rf"a = {_par(v.p)}\left({v.y0} {_signed(-v.q)}\right) = {v.a}",
                engine=1,
            ),
        ],
    )


def _features_sign(v: _FeaturesValues, *, conv: Conventions) -> PartText:
    rel = conv.le if v.le else conv.ge
    cx = sympy.latex(v.cx)
    f_tex = rf"\dfrac{{{v.a}}}{{{v.denom}}} {_signed(v.q)}"
    region = (
        rf"{cx} {conv.le} x < {v.mx}" if v.cx < v.mx else rf"{v.mx} < x {conv.le} {cx}"
    )
    return PartText(
        rf"Determine the values of $x$ for which $f(x) {rel} 0$.",
        [
            rf"f(x) = {f_tex}",
            MemoLine(
                rf"f(x) = 0:\quad \dfrac{{{v.a}}}{{{v.denom}}} = {-v.q}"
                rf" \;\Rightarrow\; x = {cx}",
                hand=1,
            ),
            MemoLine(rf"\therefore\; {region}", engine=2),
        ],
    )


def _shift(d: int, pos: str, neg: str) -> str:
    """A translation by ``d`` along one axis, in words: '4 units down'."""
    unit = "unit" if abs(d) == 1 else "units"
    return f"{abs(d)} {unit} {pos if d > 0 else neg}"


def _features_transform(v: _FeaturesValues, *, conv: Conventions) -> PartText:
    """f′ = −a/(x + p)² has the sign of −a; h keeps both asymptotes (so the domain
    and range) and turns the other way. Each of the four accepted moves gives the
    same h(x) = −a/(x + p) + q; the memo lists them all, as the NSC memo does."""
    rising = v.a < 0  # f′ > 0
    want = "negative" if rising else "positive"
    f_rel, h_rel = (">", "<") if rising else ("<", ">")
    h_tex = rf"\dfrac{{{-v.a}}}{{{v.denom}}} {_signed(v.q)}"
    ways = [
        rf"\text{{reflect }} f \text{{ in the line }} x = {v.mx}",
        rf"\text{{reflect }} f \text{{ in the line }} y = {v.q}",
        rf"\text{{reflect }} f \text{{ in the }} y\text{{-axis, then translate it "
        rf"{_shift(2 * v.mx, 'right', 'left')}}}",
        rf"\text{{reflect }} f \text{{ in the }} x\text{{-axis, then translate it "
        rf"{_shift(2 * v.q, 'up', 'down')}}}",
    ]
    return PartText(
        "The graph of $f$ is transformed to the graph of $h$. The domain and "
        "range of $h$ are those of $f$, and $h'(x)$ is "
        f"{want} for every $x$ in its domain. Describe one transformation of $f$ "
        "that gives $h$.",
        [
            rf"f'(x) = \dfrac{{{-v.a}}}{{({v.denom})^2}} {f_rel} 0 \text{{, so }} "
            rf"h'(x) {h_rel} 0 \text{{ turns }} f \text{{ the other way}}",
            rf"\text{{keep the asymptotes }} x = {v.mx} \text{{ and }} y = {v.q}"
            rf":\quad h(x) = {h_tex}",
            # the DBE memo's two marks sit on the transformation named
            MemoLine(
                r"\text{any one of:}\quad\begin{array}{l}"
                + r" \\ \text{or } ".join(ways)
                + r"\end{array}",
                hand=2,
            ),
        ],
    )


FEATURES_PARTS = (
    PartSpec("p", _features_p, default_marks=1),
    PartSpec("q", _features_q, default_marks=2),
    PartSpec("a", _features_a, default_marks=2),
    PartSpec("sign", _features_sign, default_marks=3),
    PartSpec("transform", _features_transform, default_marks=2),
)


@registers(parabola_properties)
def template_parabola_properties(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the NSC Q5 parabola. The stem draws the
    downward parabola once with the turning point C and a second point B marked;
    the three sub-parts read/compute off it (find the equation, the no-real-roots
    ``k`` region, and the reflected cubic's sketch). 5.1/5.2 are engine-graded (auto
    1 + 1 = the canonical 2 — 5.1 is a "show that", so only the intermediate a is
    graded, not the given f); 5.3's sketch is hand-marked in full. It reads the
    problem model, not the params."""
    v = _parabola_values(parabola_model(params))
    a, h, q, bx, by = v.a, v.h, v.q, v.bx, v.by

    # stem diagram: the downward parabola, with C (turning point) and B marked.
    # Built inline (not via parabola_vertex_scene) so the window is guaranteed to
    # hold B, which need not sit inside a vertex-centred window.
    def f(x: float) -> float:
        return a * (x - h) ** 2 + q

    x_lo, x_hi = min(h, bx, 0) - 1.5, max(h, bx, 0) + 1.5
    curve = tuple(
        (x_lo + (x_hi - x_lo) * i / 120, f(x_lo + (x_hi - x_lo) * i / 120))
        for i in range(121)
    )
    ys = [float(q), float(by), 0.0]
    scene = CartesianScene(
        x_min=x_lo,
        x_max=x_hi,
        y_min=min(ys) - 1.0,
        y_max=max(ys) + 1.0,
        items=(
            Polyline(points=curve),
            ScenePoint(float(h), float(q), label="C", droplines=True, color="#2563EB"),
            ScenePoint(
                float(bx), float(by), label="B", droplines=True, color="#DC2626"
            ),
        ),
        x_ticks=tuple(float(t) for t in sorted({0, h, bx})),
        y_ticks=tuple(float(t) for t in sorted({0, int(q), int(by)})),
    )
    svg = render_scene(scene)

    return ProblemCard(
        instruction=(
            rf"The graph of $f(x) = a(x + p)^2 + q$ is drawn below. "
            rf"C$({h};\ {q})$ is the turning point of $f$ and "
            rf"B$({bx};\ {by})$ is a point on $f$."
        ),
        display_math=r"f(x) = a(x + p)^2 + q",
        worked_steps=[],
        graph_svg=svg,
        subparts=compose_parts(PARABOLA_PARTS, parabola_properties, v, detail),
    )


@dataclass(frozen=True)
class _ParabolaValues:
    """The values the parabola stem shares with its parts."""

    a: int  # f(x) = a(x − h)² + q
    h: int  # C = (h; q), the turning point
    q: int
    p: int  # the (x + p) form coefficient, = −h
    bx: int  # B, a second point on f
    by: int
    f: sympy.Expr  # f, expanded
    g_prime: sympy.Expr  # g′, f reflected in y = q


def _parabola_values(model: ProblemModel) -> _ParabolaValues:
    h, q = model.givens["turning_point"]
    bx, by = model.givens["point"]
    formula = model.ask("f_formula")
    return _ParabolaValues(
        a=formula.result("a_coeff"),
        h=h,
        q=q,
        p=-h,
        bx=bx,
        by=by,
        f=model.givens["f_shown"],
        g_prime=model.ask("sketch_g").result("g_prime"),
    )


def _parabola_f_formula(v: _ParabolaValues) -> PartText:
    a, h, q, p, bx, by = v.a, v.h, v.q, v.p, v.bx, v.by
    f_tex = sympy.latex(v.f)
    return PartText(
        rf"Show that $f(x) = {f_tex}$.",
        [
            MemoLine(
                rf"\text{{turning point }} C({h};\ {q})"
                rf"\;\Rightarrow\; f(x) = a(x {_signed(p)})^2 + {q}",
                hand=1,
            ),
            MemoLine.of(  # the substitution by hand, a graded
                Ticked(
                    rf"\text{{sub }} B({bx};\ {by}):\quad "
                    rf"{by} = a({bx} {_signed(p)})^2 + {q}",
                    hand=1,
                ),
                r" \;\Rightarrow\; ",
                Ticked(rf"a = {a}", engine=1),
            ),
            rf"f(x) = {a}(x {_signed(p)})^2 + {q} = {f_tex}",
        ],
    )


def _parabola_k_no_roots(v: _ParabolaValues) -> PartText:
    h, q = v.h, v.q
    f_tex = sympy.latex(v.f)
    return PartText(
        r"Determine the value(s) of $k$ for which $h(x) = f(x) + k$ "
        r"will have no real roots.",
        [
            MemoLine(
                rf"h(x) = {f_tex} + k;\quad "
                rf"\text{{maximum value }} = {q} + k \ (\text{{at }} x = {h})",
                hand=1,
            ),
            MemoLine(
                rf"\text{{downward, no real roots}} \Rightarrow {q} + k < 0"
                rf" \;\Rightarrow\; k < {-q}",
                engine=1,
            ),
        ],
    )


def _parabola_sketch_g(v: _ParabolaValues) -> PartText:
    h, q = v.h, v.q
    gp_tex = sympy.latex(v.g_prime)
    return PartText(
        rf"The graph of $y = g'(x)$, the derivative of $g$, is obtained by "
        rf"reflecting $f$ in the line $y = {q}$. Draw a sketch graph of $g$ if "
        rf"$g(0) < 0$, clearly indicating any stationary points.",
        [
            rf"\text{{reflect in }} y = {q}:\quad "
            rf"g'(x) = 2({q}) - f(x) = {gp_tex}",
            MemoLine(
                rf"g'(x) = {gp_tex} > 0 \text{{ for all }} x"
                rf"\ (\text{{minimum }} = {q} > 0)",
                hand=1,
            ),
            MemoLine(
                rf"$\therefore g$ is strictly increasing: no stationary points, "
                rf"inflection at $x = {h}$.",
                hand=1,
            ),
            # the shape, and g(0) < 0
            MemoLine(r"Sketch: an always-increasing cubic with $g(0) < 0$.", hand=2),
        ],
    )


PARABOLA_PARTS = (
    PartSpec("f_formula", _parabola_f_formula, default_marks=3),
    PartSpec("k_no_roots", _parabola_k_no_roots, default_marks=2),
    PartSpec("sketch_g", _parabola_sketch_g, default_marks=4),
)


@registers(exponential_inverse)
def template_exponential_inverse(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the NSC Q6 exponential + inverse. The stem
    draws both f (exponential) and g (line) once, meeting at A, with B (f's
    y-intercept) and E (g's x-intercept) marked; the four sub-parts read/compute off
    that single picture. All four have engine-graded answers (canonical 6 of the 11
    headline marks); the paper layer splits the rest into hand-marked method lines."""
    v = _exponential_values(params)
    p, q, ax, ay, by, m, c = v.p, v.q, v.ax, v.ay, v.by, v.m, v.c

    # stem diagram: both curves in one window that holds A, B, E, the asymptote y=q
    # and the origin. Built inline — two curves plus three named points need a
    # shared frame no single per-family scene builder sizes.
    pf = float(p)

    def f(x: float) -> float:
        return pf**x + q

    ex = float(-c / m)  # E, the x-intercept of g
    x_lo, x_hi = min(0.0, float(ax), ex) - 1.0, max(0.0, float(ax), ex) + 1.0
    y_feat = [0.0, float(q), float(by), float(ay)]
    y_lo, y_hi = min(y_feat) - 1.0, max(y_feat) + 1.0
    yspan = y_hi - y_lo
    clamp_lo, clamp_hi = y_lo - yspan, y_hi + yspan  # tame the exponential tail

    def _xs(i: int) -> float:
        return x_lo + (x_hi - x_lo) * i / 120

    fpts = tuple((_xs(i), min(max(f(_xs(i)), clamp_lo), clamp_hi)) for i in range(121))
    mf, cf = float(m), float(c)
    scene = CartesianScene(
        x_min=x_lo,
        x_max=x_hi,
        y_min=y_lo,
        y_max=y_hi,
        items=(
            Polyline(points=fpts),  # f, the exponential
            Polyline(
                points=((x_lo, mf * x_lo + cf), (x_hi, mf * x_hi + cf)),
                color="#16A34A",
            ),  # g, the line
            ConstantLine("h", float(q), label=f"y = {q}"),  # asymptote of f
            ScenePoint(
                float(ax), float(ay), label="A", droplines=True, color="#2563EB"
            ),
            ScenePoint(0.0, float(by), label="B", color="#DC2626"),
            ScenePoint(ex, 0.0, label="E", color="#16A34A"),
        ),
        x_ticks=tuple(float(t) for t in sorted({0, ax})),
        y_ticks=tuple(float(t) for t in sorted({0, int(q), int(by), int(ay)})),
    )
    svg = render_scene(scene)

    return ProblemCard(
        instruction=(
            rf"The graphs of $f(x) = p^x + q$ and $g(x) = mx + c$ are drawn below. "
            rf"A$({ax};\ {ay})$ is their point of intersection, B$(0;\ {by})$ is the "
            rf"$y$-intercept of $f$, and E is the $x$-intercept of $g$."
        ),
        display_math=r"f(x) = p^x + q \qquad g(x) = mx + c",
        worked_steps=[],
        graph_svg=svg,
        subparts=compose_parts(EXPONENTIAL_PARTS, exponential_inverse, v, detail),
    )


@dataclass(frozen=True)
class _ExponentialValues:
    """The values the exponential-inverse stem shares with its parts."""

    p: sympy.Rational  # f(x) = p^x + q
    q: int
    ax: int  # A, where f and g meet
    ay: int
    by: int  # B = (0; by), f's y-intercept
    m: sympy.Rational  # g(x) = mx + c
    c: sympy.Rational
    g: sympy.Expr  # g's right-hand side
    g_inverse: sympy.Expr


def _exponential_values(params: dict) -> _ExponentialValues:
    return _ExponentialValues(
        p=params["p"],
        q=params["q"],
        ax=params["ax"],
        ay=params["ay"],
        by=params["by"],
        m=params["g_slope"],
        c=params["g_intercept"],
        g=params["g_expr"],
        g_inverse=params["ginv_expr"],
    )


def _exponential_p_q(v: _ExponentialValues) -> PartText:
    p, q, ax, ay, by = v.p, v.q, v.ax, v.ay, v.by
    p_tex = sympy.latex(sympy.Rational(p))
    # p^ax = n^|ax|: read off n directly when ax > 0, via the reciprocal when ax < 0
    solve_p = (
        rf"p^{{{-ax}}} = \frac{{1}}{{{ay - q}}} \;\Rightarrow\; p = {p_tex}"
        if ax < 0
        else rf"p = {p_tex}"
    )
    return PartText(
        "Calculate the values of $p$ and $q$.",
        [
            # each line: the substitution by hand, the value graded
            MemoLine.of(
                Ticked(rf"f(0) = 1 + q = {by}", hand=1),
                r" \;\Rightarrow\; ",
                Ticked(rf"q = {q}", engine=1),
            ),
            MemoLine.of(
                Ticked(
                    rf"f({ax}) = p^{{{ax}}} {_signed(q) if q else ''} = {ay}", hand=1
                ),
                rf" \;\Rightarrow\; p^{{{ax}}} = {ay - q} \;\Rightarrow\; ",
                Ticked(solve_p, engine=1),
            ),
        ],
    )


def _exponential_range(v: _ExponentialValues) -> PartText:
    q = v.q
    direction = (
        r"p > 1 \Rightarrow f \text{ increases from the asymptote }"
        if v.p > 1
        else r"0 < p < 1 \Rightarrow f \text{ decreases towards the asymptote }"
    )
    return PartText(
        "Write down the range of $f$.",
        [MemoLine(rf"{direction} y = {q}: \quad y > {q}", engine=1)],
    )


def _exponential_g(v: _ExponentialValues) -> PartText:
    ax, ay, by = v.ax, v.ay, v.by
    m_tex, c_tex, g_tex = sympy.latex(v.m), sympy.latex(v.c), sympy.latex(v.g)
    return PartText(
        r"The graph of $g^{-1}$, the inverse of $g$, also passes through B. "
        r"Determine the equation of $g$ in the form $y = \ldots$",
        [
            MemoLine(
                rf"g^{{-1}} \text{{ through }} B(0;\ {by}) \;\Rightarrow\; "
                rf"g \text{{ through }} ({by};\ 0)",
                hand=1,
            ),
            MemoLine(rf"m = \dfrac{{{ay} - 0}}{{{ax} - ({by})}} = {m_tex}", engine=1),
            MemoLine(rf"0 = {m_tex}({by}) + c \;\Rightarrow\; c = {c_tex}", hand=1),
            MemoLine(rf"g(x) = {g_tex}", engine=1),
        ],
    )


def _exponential_g_inverse(v: _ExponentialValues) -> PartText:
    g_tex, ginv_tex = sympy.latex(v.g), sympy.latex(v.g_inverse)
    return PartText(
        r"Write down the equation of $g^{-1}$ in the form $y = \ldots$",
        [
            MemoLine(
                r"\text{swap } x \leftrightarrow y \text{ in } "
                rf"y = {g_tex}, \text{{ solve for }} y",
                hand=1,
            ),
            MemoLine(rf"g^{{-1}}(x) = {ginv_tex}", engine=1),
        ],
    )


EXPONENTIAL_PARTS = (
    PartSpec("p_q", _exponential_p_q, default_marks=4),
    PartSpec("range", _exponential_range, default_marks=1),
    PartSpec("g", _exponential_g, default_marks=4),
    PartSpec("g_inverse", _exponential_g_inverse, default_marks=2),
)


@registers(exponential_from_graph)
def template_exponential_from_graph(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    a, b, q = params["a"], params["b"], params["q"]
    y0, y1 = params["y_intercept"], params["point_y"]
    # coefficient of b in f(1) = a·b + q — render ±1·b as (−)b, never "1b"
    a_b = "b" if a == 1 else "-b" if a == -1 else f"{a}b"
    ans_tex = sympy.latex(params["answer"])

    svg = render_scene(exponential_scene(a, b, q, points=((0, y0), (1, y1))))

    steps = [
        # 1. read the asymptote off the sketch → q, form with unknown a, b
        rf"\text{{asymptote }} y = {q}"
        rf"\;\Rightarrow\; y = a \cdot b^{{x}} {_signed(q)}",
        # 2. y-intercept (0; y0) pins a, since a·b^0 = a
        rf"f(0) = a {_signed(q)} = {y0} \;\Rightarrow\; a = {a}",
        # 3. the neighbour (1; y1) pins b
        rf"f(1) = {a_b} {_signed(q)} = {y1} \;\Rightarrow\; b = {b}",
        # 4. state the equation
        rf"y = {ans_tex}",
    ]
    return ProblemCard(
        instruction=(
            "Determine the equation of the exponential graph $f$ from its graph, "
            r"in the form $y = a \cdot b^{x} + q$."
        ),
        display_math=r"y = a \cdot b^{x} + q",
        worked_steps=steps if detail == "full" else steps[-1:],
        graph_svg=svg,
    )


@registers(line_from_graph)
def template_line_from_graph(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m, c = params["m"], params["c"]
    x1, y1 = params["point1_x"], params["point1_y"]
    x2, y2 = params["point2_x"], params["point2_y"]
    ans_tex = sympy.latex(params["answer"])

    svg = render_scene(line_scene(m, c, points=((x1, y1), (x2, y2))))

    steps = [
        # 1. read the two labelled points → gradient
        rf"m = \dfrac{{{y2} - {_par(y1)}}}{{{x2} - {_par(x1)}}} = {m}",
        # 2. substitute one point into y = mx + c to pin the y-intercept
        rf"\text{{sub }}({x1};\ {y1}):\quad "
        rf"{y1} = ({m})({x1}) + c \;\Rightarrow\; c = {c}",
        # 3. state the equation
        rf"y = {ans_tex}",
    ]
    return ProblemCard(
        instruction=(
            "Determine the equation of the straight line $f$ from its graph, "
            r"in the form $y = mx + c$."
        ),
        display_math=r"y = mx + c",
        worked_steps=steps if detail == "full" else steps[-1:],
        graph_svg=svg,
    )


@registers(circle_from_graph)
def template_circle_from_graph(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = circle_from_graph_model(params)
    (a, b), (x0, y0) = m.givens["centre"], m.givens["point"]
    r2 = m.ask("equation").result("radius_sq")
    dx, dy = x0 - a, y0 - b  # offset of the labelled point from the centre
    # centred form (x - a)^2 + (y - b)^2: _signed(-a) renders "x - a" / "x + |a|"
    xt, yt = rf"(x {_signed(-a)})", rf"(y {_signed(-b)})"

    svg = render_scene(circle_scene(a, b, r2, point=(x0, y0)))

    steps = [
        # 1. read the centre off the sketch → form with unknown r²
        rf"\text{{centre }}({a};\ {b}) \;\Rightarrow\; {xt}^2 + {yt}^2 = r^2",
        # 2. distance from centre to the labelled point, squared → r²
        rf"r^2 = ({x0} {_signed(-a)})^2 + ({y0} {_signed(-b)})^2 "
        rf"= {_par(dx)}^2 + {_par(dy)}^2 = {r2}",
        # 3. state the equation
        rf"{xt}^2 + {yt}^2 = {r2}",
    ]
    return ProblemCard(
        instruction=(
            "Determine the equation of the circle from its graph, in the form "
            r"$(x - a)^2 + (y - b)^2 = r^2$."
        ),
        display_math=r"(x - a)^2 + (y - b)^2 = r^2",
        worked_steps=steps if detail == "full" else steps[-1:],
        graph_svg=svg,
    )


def _desc(e: sympy.Expr) -> str:
    """A polynomial in descending powers, as the papers print it: −x² + 16, not
    16 − x²."""
    return sympy.latex(e, order="lex")


def _coef(a) -> str:
    """A leading coefficient before a bracket: 1 → "", −1 → "-", else itself."""
    return "" if a == 1 else "-" if a == -1 else str(a)


def _parabola_line_scene(v: _ParabolaLineValues) -> CartesianScene:
    """The parabola-and-line stem: f, the line g through B and C, and the four
    named points A, B, C, D (by letter; their coordinates are what the parts ask)."""
    xs = (v.s, v.r, 0, v.dx)
    x_lo, x_hi = min(xs) - 1.5, max(xs) + 1.5
    ys = [0.0, float(v.cy), float(v.dy)]
    pad = max(2.0, 0.12 * (max(ys) - min(ys)))  # room above and below for labels
    y_lo, y_hi = min(ys) - pad, max(ys) + pad
    span = y_hi - y_lo

    def f(x: float) -> float:
        return v.a * (x - v.r) * (x - v.s)

    def _xs(i: int) -> float:
        return x_lo + (x_hi - x_lo) * i / 160

    # clip far outside the window so the curve's arms leave the frame cleanly
    curve = tuple(
        (_xs(i), min(max(f(_xs(i)), y_lo - span), y_hi + span)) for i in range(161)
    )
    m, c = float(v.m), float(v.cy)
    return CartesianScene(
        x_min=x_lo,
        x_max=x_hi,
        y_min=y_lo,
        y_max=y_hi,
        items=(
            Polyline(points=curve),
            Polyline(
                points=((x_lo, m * x_lo + c), (x_hi, m * x_hi + c)), color="#16A34A"
            ),
            ScenePoint(float(v.s), 0.0, label="A", color="#DC2626"),
            ScenePoint(float(v.r), 0.0, label="B", color="#DC2626"),
            ScenePoint(0.0, c, label="C", color="#16A34A"),
            ScenePoint(float(v.dx), float(v.dy), label="D", color="#2563EB"),
        ),
    )


@registers(parabola_and_line)
def template_parabola_and_line(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the P1 parabola-and-line question: one
    drawing of f and g with A, B, C, D named, and nine parts off it (see
    ``content/problems/parabola_and_line.py``). Papers pick the parts they ask.
    It reads the problem model, not the params."""
    v = _parabola_line_values(parabola_line_model(params))
    return ProblemCard(
        instruction=(
            rf"The graphs of $f(x) = {_desc(v.f)}$ and the straight line $g$ "
            r"are drawn below. A and B are the $x$-intercepts of $f$, C is the "
            r"$y$-intercept of $f$ and D is the turning point of $f$. The line $g$ "
            r"passes through B and C."
        ),
        display_math=rf"f(x) = {_desc(v.f)}",
        worked_steps=[],
        graph_svg=render_scene(_parabola_line_scene(v)),
        subparts=compose_parts(
            bind_conv(PARABOLA_LINE_PARTS, conv), parabola_and_line, v, detail
        ),
    )


@dataclass(frozen=True)
class _ParabolaLineValues:
    """The values the parabola-and-line stem shares with its parts."""

    a: int  # f(x) = a(x − r)(x − s)
    r: int  # B = (r; 0), where g meets the x-axis
    s: int  # A = (s; 0)
    b: int  # f(x) = ax² + bx + c
    f: sympy.Expr
    cy: int  # C = (0; cy)
    dx: int  # D, the turning point
    dy: int
    m: int  # g(x) = mx + cy
    g: sympy.Expr
    max_distance: int
    tx: int  # where the tangent to f is parallel to g
    ty: int
    k_tangent: int


def _parabola_line_values(model: ProblemModel) -> _ParabolaLineValues:
    f = model.givens["f"]
    g = model.ask("g")
    turning = model.ask("turning_point")
    tangent = model.ask("tangent_point")
    r = g.result("b_x")
    (s,) = model.ask("intercepts").result("x_roots") - {r}
    a, b, _ = sympy.Poly(f, sympy.Symbol("x")).all_coeffs()
    return _ParabolaLineValues(
        a=int(a),
        r=r,
        s=s,
        b=int(b),
        f=f,
        cy=g.result("c_y"),
        dx=turning.result("d_x"),
        dy=turning.result("d_y"),
        m=g.result("g_slope"),
        g=g.result("g_expr"),
        max_distance=model.ask("max_distance").result("max_distance"),
        tx=tangent.result("t_x"),
        ty=tangent.result("t_y"),
        k_tangent=model.ask("k_tangent").result("k_tangent"),
    )


def _pl_intercepts(v: _ParabolaLineValues, *, conv: Conventions) -> PartText:
    f_tex = _desc(v.f)
    factors = _factor_tex(v.r) + _factor_tex(v.s)
    monic = _desc(sympy.expand(v.f / v.a))
    steps = [MemoLine(rf"{f_tex} = 0", hand=1)]
    if v.a != 1:
        steps.append(rf"{monic} = 0 \quad (\div {_par(v.a)})")
    steps += [
        MemoLine(rf"{factors} = 0", hand=1),
        MemoLine(rf"x = {min(v.r, v.s)} \text{{ or }} x = {max(v.r, v.s)}", engine=1),
    ]
    return PartText("Calculate the $x$-coordinates of A and B.", steps)


def _pl_turning_point(v: _ParabolaLineValues, *, conv: Conventions) -> PartText:
    f_at = rf"{_coef(v.a)}({v.dx})^2"
    if v.b:
        f_at += rf" {_signed(v.b)}({v.dx})"
    f_at += rf" {_signed(v.cy)}"
    return PartText(
        "Calculate the coordinates of D.",
        [
            # the formula by hand, x graded (the DBE memo ticks this line twice)
            MemoLine.of(
                Ticked(
                    rf"x = -\dfrac{{b}}{{2a}} = -\dfrac{{{v.b}}}{{2({v.a})}}", hand=1
                ),
                " = ",
                Ticked(f"{v.dx}", engine=1),
            ),
            MemoLine(rf"f({v.dx}) = {f_at} = {v.dy}", engine=1),
            rf"D = ({v.dx};\ {v.dy})",
        ],
    )


def _pl_range(v: _ParabolaLineValues, *, conv: Conventions) -> PartText:
    if v.a < 0:
        why, rel = r"a < 0:\ \text{D is a maximum}", conv.le
    else:
        why, rel = r"a > 0:\ \text{D is a minimum}", conv.ge
    return PartText(
        "Write down the range of $f$.",
        [MemoLine(rf"{why} \;\Rightarrow\; y {rel} {v.dy}", engine=1)],
    )


def _pl_g(v: _ParabolaLineValues, *, conv: Conventions) -> PartText:
    return PartText(
        "Determine the equation of $g$.",
        [
            MemoLine(rf"C = (0;\ {v.cy}),\ B = ({v.r};\ 0)", hand=1),
            MemoLine(rf"m = \dfrac{{{v.cy} - 0}}{{0 - {_par(v.r)}}} = {v.m}", engine=1),
            MemoLine(rf"g(x) = {_desc(v.g)}", engine=1),
        ],
    )


def _pl_g_show(v: _ParabolaLineValues, *, conv: Conventions) -> PartText:
    """ "g" with its equation printed: the points, the gradient and the substitution
    earn the marks, by hand."""
    return PartText(
        rf"Show that $g(x) = {_desc(v.g)}$.",
        [
            MemoLine(rf"C = (0;\ {v.cy}),\ B = ({v.r};\ 0)", hand=1),
            MemoLine(rf"m = \dfrac{{{v.cy} - 0}}{{0 - {_par(v.r)}}} = {v.m}", hand=1),
            MemoLine(rf"{v.cy} = ({v.m})(0) + c \;\Rightarrow\; c = {v.cy}", hand=1),
            rf"g(x) = {_desc(v.g)}",
        ],
    )


def _pl_f_vs_g(v: _ParabolaLineValues, *, conv: Conventions) -> PartText:
    lo, hi = sorted((0, v.r))
    rel, side = (conv.ge, "above") if v.a < 0 else (conv.le, "below")
    return PartText(
        rf"Determine the values of $x$ for which $f(x) {rel} g(x)$.",
        [
            MemoLine(
                rf"f \text{{ and }} g \text{{ meet at C }} (x = 0) "
                rf"\text{{ and B }} (x = {v.r})",
                hand=1,
            ),
            MemoLine(
                rf"f \text{{ lies {side} }} g \text{{ between them}}: \quad "
                rf"{lo} {conv.le} x {conv.le} {hi}",
                engine=1,
            ),
        ],
    )


def _pl_max_distance(v: _ParabolaLineValues, *, conv: Conventions) -> PartText:
    x = sympy.Symbol("x")
    lo, hi = sorted((0, v.r))
    fx, gx = rf"\left({_desc(v.f)}\right)", rf"\left({_desc(v.g)}\right)"
    if v.a < 0:
        name, gap = f"{fx} - {gx}", sympy.expand(v.f - v.g)
    else:
        name, gap = f"{gx} - {fx}", sympy.expand(v.g - v.f)
    lead = gap.coeff(x, 2)
    return PartText(
        rf"Calculate the maximum vertical distance between $f$ and $g$ for "
        rf"${lo} {conv.le} x {conv.le} {hi}$.",
        [
            MemoLine(rf"d(x) = {name}", hand=1),
            MemoLine(rf"d(x) = {_desc(gap)}", hand=1),
            MemoLine(
                rf"d'(x) = {_desc(sympy.diff(gap, x))} = 0 \;\Rightarrow\; "
                rf"x = {v.tx}",
                hand=1,
            ),
            MemoLine(
                rf"d({v.tx}) = {_coef(lead)}({v.tx})^2 "
                rf"{_signed(gap.coeff(x, 1))}({v.tx}) = {v.max_distance}",
                engine=1,
            ),
        ],
    )


def _pl_tangent_point(v: _ParabolaLineValues, *, conv: Conventions) -> PartText:
    x = sympy.Symbol("x")
    return PartText(
        "Determine the coordinates of the point on $f$ at which the tangent to $f$ "
        "is parallel to $g$.",
        [
            MemoLine(rf"f'(x) = {_desc(sympy.diff(v.f, x))}", hand=1),
            MemoLine.of(
                Ticked(rf"f'(x) = m_g = {v.m}", hand=1),
                r" \;\Rightarrow\; ",
                Ticked(rf"x = {v.tx}", engine=1),
            ),
            MemoLine(
                rf"f({v.tx}) = {v.ty} \;\Rightarrow\; ({v.tx};\ {v.ty})", engine=1
            ),
        ],
    )


def _pl_line(v: _ParabolaLineValues) -> str:
    """y = mx + k with this paper's m, as printed in the k parts."""
    mx = "x" if v.m == 1 else "-x" if v.m == -1 else f"{v.m}x"
    return f"y = {mx} + k"


def _pl_k_tangent(v: _ParabolaLineValues, *, conv: Conventions) -> PartText:
    # self-contained: a paper may ask this without the tangent-point part before it
    x = sympy.Symbol("x")
    return PartText(
        rf"Determine the value of $k$ for which the line ${_pl_line(v)}$ is a "
        r"tangent to $f$.",
        # ticked for 2024 November's five marks (the part's own default is 2)
        [
            MemoLine(rf"f'(x) = {_desc(sympy.diff(v.f, x))}", hand=1),
            MemoLine(rf"{_desc(sympy.diff(v.f, x))} = {v.m}", hand=1),
            MemoLine(rf"x = {v.tx}", hand=1),
            MemoLine(
                rf"f({v.tx}) = {v.ty}:\ \text{{it touches }} f \text{{ at }} "
                rf"({v.tx};\ {v.ty})",
                hand=1,
            ),
            MemoLine(
                rf"{v.ty} = {_par(v.m)}({v.tx}) + k \;\Rightarrow\; k = {v.k_tangent}",
                engine=1,
            ),
        ],
    )


def _pl_k_two_meets(v: _ParabolaLineValues, *, conv: Conventions) -> PartText:
    x, k = sympy.Symbol("x"), sympy.Symbol("k")
    eq = sympy.expand(v.f - v.m * x)
    a, b, c0 = eq.coeff(x, 2), eq.coeff(x, 1), eq.coeff(x, 0)
    disc = sympy.expand(b**2 - 4 * a * (c0 - k))
    # Δ > 0 solved for k: Δ = b² − 4ac₀ + 4ak, so dividing by 4a flips it when a < 0
    k_rel = "<" if a < 0 else ">"
    return PartText(
        rf"Determine the values of $k$ for which the line ${_pl_line(v)}$ meets $f$ "
        r"at two points.",
        [
            MemoLine(
                rf"{_desc(v.f)} = {_pl_line(v)[4:]} \;\Rightarrow\; "
                rf"{_desc(eq)} - k = 0",
                hand=1,
            ),
            MemoLine(rf"\Delta = {_desc(disc)} > 0", hand=1),
            MemoLine(rf"\therefore\; k {k_rel} {v.k_tangent}", engine=1),
        ],
    )


PARABOLA_LINE_PARTS = (
    PartSpec("intercepts", _pl_intercepts, default_marks=3),
    PartSpec("turning_point", _pl_turning_point, default_marks=3),
    PartSpec("range", _pl_range, default_marks=1),
    PartSpec("g", _pl_g, default_marks=3),
    PartSpec("f_vs_g", _pl_f_vs_g, default_marks=2),
    PartSpec("max_distance", _pl_max_distance, default_marks=4),
    PartSpec("tangent_point", _pl_tangent_point, default_marks=4),
    PartSpec("k_tangent", _pl_k_tangent, default_marks=2),
    PartSpec("k_two_meets", _pl_k_two_meets, default_marks=3),
    PartSpec("g_show", _pl_g_show, default_marks=3, paper_only=True),
)


@dataclass(frozen=True)
class _HyperbolaLineValues:
    """The values the hyperbola-and-line stem shares with its parts."""

    a: int  # f(x) = a/(x + p) + q
    p: int
    q: int
    denom: str  # "x + 2" / "x - 3", as printed
    m: sympy.Rational  # g(x) = mx − y_B, so −g runs through A and B
    xa: int  # A, the x-intercept of f, on g too
    yb: int  # B, the y-intercept of f
    t: int  # h(x) = x + t, the axis of symmetry with positive gradient
    gh_x: int  # where g meets h
    gh_y: int
    f_plus_g_set: sympy.Set
    d: int  # the triangle's base |k − x_A|
    area: int
    k_set: frozenset


def _hyperbola_line_values(model: ProblemModel) -> _HyperbolaLineValues:
    f = model.givens["f"]
    p = -f["m"]
    g_h, k_area = model.ask("g_h"), model.ask("k_area")
    return _HyperbolaLineValues(
        a=f["a"],
        p=p,
        q=f["q"],
        denom=_factor_tex(-p)[1:-1],
        m=k_area.result("g_slope"),
        xa=model.ask("A").result("a_x"),
        yb=model.ask("B").result("b_y"),
        t=model.ask("h").result("t"),
        gh_x=g_h.result("gh_x"),
        gh_y=g_h.result("gh_y"),
        f_plus_g_set=model.ask("f_plus_g").result("f_plus_g_set"),
        d=k_area.result("d"),
        area=k_area.givens["area"],
        k_set=k_area.result("k_set"),
    )


def _line_tex(m: sympy.Rational, c: int) -> str:
    """mx + c as the papers print a line: \\frac{1}{2}x + 4, -x + 12, 3x."""
    if m == 1:
        mx = "x"
    elif m == -1:
        mx = "-x"
    else:
        mx = sympy.latex(m) + "x"
    return f"{mx} {_signed(c)}" if c else mx


def _hl_f_tex(v: _HyperbolaLineValues) -> str:
    return rf"\dfrac{{{v.a}}}{{{v.denom}}} {_signed(v.q)}"


def _hyperbola_line_scene(v: _HyperbolaLineValues) -> CartesianScene:
    """The hyperbola-and-line stem: f with its asymptotes, the line g through A,
    and A and B named (by letter; their coordinates are what the parts ask)."""
    # f is symmetric about M, so A's and B's images through M are on f too: holding
    # them shows the far branch as fully as the near one, where f ≥ −g is read;
    # the wider pad leaves room past A and B, where those answers' rays run
    mx, my = -v.p, v.q
    named = ((v.xa, 0), (0, v.yb))
    hold = tuple(
        (float(x), float(y))
        for px, py in named
        for x, y in ((px, py), (2 * mx - px, 2 * my - py))
    )
    scene = hyperbola_scene(v.a, v.p, v.q, hold=hold, width_pad=3.0)
    m, c = float(v.m), float(-v.yb)
    lo, hi = scene.x_min, scene.x_max
    return scene.__class__(
        **{
            **scene.__dict__,
            "items": scene.items
            + (
                Polyline(points=((lo, m * lo + c), (hi, m * hi + c)), color="#16A34A"),
                ScenePoint(float(v.xa), 0.0, label="A", color="#DC2626"),
                ScenePoint(0.0, float(v.yb), label="B", color="#DC2626"),
            ),
        }
    )


@registers(hyperbola_and_line)
def template_hyperbola_and_line(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the P1 hyperbola-and-line question: one
    drawing of f and g with A and B named, and seven parts off it (see
    ``content/problems/hyperbola_and_line.py``). Papers pick the parts they ask.
    It reads the problem model, not the params."""
    v = _hyperbola_line_values(and_line_model(params))
    f_tex, g_tex = _hl_f_tex(v), _line_tex(v.m, -v.yb)
    return ProblemCard(
        instruction=(
            rf"The graphs of $f(x) = {f_tex}$ and $g(x) = {g_tex}$ are drawn below. "
            r"A is the $x$-intercept of $f$ and B is its $y$-intercept. The line "
            r"$g$ passes through A."
        ),
        display_math=rf"f(x) = {f_tex} \qquad g(x) = {g_tex}",
        worked_steps=[],
        graph_svg=render_scene(_hyperbola_line_scene(v)),
        subparts=compose_parts(
            bind_conv(HYPERBOLA_LINE_PARTS, conv), hyperbola_and_line, v, detail
        ),
    )


def _hl_domain(v: _HyperbolaLineValues, *, conv: Conventions) -> PartText:
    return PartText(
        "Write down the domain of $f$.",
        [
            rf"{v.denom} \ne 0",
            MemoLine(rf"x \in \mathbb{{R}},\ x \ne {-v.p}", engine=1),
        ],
    )


def _hl_b(v: _HyperbolaLineValues, *, conv: Conventions) -> PartText:
    return PartText(
        "Calculate the coordinates of B.",
        [
            rf"f(0) = \dfrac{{{v.a}}}{{0 {_signed(v.p)}}} {_signed(v.q)} = {v.yb}",
            MemoLine(rf"B = (0;\ {v.yb})", engine=1),
        ],
    )


def _hl_a(v: _HyperbolaLineValues, *, conv: Conventions) -> PartText:
    return PartText(
        "Calculate the coordinates of A.",
        [
            MemoLine(rf"{_hl_f_tex(v)} = 0", hand=1),
            rf"\dfrac{{{v.a}}}{{{v.denom}}} = {-v.q}",
            rf"{v.denom} = {sympy.Rational(v.a, -v.q)} \;\Rightarrow\; x = {v.xa}",
            MemoLine(rf"A = ({v.xa};\ 0)", engine=1),
        ],
    )


def _hl_h(v: _HyperbolaLineValues, *, conv: Conventions) -> PartText:
    h = rf"x {_signed(v.t)}" if v.t else "x"
    return PartText(
        r"$h$ is the axis of symmetry of $f$ with a positive gradient. Determine "
        r"the equation of $h$ in the form $h(x) = \ldots$",
        [
            rf"M = ({-v.p};\ {v.q})",
            MemoLine(
                rf"y = x + c:\quad {v.q} = {-v.p} + c \;\Rightarrow\; c = {v.t}",
                hand=1,
            ),
            MemoLine(rf"h(x) = {h}", engine=1),
        ],
    )


def _hl_g_h(v: _HyperbolaLineValues, *, conv: Conventions) -> PartText:
    h = rf"x {_signed(v.t)}" if v.t else "x"
    return PartText(
        "Calculate the coordinates of the point where $g$ and $h$ intersect.",
        [
            MemoLine(rf"{_line_tex(v.m, -v.yb)} = {h}", hand=1),
            rf"{sympy.latex(v.m - 1)}x = {v.t + v.yb}",
            MemoLine(rf"x = {v.gh_x}", engine=1),
            MemoLine(
                rf"y = {v.gh_x} {_signed(v.t)} = {v.gh_y}"
                rf" \;\Rightarrow\; ({v.gh_x};\ {v.gh_y})",
                engine=1,
            ),
            # a coincidence, not a slip: say so, so a familiar answer isn't doubted
            *(
                [r"\text{This is A: A lies on } g \text{ and on } h \text{.}"]
                if (v.gh_x, v.gh_y) == (v.xa, 0)
                else []
            ),
        ],
    )


def _hl_f_plus_g(v: _HyperbolaLineValues, *, conv: Conventions) -> PartText:
    return PartText(
        r"Use the graphs to determine the values of $x$ for which "
        rf"$f(x) + g(x) {conv.ge} 0$.",
        [
            MemoLine(rf"f(x) + g(x) {conv.ge} 0 \iff f(x) {conv.ge} -g(x)", hand=1),
            rf"-g(x) = {_line_tex(-v.m, v.yb)}:\ \text{{the line through A and B}}",
            MemoLine(
                rf"f \text{{ on or above }} {{-g}}:\quad {conv.ineq(v.f_plus_g_set)}",
                engine=2,
            ),
        ],
    )


def _hl_k_area(v: _HyperbolaLineValues, *, conv: Conventions) -> PartText:
    lo, hi = sorted(v.k_set)
    base = rf"(k {_signed(-v.xa)})"
    m_abs = "" if abs(v.m) == 1 else sympy.latex(abs(v.m))
    times = r" \cdot " + m_abs if m_abs else " "
    return PartText(
        rf"A right-angled triangle has vertices A and D($k$; 0), its right angle at "
        rf"D and its third vertex on $g$. Calculate the values of $k$ for which its "
        rf"area is {v.area} square units.",
        [
            # the base and the height, a mark each
            MemoLine.of(
                Ticked(rf"AD = \lvert k {_signed(-v.xa)} \rvert", hand=1),
                r",\quad ",
                Ticked(
                    rf"\text{{height}} = \lvert g(k) \rvert = "
                    rf"{m_abs}\lvert k {_signed(-v.xa)} \rvert",
                    hand=1,
                ),
            ),
            MemoLine(rf"\tfrac{{1}}{{2}}{times}{base}^2 = {v.area}", hand=1),
            rf"{base}^2 = {v.d * v.d} \;\Rightarrow\; k {_signed(-v.xa)} = \pm {v.d}",
            MemoLine(rf"k = {lo} \text{{ or }} k = {hi}", engine=1),
        ],
    )


HYPERBOLA_LINE_PARTS = (
    PartSpec("domain", _hl_domain, default_marks=1),
    PartSpec("B", _hl_b, default_marks=1),
    PartSpec("A", _hl_a, default_marks=2),
    PartSpec("h", _hl_h, default_marks=2),
    PartSpec("g_h", _hl_g_h, default_marks=3),
    PartSpec("f_plus_g", _hl_f_plus_g, default_marks=3),
    PartSpec("k_area", _hl_k_area, default_marks=4),
)


def _c_term(k: int) -> str:
    """k·c as a memo writes it: c, -c, 3c."""
    return {1: "c", -1: "-c"}.get(k, f"{k}c")


def _meetings_scene(p: dict) -> CartesianScene:
    """f with dashed asymptotes and g, as the source draws them: no numbers on the
    figure, the curves named f and g."""
    a, c, q, h, x_f = p["a"], p["c"], p["q"], p["h"], p["x_f"]
    hold = ((0.0, float(c)), (float(x_f), float(x_f + c)), (float(h), float(q)))
    base = hyperbola_scene(a, c, q, hold=hold + ((float(-c), 0.0),))
    lo, hi = base.x_min, base.x_max
    items = [
        dataclasses.replace(i, label=None) if isinstance(i, ConstantLine) else i
        for i in base.items
    ]

    def f(x: float) -> float:
        return a / (x + c) + q

    span = base.y_max - base.y_min
    x_top = min(hi, base.y_max - c - 0.08 * span)  # g's last point in the window
    right = hi - 0.04 * (hi - lo)
    left = lo + 0.04 * (hi - lo)
    items += [
        Polyline(points=((lo, lo + c), (hi, hi + c)), color="#16A34A"),
        Label(x_top - 0.03 * (hi - lo), x_top + c, "g", color="#16A34A", italic=True,
              anchor="end"),
        Label(right, f(right) + 0.05 * span * (1 if a > 0 else -1), "f",
              italic=True, anchor="end"),
        Label(left, f(left) - 0.05 * span * (1 if a > 0 else -1), "f",
              italic=True, anchor="start"),
    ]  # fmt: skip
    return dataclasses.replace(base, items=tuple(items), x_ticks=(), y_ticks=())


@registers(hyperbola_from_line_meetings)
def template_hyperbola_from_line_meetings(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2025 November P1 Q6: f and g drawn with no
    numbers, g through the foot of f's vertical asymptote; g's x-intercept, f from
    where g meets it, and the translation onto an axis of symmetry (see
    ``content/problems/hyperbola_from_line_meetings.py``)."""
    return ProblemCard(
        instruction=(
            r"The graphs of $g(x) = x + c$ and $f(x) = \dfrac{a}{x + p} + q$ are "
            r"drawn below. The line $g$ crosses the $x$-axis at the same point as "
            r"the vertical asymptote of $f$."
        ),
        display_math="",
        worked_steps=[],
        graph_svg=render_scene(_meetings_scene(params)),
        subparts=compose_parts(
            HYPERBOLA_FROM_LINE_MEETINGS_PARTS,
            hyperbola_from_line_meetings,
            params,
            detail,
        ),
    )


def _meetings_x_int(p: dict) -> PartText:
    return PartText(
        "Write down the coordinates of the $x$-intercept of $g$ in terms of $p$.",
        [
            r"g \text{ crosses the } x\text{-axis on } x = -p",
            MemoLine(r"(-p;\ 0)", engine=1),
        ],
    )


def _meetings_equation(p: dict) -> PartText:
    h, x_f, c, a, q = p["h"], p["x_f"], p["c"], p["a"], p["q"]
    k = x_f - h
    f_c = rf"\dfrac{{a}}{{x + c}} {_signed(h)} + c"
    return PartText(
        rf"The line $g$ meets the horizontal asymptote of $f$ where $x = {h}$, and "
        rf"meets $f$ where $x = {x_f}$ and on the $y$-axis. Determine the equation "
        rf"of $f$.",
        [
            r"(-c;\ 0) \text{ is on } x = -p\text{, so } p = c",
            MemoLine(rf"q = g({h}) = {h} + c", hand=1),
            MemoLine(rf"f(x) = {f_c}", hand=1),
            rf"(0;\ c):\ c = \dfrac{{a}}{{c}} {_signed(h)} + c \;\Rightarrow\; "
            rf"a = {_c_term(-h)}",
            MemoLine(
                rf"({x_f};\ {x_f} + c):\ {x_f} + c = "
                rf"\dfrac{{{_c_term(-h)}}}{{{x_f} + c}} {_signed(h)} + c",
                hand=1,
            ),
            rf"{'' if k == 1 else _par(k)}({x_f} + c) = {_c_term(-h)}",
            rf"{k * x_f} {'+' if k > 0 else '-'} {_c_term(abs(k))} = {_c_term(-h)}",
            rf"{_c_term(x_f)} = {-k * x_f} \;\Rightarrow\; c = {c}",
            MemoLine.of(
                Ticked(rf"a = {a}", engine=1),
                r",\quad ",
                Ticked(rf"q = {h} {_signed(c)} = {q}", engine=1),
            ),
            rf"f(x) = \dfrac{{{a}}}{{x {_signed(c)}}} {_signed(q)}",
        ],
    )


def _meetings_shift(p: dict) -> PartText:
    c, q = p["c"], p["q"]
    axis = rf"x {_signed(c + q)}" if c + q else "x"
    vert = "down" if q < 0 else "up"
    horiz = "right" if q < 0 else "left"
    units = "unit" if abs(q) == 1 else "units"
    return PartText(
        "Describe the translation that takes $g$ onto the axis of symmetry of $f$ "
        "that cuts $f$ at two points.",
        [
            rf"\text{{axes of symmetry: }} y = \pm(x {_signed(c)}) {_signed(q)}",
            rf"a > 0\text{{: the one that cuts }} f \text{{ is }} y = {axis}",
            rf"g(x) = x {_signed(c)} \to y = {axis}",
            MemoLine(
                rf"\text{{{abs(q)} {units} {vert} (or {abs(q)} {units} to the "
                rf"{horiz})}}",
                hand=2,
            ),
        ],
    )


HYPERBOLA_FROM_LINE_MEETINGS_PARTS = (
    PartSpec("x_int", _meetings_x_int, default_marks=1),
    PartSpec("equation", _meetings_equation, default_marks=5),
    PartSpec("shift", _meetings_shift, default_marks=2),
)


@dataclass(frozen=True)
class _ParabolaExpValues:
    """The values the parabola-and-exponential stem shares with its parts."""

    a: int  # g(x) = a(x − r)(x − s)
    r: int  # the roots, r < s: B = (r; 0), C = (s; 0)
    s: int
    g: sympy.Expr
    b: int  # g(x) = ax² + bx + c
    cy: int  # g(0)
    xd: int  # D, g's turning point, on f's asymptote
    yd: int
    monotone: str  # "increasing" | "decreasing"
    monotone_set: sympy.Set
    k_set: sympy.Set
    root_sign: str  # "positive" | "negative"
    sign: int  # f(x) = sign·base^x + q
    q: int
    range_set: sympy.Set
    base: sympy.Rational
    dt: sympy.Rational
    ty: sympy.Rational  # T = (x_D; ty) on f


def _parabola_exp_values(model: ProblemModel) -> _ParabolaExpValues:
    giv = model.givens
    g = giv["g"]
    turning = model.ask("turning_point")
    base_q = model.ask("base_q")
    r, s = sorted(model.ask("roots").result("x_roots"))
    a, b, _ = sympy.Poly(g, sympy.Symbol("x")).all_coeffs()
    return _ParabolaExpValues(
        a=int(a),
        r=r,
        s=s,
        g=g,
        b=int(b),
        cy=model.ask("k_roots").result("c_y"),
        xd=turning.result("d_x"),
        yd=turning.result("d_y"),
        monotone=giv["monotone"],
        monotone_set=model.ask("monotone").result("monotone_set"),
        k_set=model.ask("k_roots").result("k_set"),
        root_sign=giv["root_sign"],
        sign=giv["f_sign"],
        q=base_q.result("q"),
        range_set=model.ask("range").result("range_set"),
        base=base_q.result("base"),
        dt=giv["dt"],
        ty=base_q.result("t_y"),
    )


def _base_tex(b: sympy.Rational) -> str:
    """An exponential's base as printed before ^x: 2, or a fraction in brackets."""
    return str(b) if b.is_integer else rf"\left(\dfrac{{{b.p}}}{{{b.q}}}\right)"


def _pe_f_tex(v: _ParabolaExpValues) -> str:
    """f with its numbers in: -\\left(\\dfrac{3}{2}\\right)^{x} + 4."""
    return rf"{'-' if v.sign < 0 else ''}{_base_tex(v.base)}^{{x}} {_signed(v.q)}"


def _parabola_exp_scene(v: _ParabolaExpValues) -> CartesianScene:
    """The parabola-and-exponential stem: g, f with its asymptote through D, the
    segment DT, and B, C, D and T named (by letter; their coordinates are what the
    parts ask)."""
    xs = (v.r, v.s, 0, v.xd)
    x_lo, x_hi = min(xs) - 1.5, max(xs) + 1.5
    ys = [0.0, float(v.cy), float(v.yd), float(v.ty)]
    pad = max(1.5, 0.12 * (max(ys) - min(ys)))
    y_lo, y_hi = min(ys) - pad, max(ys) + pad
    span = y_hi - y_lo

    def _xs(i: int) -> float:
        return x_lo + (x_hi - x_lo) * i / 160

    def _clip(y: float) -> float:
        return min(max(y, y_lo - span), y_hi + span)

    base = float(v.base)
    g_pts = tuple(
        (_xs(i), _clip(v.a * (_xs(i) - v.r) * (_xs(i) - v.s))) for i in range(161)
    )
    f_pts = tuple((_xs(i), _clip(v.sign * base ** _xs(i) + v.q)) for i in range(161))
    xd, yd, ty = float(v.xd), float(v.yd), float(v.ty)
    return CartesianScene(
        x_min=x_lo,
        x_max=x_hi,
        y_min=y_lo,
        y_max=y_hi,
        items=(
            Polyline(points=g_pts),
            Polyline(points=f_pts, color="#16A34A"),
            ConstantLine("h", yd),  # f's asymptote, through D; unlabelled: q is asked
            Polyline(points=((xd, yd), (xd, ty)), color="#6B7280", width=1.5),
            ScenePoint(float(v.r), 0.0, label="B", color="#DC2626"),
            ScenePoint(float(v.s), 0.0, label="C", color="#DC2626"),
            ScenePoint(xd, yd, label="D", color="#2563EB"),
            ScenePoint(xd, ty, label="T", color="#16A34A"),
        ),
    )


@registers(parabola_and_exponential)
def template_parabola_and_exponential(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the P1 parabola-and-exponential question: one
    drawing of g and f, D on f's asymptote, and nine parts off it (see
    ``content/problems/parabola_and_exponential.py``). Papers pick the parts they
    ask. It reads the problem model, not the params."""
    v = _parabola_exp_values(parabola_exp_model(params))
    f_form = rf"{'-' if v.sign < 0 else ''}a^{{x}} + q"
    side = "below" if v.ty < v.yd else "above"
    return ProblemCard(
        instruction=(
            rf"The graphs of $f(x) = {f_form}$ and $g(x) = {_desc(v.g)}$ are drawn "
            r"below. B and C are the $x$-intercepts of $g$ and D is the turning point "
            rf"of $g$; D lies on the asymptote of $f$. T is the point on $f$ "
            rf"directly {side} D, so DT is parallel to the $y$-axis."
        ),
        # f over g, aligned on "=": side by side overran an A5 print column
        display_math=(
            rf"\begin{{aligned}}f(x) &= {f_form} \\ g(x) &= {_desc(v.g)}\end{{aligned}}"
        ),
        worked_steps=[],
        graph_svg=render_scene(_parabola_exp_scene(v)),
        subparts=compose_parts(
            bind_conv(PARABOLA_EXP_PARTS, conv), parabola_and_exponential, v, detail
        ),
    )


def _pe_turning_point(v: _ParabolaExpValues, *, conv: Conventions) -> PartText:
    g_at = rf"{_coef(v.a)}({v.xd})^2 {_signed(v.b)}({v.xd}) {_signed(v.cy)}"
    return PartText(
        "Calculate the coordinates of D.",
        [
            MemoLine.of(
                Ticked(
                    rf"x = -\dfrac{{b}}{{2a}} = -\dfrac{{{v.b}}}{{2{_par(v.a)}}}",
                    hand=1,
                ),
                " = ",
                Ticked(f"{v.xd}", engine=1),
            ),
            MemoLine(rf"g({v.xd}) = {g_at} = {v.yd}", engine=1),
            rf"D = ({v.xd};\ {v.yd})",
        ],
    )


def _pe_monotone(v: _ParabolaExpValues, *, conv: Conventions) -> PartText:
    opens = "downward" if v.a < 0 else "upward"
    return PartText(
        rf"Write down the values of $x$ for which $g$ is {v.monotone}.",
        [
            rf"g \text{{ opens {opens}, its axis at }} x = {v.xd}",
            MemoLine(conv.ineq(v.monotone_set), engine=1),
        ],
    )


def _pe_roots(v: _ParabolaExpValues, *, conv: Conventions) -> PartText:
    g_tex = _desc(v.g)
    steps = [MemoLine(rf"{g_tex} = 0", hand=1)]
    if v.a != 1:
        steps.append(rf"{_desc(sympy.expand(v.g / v.a))} = 0 \quad (\div {_par(v.a)})")
    steps += [
        MemoLine(rf"{_factor_tex(v.r)}{_factor_tex(v.s)} = 0", hand=1),
        MemoLine(rf"x = {v.r} \text{{ or }} x = {v.s}", engine=1),
    ]
    return PartText("Calculate the $x$-intercepts of $g$.", steps)


def _pe_k_roots(v: _ParabolaExpValues, *, conv: Conventions) -> PartText:
    extreme = "maximum" if v.a < 0 else "minimum"
    side = "right" if v.xd > 0 else "left"
    return PartText(
        rf"Determine the values of $k$ for which $g(x) = k$ has two distinct "
        rf"{v.root_sign} roots.",
        [
            rf"g(0) = {v.cy},\quad \text{{{extreme} }} g({v.xd}) = {v.yd}",
            rf"y = k \text{{ cuts }} g \text{{ twice, {side} of the }} y\text{{-axis}}",
            MemoLine(conv.ineq(v.k_set, "k"), engine=2),
        ],
    )


def _pe_range(v: _ParabolaExpValues, *, conv: Conventions) -> PartText:
    side = "below" if v.sign < 0 else "above"
    return PartText(
        "Write down the range of $f$.",
        [
            rf"\text{{asymptote }} y = {v.yd} \text{{ (through D)}},\ f "
            rf"\text{{ {side} it}}",
            MemoLine(conv.ineq(v.range_set, "y"), engine=1),
        ],
    )


def _pe_base_q(v: _ParabolaExpValues, *, conv: Conventions) -> PartText:
    dt, ty = sympy.latex(v.dt), sympy.latex(v.ty)
    minus = "-" if v.sign < 0 else ""
    root = r"\quad (a > 0)" if v.xd % 2 == 0 else ""
    return PartText(
        rf"If DT $= {dt}$ units, calculate the values of $a$ and $q$.",
        [
            MemoLine(rf"q = {v.q} \quad (\text{{D lies on the asymptote}})", engine=1),
            MemoLine(rf"T = ({v.xd};\ {ty})", hand=1),
            MemoLine(rf"{ty} = {minus}a^{{{v.xd}}} {_signed(v.q)}", hand=1),
            MemoLine(
                rf"a^{{{v.xd}}} = {dt} \;\Rightarrow\; a = {sympy.latex(v.base)}{root}",
                engine=1,
            ),
        ],
    )


def _pe_is_function(v: _ParabolaExpValues, *, conv: Conventions) -> PartText:
    return PartText(
        "Why is $f$ a function?",
        [
            MemoLine(
                r"\text{Every } x\text{-value has exactly one } y\text{-value.}", hand=1
            )
        ],
    )


def _pe_h_def(v: _ParabolaExpValues) -> str:
    return rf"-f(x) {_signed(v.q)}" if v.sign < 0 else rf"f(x) {_signed(-v.q)}"


def _pe_h_inverse(v: _ParabolaExpValues, *, conv: Conventions) -> PartText:
    base = _base_tex(v.base)
    return PartText(
        rf"It is further given that $f(x) = {_pe_f_tex(v)}$ and "
        rf"$h(x) = {_pe_h_def(v)}$. Determine the equation of $h^{{-1}}$, the inverse "
        r"of $h$, in the form $y = \ldots$",
        [
            MemoLine(rf"h(x) = {_pe_h_def(v)} = {base}^{{x}}", hand=1),
            MemoLine(rf"x = {base}^{{y}}", hand=1),
            MemoLine(rf"y = \log_{{{sympy.latex(v.base)}}} x", engine=1),
        ],
    )


def _pe_sketch(v: _ParabolaExpValues, *, conv: Conventions) -> PartText:
    dt = sympy.latex(v.dt)
    shape = "increasing" if v.base > 1 else "decreasing"
    return PartText(
        r"T$'$ is the image of T on $h$. Sketch the graph of $h^{-1}$. Show clearly "
        r"its intercept with the axes, its asymptote, and T$''$, the image of T$'$ "
        r"on $h^{-1}$.",
        [
            rf"T' = ({v.xd};\ {dt}) \text{{ on }} h",
            MemoLine(rf"T'' = ({dt};\ {v.xd}) \text{{ on }} h^{{-1}}", hand=1),
            MemoLine(
                r"x\text{-intercept } (1;\ 0),\quad \text{asymptote } x = 0", hand=1
            ),
            MemoLine(
                rf"\text{{a log graph, {shape}, through }} (1;\ 0) \text{{ and }} T''",
                hand=1,
            ),
        ],
    )


PARABOLA_EXP_PARTS = (
    PartSpec("turning_point", _pe_turning_point, default_marks=3),
    PartSpec("monotone", _pe_monotone, default_marks=1),
    PartSpec("roots", _pe_roots, default_marks=3),
    PartSpec("k_roots", _pe_k_roots, default_marks=2),
    PartSpec("range", _pe_range, default_marks=1),
    PartSpec("base_q", _pe_base_q, default_marks=4),
    PartSpec("is_function", _pe_is_function, default_marks=1),
    PartSpec("h_inverse", _pe_h_inverse, default_marks=3),
    PartSpec("sketch", _pe_sketch, default_marks=3),
)


def _ph_tex(n) -> str:
    """A number for the memo: whole, or a fraction as \\dfrac."""
    return sympy.latex(sympy.Rational(n)).replace(r"\frac", r"\dfrac")


def _ph_coef(a) -> str:
    """The leading coefficient before a bracket: "", "-", "2", "-\\dfrac{1}{2}"."""
    return "" if a == 1 else "-" if a == -1 else _ph_tex(a)


def _ph_f_tex(p: dict) -> str:
    """f in vertex form, as printed: -\\dfrac{1}{2}(x - 1)^2 + 8."""
    return rf"{_ph_coef(p['a'])}{_factor_tex(p['p'])}^2 {_signed(p['q'])}"


def _ph_scene(p: dict) -> CartesianScene:
    """f and g = d/x, B (f's turning point, on g) and C (f's y-intercept) named
    by letter; their coordinates are what the parts ask. The axes are g's
    asymptotes."""
    r1, r2 = p["x_roots"]
    # B's image through the origin is on g too: holding it shows both branches
    xs = (r1, r2, 0, p["p"], -p["p"])
    x_lo, x_hi = min(xs) - 1.5, max(xs) + 1.5
    ys = [0.0, float(p["q"]), -float(p["q"]), float(p["c_y"])]
    pad = max(2.0, 0.15 * (max(ys) - min(ys)))  # room for B's label at the top
    y_lo, y_hi = min(ys) - pad, max(ys) + pad
    span = y_hi - y_lo

    def _clip(y: float) -> float:
        return min(max(y, y_lo - span), y_hi + span)

    a, h, q, d = float(p["a"]), p["p"], p["q"], p["d"]
    n = 160
    f_pts = tuple(
        (x, _clip(a * (x - h) ** 2 + q))
        for x in (x_lo + (x_hi - x_lo) * i / n for i in range(n + 1))
    )
    # each branch from where it leaves the clip band to the window's edge, spaced
    # geometrically so the bend near the axis is smooth
    eps = abs(d) / (3 * span + abs(y_lo) + abs(y_hi))

    def _branch(end: float) -> tuple:
        sign = 1 if end > 0 else -1
        ratio = abs(end) / eps
        return tuple(
            (sign * eps * ratio ** (i / n), _clip(d / (sign * eps * ratio ** (i / n))))
            for i in range(n + 1)
        )

    return CartesianScene(
        x_min=x_lo,
        x_max=x_hi,
        y_min=y_lo,
        y_max=y_hi,
        items=(
            Polyline(points=f_pts),
            Polyline(points=_branch(x_hi), color="#16A34A"),
            Polyline(points=_branch(x_lo), color="#16A34A"),
            ScenePoint(float(h), float(q), label="B", color="#DC2626"),
            ScenePoint(0.0, float(p["c_y"]), label="C", color="#DC2626"),
        ),
    )


@registers(parabola_hyperbola)
def template_parabola_hyperbola(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2023 Nov P1 Q5: f in vertex form and
    g = d/x through B, f's turning point; C is f's y-intercept. Seven parts (see
    ``content/problems/parabola_hyperbola.py``)."""
    p = params
    r1, r2 = p["x_roots"]
    return ProblemCard(
        instruction=(
            rf"The graphs of $f(x) = {_ph_f_tex(p)}$ and "
            r"$g(x) = \dfrac{d}{x}$ are drawn below. B, the turning point of $f$, "
            r"lies on $g$. $f$ cuts the $x$-axis at "
            rf"$({r1};\ 0)$ and $({r2};\ 0)$, and the $y$-axis at C."
        ),
        display_math="",
        worked_steps=[],
        graph_svg=render_scene(_ph_scene(p)),
        subparts=compose_parts(
            bind_conv(PH_PARTS, conv), parabola_hyperbola, params, detail
        ),
    )


def _ph_turning_point(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        "Write down the coordinates of B.",
        [
            r"f(x) = a(x - p)^2 + q \text{ has its turning point at } (p;\ q)",
            MemoLine.of(  # a tick per coordinate
                "B = (",
                Ticked(f"{p['tp_x']}", engine=1),
                r";\ ",
                Ticked(f"{p['tp_y']})", engine=1),
            ),
        ],
    )


def _ph_c_point(p: dict, *, conv: Conventions) -> PartText:
    c = _ph_tex(p["c_y"])
    steps = [
        MemoLine(
            rf"f(0) = {_ph_coef(p['a'])}(0 {_signed(-p['p'])})^2 {_signed(p['q'])}"
            rf" = {c}",
            hand=1,
        ),
        MemoLine(rf"C = (0;\ {c})", engine=1),
    ]
    if p["c_y"] == 0:
        steps.append(r"\text{C is the origin, an } x\text{-intercept too.}")
    return PartText("Calculate the coordinates of C.", steps)


def _ph_d_value(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        "Calculate the value of $d$.",
        [
            rf"{p['q']} = \dfrac{{d}}{{{p['p']}}}\quad(\text{{B on }} g)",
            MemoLine(rf"d = {p['d']}", engine=1),
        ],
    )


def _ph_g_range(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        "Write down the range of $g$.",
        [
            MemoLine(
                r"y \in \mathbb{R},\ y \ne 0\quad(\text{the asymptote } y = 0)",
                engine=1,
            )
        ],
    )


def _ph_product_sign(p: dict, *, conv: Conventions) -> PartText:
    r1, r2 = p["x_roots"]
    if p["a"] < 0:
        f_sign = (
            rf"f(x) {conv.ge} 0 \text{{ for }} {r1} {conv.le} x {conv.le} {r2},\ "
            rf"f(x) < 0 "
            r"\text{ elsewhere}"
        )
    else:
        f_sign = (
            rf"f(x) {conv.le} 0 \text{{ for }} {r1} {conv.le} x {conv.le} {r2},\ "
            rf"f(x) > 0 "
            r"\text{ elsewhere}"
        )
    pos, neg = ("x > 0", "x < 0") if p["d"] > 0 else ("x < 0", "x > 0")
    return PartText(
        rf"For which values of $x$ is $f(x) \cdot g(x) {conv.le} 0$?",
        [
            r"f(x) = 0, \text{ or } f \text{ and } g \text{ of opposite signs}"
            r"\ (g(x) \ne 0,\ x \ne 0)",
            MemoLine(f_sign, hand=1),
            MemoLine(
                rf"g(x) > 0 \text{{ for }} {pos},\ g(x) < 0 \text{{ for }} {neg}",
                hand=1,
            ),
            MemoLine(conv.ineq(p["product_set"]), engine=1),
        ],
    )


def _ph_g_tex(d: int) -> str:
    """d/x with its sign outside: -\\dfrac{27}{x}."""
    return rf"{'-' if d < 0 else ''}\dfrac{{{abs(d)}}}{{x}}"


def _ph_h_tex(m, k) -> str:
    return _line_tex(m, k) if k != "k" else rf"{_line_tex(m, 0)} + k"


def _ph_k_no_meet(p: dict, *, conv: Conventions) -> PartText:
    m, d = p["m"], p["d"]
    bound = p["k_set"].sup
    return PartText(
        rf"Calculate the values of $k$ for which $h(x) = {_ph_h_tex(m, 'k')}$ does "
        r"not meet $g$.",
        [
            MemoLine(rf"{_ph_h_tex(m, 'k')} = {_ph_g_tex(d)}", hand=1),
            MemoLine(rf"{_coef(m)}x^2 + kx {_signed(-d)} = 0", hand=1),
            MemoLine(
                rf"\Delta = k^2 - 4({m})({-d}) < 0\quad(\text{{no real roots}})",
                hand=1,
            ),
            MemoLine(
                rf"k^2 {_signed(4 * m * d)} < 0:\quad \text{{critical values }} "
                rf"k = \pm {bound}",
                hand=1,
            ),
            MemoLine(conv.ineq(p["k_set"], "k"), engine=1),
        ],
    )


def _ph_shift_to_tangent(p: dict, *, conv: Conventions) -> PartText:
    m, d, k, s = p["m"], p["d"], p["k_tan"], p["r_x"]
    r_y, f_r, t = _ph_tex(p["r_y"]), _ph_tex(p["f_at_r"]), _ph_tex(p["t"])
    side = "k > 0" if k > 0 else "k < 0"
    steps = [
        rf"R \text{{ right of the }} y\text{{-axis}}: {side},\ k = {k},\ "
        rf"h(x) = {_line_tex(m, k)}",
        rf"{_line_tex(m, k)} = {_ph_g_tex(d)} \;\Rightarrow\; "
        rf"{_coef(m)}x^2 {_signed(k)}x {_signed(-d)} = 0",
        MemoLine(
            rf"x^2 {_signed(-2 * s)}x + {s * s} = 0 \;\Rightarrow\; "
            rf"(x - {s})^2 = 0,\ x = {s}",
            hand=1,
        ),
        # R's y and f there, a mark each
        MemoLine.of(
            Ticked(rf"R = ({s};\ {r_y})", hand=1),
            r",\quad ",
            Ticked(rf"f({s}) = {f_r}", hand=1),
        ),
        MemoLine(rf"{f_r} + t = {r_y} \;\Rightarrow\; t = {t}", engine=1),
    ]
    if (s, p["r_y"]) == (p["tp_x"], p["tp_y"]):
        steps.append(r"\text{R is B: } f \text{ already passes through it.}")
    quadrant = p["quadrant"]
    return PartText(
        rf"$h$ is a tangent to $g$ at R, a point in the {quadrant} quadrant. "
        r"Calculate $t$ for which $y = f(x) + t$ passes through R.",
        steps,
    )


PH_PARTS = (
    PartSpec("turning_point", _ph_turning_point, default_marks=2),
    PartSpec("c_point", _ph_c_point, default_marks=2),
    PartSpec("d_value", _ph_d_value, default_marks=1),
    PartSpec("g_range", _ph_g_range, default_marks=1),
    PartSpec("product_sign", _ph_product_sign, default_marks=3),
    PartSpec("k_no_meet", _ph_k_no_meet, default_marks=5),
    PartSpec("shift_to_tangent", _ph_shift_to_tangent, default_marks=4),
)


def _el_base_tex(b) -> str:
    """The base as printed: 2, or (\\dfrac{1}{4}) in brackets."""
    return str(b) if b.q == 1 else rf"\left({_ph_tex(b)}\right)"


def _el_power_tex(b, x) -> str:
    """b raised to a whole x, as printed: 2^{3}, (\\dfrac{1}{4})^{-2}."""
    return rf"{_el_base_tex(b)}^{{{x}}}"


def _el_interval_tex(s: sympy.Interval) -> str:
    """An interval in bracket notation, as the memo writes a domain: [-2;\\ 4)."""
    left = "(" if s.left_open else "["
    right = ")" if s.right_open else "]"
    return rf"\left{left}{_ph_tex(s.inf)};\ {_ph_tex(s.sup)}\right{right}"


def _el_f_tex(p: dict) -> str:
    return rf"{_el_base_tex(p['b'])}^{{x}} - {p['c']}"


def _el_scene(p: dict) -> CartesianScene:
    """f on its domain, each end a dot (in it) or an open circle (out of it), its
    asymptote dashed and unlabelled (4.1 asks for it), and the line h through A
    and B, named by letter."""
    b, c, dom = float(p["b"]), p["c"], p["domain"]
    lo, hi = float(dom.inf), float(dom.sup)

    def f(x: float) -> float:
        return b**x - c

    ys = [0.0, -float(c), f(lo), f(hi)]
    pad = max(1.5, 0.1 * (max(ys) - min(ys)))
    y_lo, y_hi = min(ys) - pad, max(ys) + pad
    x_lo, x_hi = min(lo, 0.0) - 1.0, max(hi, 0.0) + 1.0
    n = 160
    f_pts = tuple((x, f(x)) for x in (lo + (hi - lo) * i / n for i in range(n + 1)))
    m, k = float(p["m"]), float(p["a_y"])
    return CartesianScene(
        x_min=x_lo,
        x_max=x_hi,
        y_min=y_lo,
        y_max=y_hi,
        items=(
            ConstantLine("h", -float(c)),
            Polyline(
                points=((x_lo, m * x_lo + k), (x_hi, m * x_hi + k)), color="#16A34A"
            ),
            Polyline(points=f_pts),
            ScenePoint(lo, f(lo), hollow=dom.left_open),
            ScenePoint(hi, f(hi), hollow=dom.right_open),
            ScenePoint(0.0, k, label="A", color="#DC2626"),
            ScenePoint(float(p["x_b"]), 0.0, label="B", color="#DC2626"),
        ),
    )


@registers(exponential_and_line)
def template_exponential_and_line(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2023 Nov P1 Q4: f = b^x − c on a restricted
    domain, A and B its intercepts, the line h through them and g = f + c. Seven
    parts (see ``content/problems/exponential_and_line.py``)."""
    p = params
    return ProblemCard(
        instruction=(
            rf"The graph of $f(x) = {_el_f_tex(p)}$, for "
            rf"$x \in {_el_interval_tex(p['domain'])}$, is drawn below with the "
            r"line $h$. $f$ cuts the $y$-axis at A and the $x$-axis at B, and $h$ "
            r"passes through both."
        ),
        display_math="",
        worked_steps=[],
        graph_svg=render_scene(_el_scene(p)),
        subparts=compose_parts(EL_PARTS, exponential_and_line, params, detail),
    )


def _el_asymptote(p: dict) -> PartText:
    return PartText(
        "Write down the equation of the asymptote of $f$.",
        [
            MemoLine(
                rf"\text{{as }} x \to {'-' if p['b'] > 1 else ''}\infty:\ "
                rf"{_el_base_tex(p['b'])}^{{x}} \to 0 \text{{, so }} f \to -{p['c']}:"
                rf"\quad y = -{p['c']}",
                engine=1,
            )
        ],
    )


def _el_x_intercept(p: dict) -> PartText:
    b, c, xb = p["b"], p["c"], p["x_b"]
    return PartText(
        "Calculate the coordinates of B.",
        [
            MemoLine(
                rf"f(x) = 0:\quad {_el_base_tex(b)}^{{x}} = {c} = "
                rf"{_el_power_tex(b, xb)}",
                hand=1,
            ),
            MemoLine(rf"x = {xb}:\quad B = ({xb};\ 0)", engine=1),
        ],
    )


def _el_line_equation(p: dict) -> PartText:
    b, c, xb, ay = p["b"], p["c"], p["x_b"], p["a_y"]
    m = _ph_tex(p["m"])
    return PartText(
        r"Determine the equation of $h$ in the form $h(x) = \ldots$",
        [
            MemoLine(
                rf"f(0) = {_el_power_tex(b, 0)} - {c} = {ay}:\quad A = (0;\ {ay})",
                hand=1,
            ),
            MemoLine(rf"m = \dfrac{{0 - ({ay})}}{{{xb} - 0}} = {m}", engine=1),
            MemoLine(rf"h(x) = {_ph_coef(p['m'])}x {_signed(ay)}", engine=1),
        ],
    )


def _el_vertical_distance(p: dict) -> PartText:
    b, c, x0 = p["b"], p["c"], p["x0"]
    hx, fx = p["h_x0"], p["f_x0"]
    top, bottom = ("h", "f") if hx > fx else ("f", "h")
    where = "between" if hx > fx else "outside"
    gap = rf"{_ph_tex(max(hx, fx))} - ({_ph_tex(min(hx, fx))})"
    return PartText(
        rf"Calculate the vertical distance between $h$ and $f$ at $x = {x0}$.",
        [
            MemoLine(
                rf"h({x0}) = {_ph_tex(p['m'])}({x0}) {_signed(p['a_y'])} "
                rf"= {_ph_tex(hx)}",
                hand=1,
            ),
            MemoLine(
                rf"f({x0}) = {_el_power_tex(b, x0)} - {c} = {_ph_tex(fx)}", hand=1
            ),
            MemoLine(
                rf"{top} \text{{ is above }} {bottom} \text{{ {where} A and B: }}"
                rf"{gap} = {_ph_tex(p['distance'])}",
                engine=1,
            ),
        ],
    )


def _el_shifted(p: dict) -> PartText:
    c, dom = p["c"], _el_interval_tex(p["domain"])
    return PartText(
        rf"$g(x) = f(x) + {c}$. Write down the equation of $g$, with its domain.",
        [
            MemoLine(
                rf"g(x) = {_el_f_tex(p)} + {c} = {_el_base_tex(p['b'])}^{{x}},"
                rf"\quad x \in {dom}",
                engine=1,
            )
        ],
    )


def _el_inverse_domain(p: dict) -> PartText:
    b, dom = p["b"], p["domain"]
    lo, hi = dom.inf, dom.sup
    way = "rises" if b > 1 else "falls"
    return PartText(
        r"Write down the domain of $g^{-1}$.",
        [
            MemoLine(
                rf"g \text{{ {way}}}:\ g({lo}) = {_ph_tex(b**lo)},\ "
                rf"g({hi}) = {_ph_tex(b**hi)}",
                hand=1,
            ),
            MemoLine(
                rf"\text{{range of }} g = \text{{domain of }} g^{{-1}}:\quad "
                rf"x \in {_el_interval_tex(p['inv_domain'])}",
                engine=1,
            ),
        ],
    )


def _el_inverse_equation(p: dict) -> PartText:
    b = p["b"]
    sub = sympy.latex(b)  # \frac, small in a subscript
    return PartText(
        r"Write down the equation of $g^{-1}$ in the form $y = \ldots$",
        [
            MemoLine(
                rf"\text{{swap }} x \text{{ and }} y:\quad x = {_el_base_tex(b)}^{{y}}",
                hand=1,
            ),
            MemoLine(
                rf"y = \log_{{{sub}}} x,\quad x \in "
                rf"{_el_interval_tex(p['inv_domain'])}",
                engine=1,
            ),
        ],
    )


EL_PARTS = (
    PartSpec("asymptote", _el_asymptote, default_marks=1),
    PartSpec("x_intercept", _el_x_intercept, default_marks=2),
    PartSpec("line_equation", _el_line_equation, default_marks=3),
    PartSpec("vertical_distance", _el_vertical_distance, default_marks=3),
    PartSpec("shifted", _el_shifted, default_marks=1),
    PartSpec("inverse_domain", _el_inverse_domain, default_marks=2),
    PartSpec("inverse_equation", _el_inverse_equation, default_marks=2),
)


@registers(exponential_point_image)
def template_exponential_point_image(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for f(x) = a^x + q through B (2024 Nov P1 Q4):
    a, the range, the sketch, and a point's image in y = x (see
    ``content/problems/exponential_point_image.py``)."""
    k, y_b = params["B"]
    return ProblemCard(
        instruction=(
            rf"For some $a > 0$, $f$ is given below, and the point "
            rf"$B({k};\ {sympy.latex(y_b)})$ lies on its graph."
        ),
        display_math=rf"f(x) = a^x {_epi_q(params['q'])}",
        worked_steps=[],
        subparts=compose_parts(
            EXPONENTIAL_POINT_IMAGE_PARTS, exponential_point_image, params, detail
        ),
    )


def _epi_q(q: int) -> str:
    """'- 1', '+ 3': the shift as f prints it (q is never 0)."""
    return f"- {-q}" if q < 0 else f"+ {q}"


def _epi_base(a) -> str:
    """a as a base: 2, or (2/3) bracketed."""
    return str(a) if a.is_Integer else rf"\left({sympy.latex(a)}\right)"


def _exponential_point_image_base(p: dict) -> PartText:
    k, y_b = p["B"]
    q, a = p["q"], p["a"]
    power = y_b - q
    steps = [
        MemoLine(rf"f({k}) = a^{{{k}}} {_epi_q(q)} = {sympy.latex(y_b)}", hand=1),
        rf"a^{{{k}}} = {sympy.latex(power)}",
    ]
    if k < 0:  # a^{-k} = 1/power
        steps.append(rf"a^{{{-k}}} = {sympy.latex(1 / power)}")
    steps.append(MemoLine(rf"a = {sympy.latex(a)} \quad (a > 0)", engine=1))
    return PartText("Calculate $a$.", steps)


def _exponential_point_image_range(p: dict) -> PartText:
    return PartText(
        "Write down the range of $f$.",
        [MemoLine(rf"y > {p['q']} \quad \text{{(}} a^x > 0 \text{{)}}", engine=1)],
    )


def _exponential_point_image_sketch(p: dict) -> PartText:
    a, q = p["a"], p["q"]
    y0 = p["y_intercept"]
    # a mark each for the intercept, the asymptote and the shape
    steps = [
        MemoLine(
            rf"\text{{y-intercept: }} f(0) = 1 {_epi_q(q)} = {y0}:\ (0;\ {y0})",
            hand=1,
        ),
        MemoLine(rf"\text{{asymptote: }} y = {q}", hand=1),
    ]
    points = [(0, int(y0))]
    if q < 0:
        n = p["x_intercept"]
        steps.append(
            rf"\text{{x-intercept: }} {_epi_base(a)}^x = {-q} = "
            rf"{_epi_base(a)}^{{{n}}},\ x = {n}:\ ({n};\ 0)"
        )
        if n != 0:
            points.append((int(n), 0))
    else:
        steps.append(rf"\text{{no x-intercept: }} f(x) > {q} > 0")
    rising = a > 1
    steps.append(
        MemoLine(
            r"\text{shape: rising } (a > 1)"
            if rising
            else r"\text{shape: falling } (0 < a < 1)",
            hand=1,
        )
    )
    scene = exponential_scene(1, float(a), q, points=tuple(points))
    return PartText(
        "Draw a sketch of $f$, labelling where it cuts the axes and its asymptote.",
        steps,
        memo_svg=render_scene(scene),
    )


def _exponential_point_image_image(p: dict) -> PartText:
    a, q, y_c, x_c = p["a"], p["q"], p["y_c"], p["x_c"]
    base = _epi_base(a)
    level = y_c - q
    image = p["image"]
    return PartText(
        rf"$C$ is the point on $f$ where $y = {sympy.latex(y_c)}$. Reflect $C$ in "
        r"the line $y = x$ to get $C'$, and find the coordinates of $C'$.",
        [
            MemoLine(rf"{base}^x {_epi_q(q)} = {sympy.latex(y_c)}", hand=1),
            rf"{base}^x = {sympy.latex(level)} = {base}^{{{x_c}}}",
            MemoLine(rf"x = {x_c}, \quad C({x_c};\ {sympy.latex(y_c)})", engine=1),
            MemoLine(
                rf"C'({sympy.latex(image[0])};\ {sympy.latex(image[1])})", engine=1
            ),
        ],
    )


EXPONENTIAL_POINT_IMAGE_PARTS = (
    PartSpec("base", _exponential_point_image_base, default_marks=2),
    PartSpec("range", _exponential_point_image_range, default_marks=1),
    PartSpec("sketch", _exponential_point_image_sketch, default_marks=3),
    PartSpec("image", _exponential_point_image_image, default_marks=3),
)


@registers(log_inverse_shifted_range)
def template_log_inverse_shifted_range(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2025 November P1 Q4: f = log_{1/n} x drawn
    with A and (P ; t) on it, then t, A, f⁻¹, its asymptote, its sketch and the
    range of f⁻¹ moved right (see ``content/problems/log_inverse_shifted_range.py``).
    """
    n, big_p = params["n"], params["P"]
    return ProblemCard(
        instruction=(
            rf"The graph of $f(x) = \log_{{{_li_base(n)}}} x$ is drawn below. A is "
            rf"the $x$-intercept of $f$, and $({big_p};\ t)$ lies on $f$."
        ),
        display_math=rf"f(x) = \log_{{{_li_base(n)}}} x",
        worked_steps=[],
        graph_svg=render_scene(_li_scene(n, big_p, params["t"])),
        subparts=compose_parts(
            LOG_INVERSE_SHIFTED_RANGE_PARTS, log_inverse_shifted_range, params, detail
        ),
    )


def _li_base(n: int) -> str:
    return rf"\frac{{1}}{{{n}}}"


def _li_scene(n: int, big_p: int, t: int) -> CartesianScene:
    """f = log_{1/n} x falling through A(1 ; 0) and (P ; t). No numbers on the
    axes: the source prints only the point's P."""
    x_hi = big_p * 1.15 + 0.5
    y_lo, y_hi = t - 1.0, max(2.0, (1 - t) / 2)

    def f(x: float) -> float:
        return -math.log(x) / math.log(n)

    x_start = n ** (-(y_hi + 1))  # f(x_start) = y_hi + 1, above the window
    xs = [x_start * (x_hi / x_start) ** (i / 240) for i in range(241)]
    return CartesianScene(
        x_min=-0.12 * x_hi,
        x_max=x_hi,
        y_min=y_lo,
        y_max=y_hi,
        items=(
            Polyline(points=tuple((x, f(x)) for x in xs)),
            ScenePoint(1.0, 0.0, label="A"),
            ScenePoint(float(big_p), float(t), label=f"({big_p} ; t)"),
            Label(x_hi * 0.97, f(x_hi * 0.97) + 0.35, "f", italic=True),
        ),
    )


def _log_inverse_shifted_range_t(p: dict) -> PartText:
    n, big_p, k = p["n"], p["P"], p["k"]
    return PartText(
        "Calculate the value of $t$.",
        [
            rf"t = \log_{{{_li_base(n)}}} {big_p}",
            rf"\left({_li_base(n)}\right)^{{t}} = {big_p} = {n}^{{{k}}} = "
            rf"\left({_li_base(n)}\right)^{{{-k}}}",
            MemoLine(rf"t = {-k}", engine=1),
        ],
    )


def _log_inverse_shifted_range_intercept(p: dict) -> PartText:
    n = p["n"]
    return PartText(
        "Write down the coordinates of A.",
        [
            rf"\log_{{{_li_base(n)}}} x = 0 \;\Rightarrow\; x = "
            rf"\left({_li_base(n)}\right)^{{0}} = 1",
            MemoLine(r"A(1;\ 0)", engine=1),
        ],
    )


def _log_inverse_shifted_range_inverse(p: dict) -> PartText:
    n = p["n"]
    return PartText(
        r"Determine the equation of $f^{-1}$, the inverse of $f$, in the form "
        r"$y = \ldots$",
        [
            rf"y = \log_{{{_li_base(n)}}} x",
            MemoLine(
                rf"\text{{swap }} x \leftrightarrow y:\quad "
                rf"x = \log_{{{_li_base(n)}}} y",
                hand=1,
            ),
            MemoLine(
                rf"y = \left({_li_base(n)}\right)^{{x}} \quad (= {n}^{{-x}})", engine=1
            ),
        ],
    )


def _log_inverse_shifted_range_asymptote(p: dict) -> PartText:
    return PartText(
        r"Write down the equation of the asymptote of $f^{-1}$.",
        [
            MemoLine(
                r"f \text{ has the asymptote } x = 0, \text{ so } f^{-1} "
                r"\text{ has } y = 0",
                engine=1,
            )
        ],
    )


def _log_inverse_shifted_range_sketch(p: dict) -> PartText:
    n = p["n"]
    # the asymptote is the x-axis itself: a dashed line and label would sit on it
    scene = exponential_scene(
        1, 1 / n, 0, points=((0, 1), (-1, n)), show_asymptote=False
    )
    return PartText(
        r"Draw the graph of $f^{-1}$. Show its intercepts with the axes, one other "
        "point on it, and its asymptote.",
        [
            # the DBE memo's three: the shape (with the asymptote), the
            # y-intercept, one other point
            MemoLine(
                r"\text{shape: falling, since } 0 < \tfrac{1}{" + str(n) + r"} < 1",
                hand=1,
            ),
            MemoLine(
                r"\text{y-intercept: } \left(" + _li_base(n) + r"\right)^{0} = 1:\ "
                r"(0;\ 1); \text{ no x-intercept}",
                hand=1,
            ),
            r"\text{asymptote: } y = 0",
            MemoLine(
                r"\text{another point: } \left("
                + _li_base(n)
                + r"\right)^{-1} = "
                + rf"{n}:\ (-1;\ {n})",
                hand=1,
            ),
        ],
        memo_svg=render_scene(scene),
    )


def _log_inverse_shifted_range_shifted_range(p: dict) -> PartText:
    n, d, x_from, top = p["n"], p["d"], p["x_from"], p["top"]
    unit = "unit" if d == 1 else "units"
    return PartText(
        rf"The graph of $h$ is $f^{{-1}}$ translated {d} {unit} to the right. "
        rf"Determine the $y$-values of $h$ where $x > {x_from}$.",
        [
            rf"h(x) = \left({_li_base(n)}\right)^{{x - {d}}}",
            rf"h({x_from}) = \left({_li_base(n)}\right)^{{{x_from - d}}} = {top}:\ "
            rf"({x_from};\ {top}) \text{{ lies on }} h",
            MemoLine(
                rf"h \text{{ falls towards }} y = 0, \text{{ so for }} x > {x_from}:"
                rf"\quad 0 < y < {top}",
                engine=2,
            ),
        ],
    )


LOG_INVERSE_SHIFTED_RANGE_PARTS = (
    PartSpec("t", _log_inverse_shifted_range_t, default_marks=1),
    PartSpec("intercept", _log_inverse_shifted_range_intercept, default_marks=1),
    PartSpec("inverse", _log_inverse_shifted_range_inverse, default_marks=2),
    PartSpec("asymptote", _log_inverse_shifted_range_asymptote, default_marks=1),
    PartSpec("sketch", _log_inverse_shifted_range_sketch, default_marks=3),
    PartSpec(
        "shifted_range", _log_inverse_shifted_range_shifted_range, default_marks=2
    ),
)


# ── a parabola turning where a hyperbola's asymptotes meet (compound) ───────


def _pc_term(coef, power: str, first: bool) -> str:
    """One term of a polynomial as a memo writes it: '-\frac{1}{2}x^{2}', '+ 3x'."""
    if coef == 0:
        return ""
    mag = abs(coef)
    body = ("" if mag == 1 and power else sympy.latex(mag)) + power
    if first:
        return f"-{body}" if coef < 0 else body
    return f" - {body}" if coef < 0 else f" + {body}"


def _pc_poly(*coefs) -> str:
    """a, b, c (highest power first) as 'ax^{2} + bx + c', zero terms left out."""
    powers = ("x^{2}", "x", "")[-len(coefs) :]
    out = ""
    for coef, power in zip(coefs, powers):
        out += _pc_term(coef, power, not out)
    return out or "0"


def _pc_g_tex(p: dict) -> str:
    return rf"g(x) = -\dfrac{{{-p['k']}}}{{x - {p['p']}}} + {p['q']}"


def _pc_scene(p: dict) -> CartesianScene:
    """f and g with g's asymptotes dashed; P, D, M and T marked, D with its
    coordinates (the one point the source prints)."""
    h, q, k, n = p["p"], p["q"], p["k"], p["n"]
    a = float(p["a"])
    x_lo, x_hi = min(h - n, 0) - 1.5, h + n + 1.5
    y_top = max(q, float(p["c"]))
    y_hi = y_top + 0.35 * y_top + 1
    y_lo = -0.45 * y_top - 1
    span = y_hi - y_lo

    def _clip(y: float) -> float:
        return min(max(y, y_lo - span), y_hi + span)

    steps = 240
    xs = [x_lo + (x_hi - x_lo) * i / steps for i in range(steps + 1)]
    f_pts = tuple((x, _clip(a * (x - h) ** 2 + q)) for x in xs)
    left = [(x, _clip(k / (x - h) + q)) for x in xs if x < h - 1e-3]
    right = [(x, _clip(k / (x - h) + q)) for x in xs if x > h + 1e-3]
    d_label = f"D({p['d_x']} ; {p['d_y']})"
    # The placer clears other labels but not curves, and its first choice
    # (up-right) sits on g. Below-right of D lies between f, falling steeply, and
    # g, rising slowly: about 20 px right and 14 px down in the default plot area
    # (254 × 184 px).
    d_lx = float(p["d_x"]) + 20 * (x_hi - x_lo) / 254
    d_ly = float(p["d_y"]) - 14 * span / 184
    return CartesianScene(
        x_min=x_lo,
        x_max=x_hi,
        y_min=y_lo,
        y_max=y_hi,
        items=(
            ConstantLine("v", float(h)),
            ConstantLine("h", float(q)),
            Polyline(points=f_pts),
            Polyline(points=(*left, None, *right), color="#16A34A"),
            ScenePoint(float(h), float(q), label="P"),
            ScenePoint(float(p["d_x"]), float(p["d_y"])),
            Label(d_lx, d_ly, d_label, anchor="start"),
            ScenePoint(float(h - n), 0.0, label="M"),
            ScenePoint(float(p["t_x"]), 0.0, label="T"),
            Label(x_lo + 0.6, _clip(a * (x_lo + 0.6 - h) ** 2 + q), "f", italic=True),
        ),
    )


@registers(parabola_at_hyperbola_centre)
def template_parabola_at_hyperbola_centre(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2025 November P1 Q5: f turns at P, where
    g's asymptotes meet, and the two meet at D (see
    ``content/problems/parabola_at_hyperbola_centre.py``)."""
    p = params
    return ProblemCard(
        instruction=(
            r"The graphs of $f(x) = ax^2 + bx + c$ and "
            rf"${_pc_g_tex(p)}$ are drawn below. $P$ is the turning point of $f$ "
            r"and the point of intersection of the asymptotes of $g$. The graphs "
            rf"intersect at $D({p['d_x']};\ {p['d_y']})$. $M$ and $T$ are "
            r"$x$-intercepts of $f$ and $g$ respectively."
        ),
        display_math="",
        worked_steps=[],
        graph_svg=render_scene(_pc_scene(p)),
        subparts=compose_parts(
            bind_conv(PARABOLA_AT_HYPERBOLA_CENTRE_PARTS, conv),
            parabola_at_hyperbola_centre,
            p,
            detail,
        ),
    )


def _pc_domain(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        r"Write down the domain of $g$.",
        [
            rf"\text{{vertical asymptote: }} x = {p['p']}",
            MemoLine(rf"x \in \mathbb{{R}},\ x \neq {p['p']}", engine=1),
        ],
    )


def _pc_range(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        r"Write down the range of $f$.",
        [
            rf"P({p['p']};\ {p['q']}) \text{{, where the asymptotes }} "
            rf"x = {p['p']} \text{{ and }} y = {p['q']} \text{{ meet}}",
            r"f \text{ turns at } P \text{ and opens downwards}",
            MemoLine(rf"y {conv.le} {p['q']}", engine=1),
        ],
    )


def _pc_g_below(p: dict, *, conv: Conventions) -> PartText:
    h, q = p["p"], p["q"]
    return PartText(
        rf"Determine the values of $x$ for which $g(x) {conv.le} f(x)$.",
        [
            rf"x < {h}:\ g(x) > {q} {conv.ge} f(x)",
            rf"x > {h}:\ g \text{{ rises from below and meets }} f \text{{ only at }} "
            rf"D({p['d_x']};\ {p['d_y']})",
            MemoLine(rf"{h} < x {conv.le} {p['d_x']}", engine=2),
        ],
    )


def _pc_below_d(p: dict, *, conv: Conventions) -> PartText:
    h, s = p["p"], p["s"]
    return PartText(
        rf"Determine the values of $x$ for which $f(x) < {p['d_y']}$.",
        [
            rf"f({p['d_x']}) = {p['d_y']},\ \text{{and by symmetry in }} x = {h}:\ "
            rf"f({h - s}) = {p['d_y']}",
            r"f \text{ opens downwards}",
            MemoLine.of(  # a tick per interval
                Ticked(rf"x < {h - s}", engine=1),
                r" \text{ or } ",
                Ticked(rf"x > {p['d_x']}", engine=1),
            ),
        ],
    )


def _pc_show(p: dict, *, conv: Conventions) -> PartText:
    h, q, s = p["p"], p["q"], p["s"]
    a = p["a"]
    return PartText(
        rf"Show that the equation of the parabola is "
        rf"$f(x) = {_pc_poly(a, p['b'], p['c'])}$.",
        [
            MemoLine(rf"y = a(x {_signed(-h)})^2 + {q}", hand=1),
            MemoLine(rf"{p['d_y']} = a({p['d_x']} {_signed(-h)})^2 + {q}", hand=1),
            rf"{p['d_y'] - q} = {s * s}a \;\Rightarrow\; a = {sympy.latex(a)}",
            rf"y = {sympy.latex(a)}(x {_signed(-h)})^2 + {q}",
            MemoLine(
                rf"y = {sympy.latex(a)}({_pc_poly(1, -2 * h, h * h)}) + {q}", hand=1
            ),
            rf"y = {_pc_poly(a, p['b'], p['c'])}",
        ],
    )


def _pc_mt(p: dict, *, conv: Conventions) -> PartText:
    h, q, k, n = p["p"], p["q"], p["k"], p["n"]
    m_x, t_x = p["m_point"][0], p["t_x"]
    return PartText(
        r"Calculate the length of $MT$.",
        [
            rf"{_pc_poly(p['a'], p['b'], p['c'])} = 0",
            MemoLine(rf"{_pc_poly(1, -2 * h, h * h - n * n)} = 0", hand=1),
            rf"(x {_signed(-(h + n))})(x {_signed(-(h - n))}) = 0",
            MemoLine(rf"x = {h + n} \text{{ or }} x = {m_x}", hand=1),
            MemoLine(rf"M({m_x};\ 0)", engine=1),
            MemoLine(rf"0 = -\dfrac{{{-k}}}{{x - {h}}} + {q}", hand=1),
            MemoLine(
                rf"{q}(x - {h}) = {-k} \;\Rightarrow\; x = {sympy.latex(t_x)}",
                engine=1,
            ),
            rf"T\left({sympy.latex(t_x)};\ 0\right)",
            MemoLine(
                rf"MT = {sympy.latex(t_x)} - ({m_x}) = {sympy.latex(p['mt'])}"
                r"\text{ units}",
                engine=1,
            ),
        ],
    )


def _pc_tangent(p: dict, *, conv: Conventions) -> PartText:
    grad, d_x, d_y = p["gradient"], p["d_x"], p["d_y"]
    c = d_y - grad * d_x
    return PartText(
        r"Determine the equation of the tangent to $f$ at $D$.",
        [
            MemoLine(rf"f'(x) = {_pc_poly(2 * p['a'], p['b'])}", hand=1),
            MemoLine(rf"m = f'({d_x}) = {sympy.latex(grad)}", hand=1),
            rf"{d_y} = {sympy.latex(grad)}({d_x}) + c \;\Rightarrow\; "
            rf"c = {sympy.latex(c)}",
            MemoLine(rf"y = {_pc_poly(grad, c)}", engine=1),
        ],
    )


PARABOLA_AT_HYPERBOLA_CENTRE_PARTS = (
    PartSpec("domain", _pc_domain, default_marks=1),
    PartSpec("range", _pc_range, default_marks=1),
    PartSpec("g_below", _pc_g_below, default_marks=2),
    PartSpec("below_d", _pc_below_d, default_marks=2),
    PartSpec("show", _pc_show, default_marks=3),
    PartSpec("mt", _pc_mt, default_marks=6),
    PartSpec("tangent", _pc_tangent, default_marks=3),
)


@registers(speed_time_decelerate)
def template_speed_time_decelerate(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for Cambridge 0580 2025 Specimen P4 9: a
    speed-time graph, constant speed then slowing to rest; (a) the deceleration,
    (b) the distance (see ``content/problems/speed_time_decelerate.py``)."""
    p = params
    return ProblemCard(
        instruction=f"The graph shows the speed of a {p['vehicle']} over "
        f"{p['t2']} seconds of its journey.",
        display_math="",
        worked_steps=[],
        graph_svg=speed_time_svg(p["v"], p["t1"], p["t2"]),
        subparts=compose_parts(
            bind_conv(SPEED_TIME_DECELERATE_PARTS, conv),
            speed_time_decelerate,
            params,
            detail,
        ),
    )


def speed_time_svg(v: int, t1: int, t2: int) -> str:
    """Constant speed v from 0 to t1, then a straight line down to rest at t2.
    Only the three values the questions need are numbered on the axes."""
    corner = ScenePoint(t1, v, droplines=True)
    return render_scene(
        CartesianScene(
            x_min=0,
            x_max=t2 * 1.3,  # room for the axis name past the stop
            y_min=0,
            y_max=v * 1.25,
            items=(Polyline(((0, v), (t1, v), (t2, 0))), corner),
            x_ticks=(0, t1, t2),
            y_ticks=(0, v),
            x_label="time (s)",
            y_label="speed (m/s)",
        ),
        width=380,
        height=240,
    )


def _speed_time_decelerate_decel(p: dict, *, conv: Conventions) -> PartText:
    steps = [
        MemoLine(
            rf"\text{{deceleration}} = \frac{{{p['v']}}}{{{p['t2']} - {p['t1']}}}"
            rf" = {sympy.latex(p['decel'])}\ \text{{m/s}}^2",
            engine=1,
        )
    ]
    if not p["decel"].is_Integer:
        sf3 = f"{float(p['decel']):.3g}"
        steps.append(rf"\text{{or }} {conv.num_tex(sf3)} \text{{ to 3 sf}}")
    return PartText(
        f"Find the deceleration of the {p['vehicle']} between {p['t1']} and "
        f"{p['t2']} seconds, in m/s².",
        steps,
    )


def _speed_time_decelerate_distance(p: dict, *, conv: Conventions) -> PartText:
    v, t1, slow = p["v"], p["t1"], p["t2"] - p["t1"]
    return PartText(
        f"Calculate the total distance travelled in the {p['t2']} seconds, in metres.",
        [
            r"\text{distance} = \text{area under the graph}",
            MemoLine(
                rf"{t1} \times {v} = {p['cruise']} \quad \text{{(rectangle)}}",
                engine=1,
            ),
            rf"\tfrac{{1}}{{2}} \times {slow} \times {v} = {p['slowing']}"
            r" \quad \text{(triangle)}",
            MemoLine(
                rf"{p['cruise']} + {p['slowing']} = {p['distance']}\ \text{{m}}",
                engine=1,
            ),
        ],
    )


SPEED_TIME_DECELERATE_PARTS = (
    PartSpec("decel", _speed_time_decelerate_decel, default_marks=1),
    PartSpec("distance", _speed_time_decelerate_distance, default_marks=2),
)


@registers(lines_region_draw)
def template_lines_region_draw(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Draw y = mx and x + y = c on a grid from 0 to 8, then label the region
    three inequalities define (Cambridge 0580 2025 Specimen P4 8)."""
    return ProblemCard(
        instruction=(
            f"The grid shows ${conv.le.join(['0 ', ' x ', ' 8'])}$ and "
            f"${conv.le.join(['0 ', ' y ', ' 8'])}$."
        ),
        display_math="",
        worked_steps=[],
        graph_svg=lines_region_svg(params),
        subparts=compose_parts(
            bind_conv(LINES_REGION_DRAW_PARTS, conv), lines_region_draw, params, detail
        ),
    )


def _lrd_line(m: int) -> str:
    return "y = x" if m == 1 else f"y = {m}x"


def _lrd_inequalities(p: dict, conv: Conventions) -> list[str]:
    """R's three inequalities, in the source's order: the axis, y against mx,
    then x + y against c."""
    m, c = p["m"], p["c"]
    rhs = "x" if m == 1 else f"{m}x"
    if p["below"]:
        first, second = f"y {conv.ge} 0", f"y {conv.le} {rhs}"
    else:
        first, second = f"x {conv.ge} 0", f"y {conv.ge} {rhs}"
    third = f"x + y {conv.ge if p['beyond'] else conv.le} {c}"
    return [first, second, third]


def lines_region_svg(p: dict, *, lines: bool = False, region: bool = False) -> str:
    """The 8 by 8 grid; with ``lines`` it draws y = mx and x + y = c, with
    ``region`` it shades R and labels it at its centroid."""
    m, c = p["m"], p["c"]
    items: list = []
    if region:
        pts = p["corners"]
        items.append(Region(tuple((float(x), float(y)) for x, y in pts)))
        cx = float(sum(x for x, _ in pts)) / len(pts)
        cy = float(sum(y for _, y in pts)) / len(pts)
        items.append(Label(cx, cy - 0.15, "R", italic=True))
    if lines:
        top = min(8, 8 / m)
        items.append(Polyline(((0, 0), (top, m * top))))
        items.append(Polyline(((0, c), (c, 0))))
        items.append(Label(top, m * top + 0.25, _lrd_line(m), anchor="end"))
        # on the line a fifth of the way up from (c, 0), clear of the x-axis name
        items.append(
            Label(0.8 * c + 0.3, 0.2 * c + 0.3, f"x + y = {c}", anchor="start")
        )
    return render_scene(
        CartesianScene(
            x_min=0,
            x_max=8,
            y_min=0,
            y_max=8,
            items=tuple(items),
            x_ticks=tuple(range(9)),
            y_ticks=tuple(range(9)),
            equal_aspect=True,
        ),
        width=320,
        height=320,
    )


def _lines_region_draw_lines(p: dict, *, conv: Conventions) -> PartText:
    m, c = p["m"], p["c"]
    k, mk = p["through"]
    return PartText(
        f"On the grid, draw the lines ${_lrd_line(m)}$ and $x + y = {c}$.",
        [
            MemoLine(
                rf"{_lrd_line(m)} \text{{ ruled through }} {conv.pt(0, 0)}"
                rf" \text{{ and }} {conv.pt(k, mk)}",
                hand=1,
            ),
            MemoLine(
                rf"x + y = {c} \text{{ ruled through }} {conv.pt(0, c)}"
                rf" \text{{ and }} {conv.pt(c, 0)}",
                hand=2,
            ),
            r"\text{one mark of the two instead for a ruled line of gradient } -1"
            rf" \text{{ or through }} {conv.pt(0, c)} \text{{ or }} {conv.pt(c, 0)}",
        ],
        memo_svg=lines_region_svg(p, lines=True),
    )


def _lines_region_draw_region(p: dict, *, conv: Conventions) -> PartText:
    first, second, third = _lrd_inequalities(p, conv)
    m, c = p["m"], p["c"]
    if p["below"]:
        sides = rf"\text{{below }} {_lrd_line(m)} \text{{, above the }} x\text{{-axis}}"
    else:
        sides = (
            rf"\text{{above }} {_lrd_line(m)} \text{{, right of the }} y\text{{-axis}}"
        )
    away = "away from" if p["beyond"] else "towards"
    corners = ",\\ ".join(conv.pt(x, y) for x, y in p["corners"])
    return PartText(
        f"Label the region $R$ on the grid, where $R$ satisfies ${first}$, "
        f"${second}$ and ${third}$.",
        [
            rf"R: {sides} \text{{, and on the side of }} x + y = {c}"
            rf"\text{{ {away} the origin}}",
            rf"\text{{corners on the grid: }} {corners}",
            MemoLine(r"R \text{ labelled in that region}", hand=1),
        ],
        memo_svg=lines_region_svg(p, lines=True, region=True),
    )


LINES_REGION_DRAW_PARTS = (
    PartSpec("lines", _lines_region_draw_lines, default_marks=3),
    PartSpec("region", _lines_region_draw_region, default_marks=1),
)
