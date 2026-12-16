"""
Trigonometry templates: trig-graph properties, the R-form skills, special angles
and CAST ratios, trig equations and simplification, and the given-ratio,
graph-analysis and 3D-tower compounds (with the tower's wireframe scene).
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

import sympy

from content.problems.ap_trig_general_solution import ap_trig_general_solution
from content.problems.building_worker import building_worker
from content.problems.compound_angle_collapse import compound_angle_collapse
from content.problems.cubes_identity_proof import cubes_identity_proof
from content.problems.cuboid_spheres_left import cuboid_spheres_left
from content.problems.double_angle_extreme import double_angle_extreme
from content.problems.double_angle_extreme import model as dae_model
from content.problems.double_angle_in_p import double_angle_in_p
from content.problems.double_angle_in_p import model as dip_model
from content.problems.double_angle_tan_graph import DOMAIN as DAT_DOMAIN
from content.problems.double_angle_tan_graph import HALVES as DAT_HALVES
from content.problems.double_angle_tan_graph import double_angle_tan_graph, tan_zeros
from content.problems.exp_trig_quadratic import exp_trig_quadratic
from content.problems.flagpole_sine_rule_show import flagpole_sine_rule_show
from content.problems.map_bearing_back import map_bearing_back
from content.problems.mast_area_angle import mast_area_angle
from content.problems.prism_equilateral_surface import prism_equilateral_surface
from content.problems.puppet_stage import puppet_stage
from content.problems.quadrilateral_two_triangles import quadrilateral_two_triangles
from content.problems.quotient_identity import quotient_identity
from content.problems.ratio_double_reduction import model as rdr_model
from content.problems.ratio_double_reduction import ratio_double_reduction
from content.problems.reduce_sqrt_real import reduce_sqrt_real
from content.problems.reduce_to_compound_ratio import reduce_to_compound_ratio
from content.problems.rform_skills import (
    rform_find_phi,
    rform_find_R,
    rform_match_coefficients,
    rform_solve,
)
from content.problems.root_trig_quadratic import root_trig_quadratic
from content.problems.sine_and_shifted_cosine import model as ssc_model
from content.problems.sine_and_shifted_cosine import sine_and_shifted_cosine
from content.problems.sine_compound_equation import sine_compound_equation
from content.problems.sine_rule_proof import sine_rule_proof
from content.problems.sinusoid_and_tan import model as sin_tan_model
from content.problems.sinusoid_and_tan import sinusoid_and_tan
from content.problems.tan_and_double_angle import HALVES as TAD_HALVES
from content.problems.tan_and_double_angle import model as tad_model
from content.problems.tan_and_double_angle import tan_and_double_angle
from content.problems.tan_given_in_k import DENOMINATORS as TGK_DENOMINATORS
from content.problems.tan_given_in_k import tan_given_in_k
from content.problems.terminal_arm_compound import model as tac_model
from content.problems.terminal_arm_compound import terminal_arm_compound
from content.problems.triangle_area_sine import triangle_area_sine
from content.problems.trig import trig_cast_ratios, trig_equation, trig_special_angles
from content.problems.trig_3d_tower import problem as trig_3d_tower
from content.problems.trig_given_ratio import trig_given_ratio
from content.problems.trig_graph_analysis import model as graph_analysis_model
from content.problems.trig_graph_analysis import trig_graph_analysis
from content.problems.trig_graph_properties import (
    amplitude_model,
    decreasing_model,
    range_model,
    solve_model,
    trig_graph_amplitude,
    trig_graph_decreasing,
    trig_graph_range,
    trig_graph_solve,
)
from content.problems.trig_half_angle_show import trig_half_angle_show
from content.problems.trig_simplify import trig_simplify_product, trig_simplify_reduce
from content.problems.trig_sum_to_product import trig_sum_to_product
from content.problems.triple_angle_quotient import triple_angle_quotient
from content.steps.trig_ratios import C2 as _TAQ_C2
from content.steps.trig_ratios import S2 as _TAQ_S2
from content.steps.trig_ratios import C as _TAQ_C
from content.steps.trig_ratios import S as RSR_S
from content.steps.trig_ratios import S as _TAQ_S
from content.steps.trig_ratios import X as _SCE_X
from content.steps.trig_ratios import reduce_quarter
from content.steps.trig_ratios import ref_angle as rtq_ref_angle
from render.cartesian import CartesianScene, Label, Polyline, render_scene
from render.cartesian import Point as CartPoint
from render.geometry import (
    Angle,
    GeometryFigure,
    Point,
    Segment,
    render_figure,
)
from render.graph import render_trig_graph
from render.scene3d import Face, Guide, Point3D, Scene3D, View
from render.scene3d import render_scene3d as _render_scene3d
from worksheets.cards import MemoLine, ProblemCard, Ticked
from worksheets.conventions import CAMBRIDGE, NSC, Conventions
from worksheets.registration import registers
from worksheets.templates._compound import (
    PartSpec,
    PartText,
    bind_conv,
    compose_parts,
)
from worksheets.templates._format import _calc_long, _calc_value, _dec_exact

_CUP = r"\ \cup\ "  # between the intervals of a union


class TermCutError(ValueError):
    """A memo line a problem module builds has no place to cut a term where its
    ticks are to sit: the separator is missing, or the term would be empty."""


_Cut = tuple[str | re.Pattern | None, int, int]


def _cut_ticked(text: str, *cuts: _Cut) -> MemoLine:
    """``text`` (a line a problem module builds) with ticks on its terms: each
    ``(sep, engine, hand)`` ends a term just before the last ``sep`` (a literal,
    or a pattern) in what is left of the line, ``None`` at its end, and puts the
    ticks there. What follows the last term carries no ticks."""
    parts: list = []
    rest = text
    for sep, engine, hand in cuts:
        if sep is None:
            cut = len(rest)
        elif isinstance(sep, re.Pattern):
            found = list(sep.finditer(rest))
            cut = found[-1].start() if found else -1
        else:
            cut = rest.rfind(sep)
        if cut <= 0:
            raise TermCutError(f"no term before {sep!r} in {rest!r} (of {text!r})")
        parts.append(Ticked(rest[:cut], engine=engine, hand=hand))
        rest = rest[cut:]
    return MemoLine.of(*parts, rest)


def _ticked(lines, ticks: dict[int, tuple]) -> list:
    """``lines`` as a list, the ones ``ticks`` indexes (negative counts from the
    end) wrapped as ``MemoLine``s: for memo lines a problem module builds, whose
    count is fixed at those indices. A value is ``(engine, hand)`` for ticks at
    the end of the line, or a tuple of ``_cut_ticked`` cuts for ticks on its
    terms."""
    out = list(lines)
    for i, spec in ticks.items():
        if isinstance(spec[0], tuple):
            out[i] = _cut_ticked(out[i], *spec)
        else:
            engine, hand = spec
            out[i] = MemoLine(out[i], engine=engine, hand=hand)
    return out


def _each(
    parts,
    sep: str,
    *,
    engine: int = 0,
    hand: int = 0,
    before: str = "",
    after: str = "",
) -> MemoLine:
    """``before``, ``parts`` joined by ``sep``, then ``after``: a tick on each
    part (an answer each) when there is one part per tick, all of one kind;
    otherwise the ticks at the end of the line, as no part earns them alone."""
    parts = list(parts)
    if len(parts) != engine + hand or (engine and hand):
        return MemoLine(before + sep.join(parts) + after, engine=engine, hand=hand)
    each = {"engine": 1} if engine else {"hand": 1}
    pieces: list = [before]
    for i, part in enumerate(parts):
        pieces += [sep] if i else []
        pieces.append(Ticked(part, **each))
    return MemoLine.of(*pieces, after)


@registers(trig_graph_amplitude)
def template_trig_graph_amplitude(
    params: dict, *, conv: Conventions = NSC, **_
) -> ProblemCard:
    res = amplitude_model(params).results()
    a, b = res["answer_a"], res["answer_b"]
    svg = render_trig_graph(params["graph"])
    return ProblemCard(
        instruction="From the graph, state the values of a and b.",
        display_math=r"f(x) = a\sin(nx),\quad g(x) = b\cos(nx)",
        worked_steps=[rf"a = {a}", rf"b = {b}"],
        graph_svg=svg,
    )


@registers(trig_graph_range)
def template_trig_graph_range(
    params: dict, *, conv: Conventions = NSC, **_
) -> ProblemCard:
    fn, a, n, q = params["fn"], params["a"], params["n"], params["q"]
    expr, inner = params["expr_latex"], params["inner_latex"]
    theta = params["theta"]
    res = range_model(params).results()
    mn, mx = int(res["answer_min"]), int(res["answer_max"])
    period_deg = 360 // n
    graph = {
        "curves": [
            {
                "id": "f",
                "func": fn,
                "amplitude": a,
                "period_deg": period_deg,
                "phase_shift_deg": theta,
                "offset": q,
            }
        ],
        "x_domain_deg": [0, period_deg],
    }
    svg = render_trig_graph(graph, range_band=(mn, mx))
    steps = [rf"-1 \leq {inner} \leq 1"]
    if a > 1:
        steps.append(rf"-{a} \leq {a}{inner} \leq {a}")
    if q != 0:
        steps.append(rf"{mn} \leq {expr} \leq {mx}")
    steps.append(rf"\text{{range}} = [{mn};\; {mx}]")
    return ProblemCard(
        instruction="State the range of $f$.",
        display_math=rf"f(x) = {expr}",
        worked_steps=steps,
        graph_svg=svg,
    )


@registers(trig_graph_decreasing)
def template_trig_graph_decreasing(
    params: dict, *, conv: Conventions = NSC, **_
) -> ProblemCard:
    fn, a, n, q = params["fn"], params["a"], params["n"], params["q"]
    expr = params["expr_latex"]
    dl, du = params["domain_lower"], params["domain_upper"]
    res = decreasing_model(params).results()
    lo, hi = int(res["answer_lower"]), int(res["answer_upper"])
    period_deg = 360 // n
    graph = {
        "curves": [
            {
                "id": "f",
                "func": fn,
                "amplitude": a,
                "period_deg": period_deg,
                "offset": q,
            }
        ],
        "x_domain_deg": [dl, du],
    }
    # no band over (lo, hi): shading the interval on the question's graph is the answer
    svg = render_trig_graph(graph)
    steps = [
        (
            rf"f \text{{ is maximum at }} x={lo}^\circ "
            rf"\text{{ and minimum at }} x={hi}^\circ"
        ),
        rf"a = {a} > 0"
        + (rf",\; q = {q}" if q != 0 else "")
        + r"\text{ do not change the decreasing interval}",
        rf"f \text{{ is strictly decreasing on }} ({lo}^\circ,\; {hi}^\circ)",
    ]
    return ProblemCard(
        instruction=(
            f"For x ∈ [{dl}°, {du}°], state the interval on which f is "
            f"strictly decreasing."
        ),
        display_math=rf"f(x) = {expr}",
        worked_steps=steps,
        graph_svg=svg,
    )


@registers(trig_graph_solve)
def template_trig_graph_solve(
    params: dict, *, conv: Conventions = NSC, **_
) -> ProblemCard:
    a, b, n, k = params["a"], params["b"], params["n"], params["k"]
    res = solve_model(params).results()
    x1, x2 = res["answer_x1"], res["answer_x2"]
    period = params["period"]
    R_latex = sympy.latex(res["R"])
    phi, alpha = res["phi"], res["alpha"]
    np = "" if n == 1 else str(n)  # prefix for nx in the argument
    a_str = "" if a == 1 else str(a)
    b_str = "" if b == 1 else str(b)
    svg = render_trig_graph(params["graph"])
    steps = [
        (
            rf"R^2 = {a_str if a_str else 1}^2 + {b_str if b_str else 1}^2 "
            rf"= {a**2} + {b**2} = {a**2 + b**2} "
            rf"\;\Rightarrow\; R = {R_latex}"
        ),
        (
            rf"\tan\varphi = \tfrac{{{b}}}{{{a}}} "
            rf"\;\Rightarrow\; \varphi \approx {phi:.1f}^\circ"
        ),
        rf"{R_latex}\sin({np}x - {phi:.1f}^\circ) = {k}",
        (
            rf"\sin({np}x - {phi:.1f}^\circ) = \tfrac{{{k}}}{{{R_latex}}} "
            rf"\;\Rightarrow\; {np}x - {phi:.1f}^\circ \approx {alpha:.1f}^\circ"
            rf"\text{{ or }}{180 - alpha:.1f}^\circ"
        ),
    ]
    if n > 1:
        nx1, nx2 = round(x1 * n, 1), round(x2 * n, 1)
        steps.append(
            rf"{np}x \approx {nx1:.1f}^\circ\quad\text{{or}}\quad "
            rf"{np}x \approx {nx2:.1f}^\circ"
        )
    steps.append(
        rf"x \approx {x1:.1f}^\circ\quad\text{{or}}\quad x \approx {x2:.1f}^\circ"
    )
    return ProblemCard(
        instruction=f"Solve for x ∈ [0°, {period}°]:",
        display_math=rf"{a_str}\sin({np}x) - {b_str}\cos({np}x) = {k}"
        if n > 1
        else rf"{a_str}\sin x - {b_str}\cos x = {k}",
        worked_steps=steps,
        graph_svg=svg,
    )


def _ab_display(a: int, b: int) -> str:
    """LaTeX for a·sin x − b·cos x with coefficient-1 suppressed."""
    a_str = "" if a == 1 else str(a)
    b_str = "" if b == 1 else str(b)
    return rf"{a_str}\sin x - {b_str}\cos x"


@registers(rform_match_coefficients)
def template_rform_match_coefficients(
    params: dict, *, conv: Conventions = NSC, **_
) -> ProblemCard:
    a, b = params["a"], params["b"]
    return ProblemCard(
        instruction=(
            r"Using $\sin(A-B) = \sin A\cos B - \cos A\sin B$, "
            r"expand $R\sin(x-\varphi)$ and match coefficients. "
            r"Fill in: $R\cos\varphi = \square$ and "
            r"$R\sin\varphi = \square$"
        ),
        display_math=_ab_display(a, b),
        worked_steps=[
            r"R\sin(x-\varphi) = R\cos\varphi\cdot\sin x - R\sin\varphi\cdot\cos x",
            rf"R\cos\varphi = {a},\quad R\sin\varphi = {b}",
        ],
    )


@registers(rform_find_R)
def template_rform_find_R(params: dict, *, conv: Conventions = NSC, **_) -> ProblemCard:
    a, b = params["a"], params["b"]
    R_latex = sympy.latex(sympy.sqrt(a**2 + b**2))
    return ProblemCard(
        instruction=r"Square both equations and add them to find $R$:",
        display_math=rf"R\cos\varphi = {a},\quad R\sin\varphi = {b}",
        worked_steps=[
            rf"(R\cos\varphi)^2 + (R\sin\varphi)^2 = {a}^2 + {b}^2",
            rf"R^2(\cos^2\varphi + \sin^2\varphi) = {a**2 + b**2}",
            rf"R^2 = {a**2 + b**2} \;\Rightarrow\; R = {R_latex}",
        ],
    )


@registers(rform_find_phi)
def template_rform_find_phi(
    params: dict, *, conv: Conventions = NSC, **_
) -> ProblemCard:
    a, b = params["a"], params["b"]
    phi = math.degrees(math.atan2(b, a))
    return ProblemCard(
        instruction=r"Divide the second equation by the first to find $\varphi$:",
        display_math=rf"R\cos\varphi = {a},\quad R\sin\varphi = {b}",
        worked_steps=[
            (
                rf"\frac{{R\sin\varphi}}{{R\cos\varphi}} = \frac{{{b}}}{{{a}}} "
                rf"\;\Rightarrow\; \tan\varphi = \frac{{{b}}}{{{a}}}"
            ),
            rf"\varphi = \arctan\frac{{{b}}}{{{a}}} \approx {phi:.1f}^\circ",
        ],
    )


@registers(rform_solve)
def template_rform_solve(params: dict, *, conv: Conventions = NSC, **_) -> ProblemCard:
    phi = params["phi_deg"]
    k = params["k"]
    x1, x2 = params["answer_x1"], params["answer_x2"]
    R_latex = sympy.latex(params["R_sym"])
    R_val = float(params["R_sym"])
    alpha = math.degrees(math.asin(k / R_val))
    return ProblemCard(
        instruction=r"Solve for $x \in [0°, 360°]$:",
        display_math=rf"{R_latex}\sin(x - {phi:.1f}^\circ) = {k}",
        worked_steps=[
            rf"\sin(x - {phi:.1f}^\circ) = \tfrac{{{k}}}{{{R_latex}}}",
            (
                rf"x - {phi:.1f}^\circ \approx {alpha:.1f}^\circ"
                rf"\text{{ or }}{180 - alpha:.1f}^\circ"
            ),
            rf"x \approx {x1:.1f}^\circ\quad\text{{or}}\quad x \approx {x2:.1f}^\circ",
        ],
    )


@registers(trig_given_ratio)
def template_trig_given_ratio(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for P2 Q5.1. One given ratio (cos θ) plus the
    quadrant drives three sub-parts: sin²θ (5.1.1), a reduction-formula ratio (5.1.2)
    and a compound-angle value (5.1.3). Engine-graded auto 1+1+1 = the canonical 3
    (the final value of each); the Pythagoras/quadrant/expansion lines are hand-marked.
    No diagram."""
    v = _given_ratio_values(params)
    return ProblemCard(
        instruction=(
            rf"Given: $\cos\theta = {sympy.latex(v.cos_t)}$ where ${v.range_latex}$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(GIVEN_RATIO_PARTS, trig_given_ratio, v, detail),
    )


@dataclass(frozen=True)
class _GivenRatioValues:
    """The values the given-ratio stem shares with its parts."""

    adj: int  # the reference triangle's sides
    opp: int
    hyp: int
    quadrant: int
    range_latex: str  # θ's interval, as printed in the stem
    cos_t: sympy.Rational
    sin_t: sympy.Rational
    sin2: sympy.Rational  # the 5.1.1 answer
    reduction_latex: str  # the 5.1.2 expression
    reduction_mid_latex: str  # its reduced form
    reduction: sympy.Rational  # the 5.1.2 answer
    compound_latex: str  # the 5.1.3 expression
    compound_expand_latex: str  # its expansion
    compound: sympy.Expr  # the 5.1.3 answer


def _given_ratio_values(params: dict) -> _GivenRatioValues:
    return _GivenRatioValues(
        adj=params["adj"],
        opp=params["opp"],
        hyp=params["hyp"],
        quadrant=params["quadrant"],
        range_latex=params["range_latex"],
        cos_t=params["cos_t"],
        sin_t=params["sin_t"],
        sin2=params["answer_sin2"],
        reduction_latex=params["reduction_latex"],
        reduction_mid_latex=params["reduction_mid_latex"],
        reduction=params["answer_reduction"],
        compound_latex=params["compound_latex"],
        compound_expand_latex=params["compound_expand_latex"],
        compound=params["answer_compound"],
    )


def _given_ratio_sin2(v: _GivenRatioValues) -> PartText:
    return PartText(
        r"Determine, without using a calculator, the value of $\sin^2\theta$.",
        [
            # Pythagoras and the ratio in its quadrant, by hand
            MemoLine.of(
                Ticked(rf"y^2 = {v.hyp}^2 - {v.adj}^2 = {v.opp**2}", hand=1),
                Ticked(rf"\ \Rightarrow\ \sin\theta = {sympy.latex(v.sin_t)}", hand=1),
                rf"\ (\text{{quadrant }} {v.quadrant})",
            ),
            MemoLine(rf"\sin^2\theta = {sympy.latex(v.sin2)}", engine=1),
        ],
    )


def _given_ratio_reduction(v: _GivenRatioValues) -> PartText:
    red_l = v.reduction_latex
    return PartText(
        rf"Determine the value of ${red_l}$.",
        # one line: the reduction by hand, the value by the engine
        [
            MemoLine.of(
                Ticked(rf"{red_l} = {v.reduction_mid_latex}", hand=1),
                Ticked(rf" = {sympy.latex(v.reduction)}", engine=1),
            )
        ],
    )


def _given_ratio_compound(v: _GivenRatioValues) -> PartText:
    comp_l = v.compound_latex
    return PartText(
        rf"Determine the value of ${comp_l}$.",
        [
            # the expansion, the reduced ratios and the special values, by hand
            MemoLine(rf"{comp_l} = {v.compound_expand_latex}", hand=3),
            MemoLine(rf"= {sympy.latex(v.compound)}", engine=1),
        ],
    )


GIVEN_RATIO_PARTS = (
    PartSpec("sin2", _given_ratio_sin2, default_marks=3),
    PartSpec("reduction", _given_ratio_reduction, default_marks=2),
    PartSpec("compound", _given_ratio_compound, default_marks=4),
)


@registers(trig_graph_analysis)
def template_trig_graph_analysis(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for P2 Q7. Two curves f = a·cos x + q and
    g = sin(bx) on [−180°;180°] drive six read-off-the-equation sub-parts (range,
    period, increasing interval, two sign-inequality sets, a right shift). Every part
    is engine-graded — auto 1+1+1+2+3+2 = the canonical 10, no hand-marked method.
    Both curves are drawn for orientation; every answer still follows from the
    equations."""
    v = _trig_graph_values(params)
    a, q, b = v.a, v.q, v.b
    graph = {
        "curves": [
            {
                "id": "f",
                "func": "cos",
                "amplitude": a,
                "period_deg": 360,
                "phase_shift_deg": 0,
                "offset": q,
            },
            {
                "id": "g",
                "func": "sin",
                "amplitude": 1,
                "period_deg": 360 // b,
                "phase_shift_deg": 0,
                "offset": 0,
            },
        ],
        "x_domain_deg": [-180, 180],
    }
    svg = render_trig_graph(graph, width=500, height=250)

    return ProblemCard(
        instruction=(
            rf"The graphs of $f(x) = {v.f_latex}$ and "
            rf"$g(x) = {v.g_latex}$ are drawn for "
            r"$x \in [-180^\circ;\ 180^\circ]$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(TRIG_GRAPH_PARTS, conv), trig_graph_analysis, v, detail
        ),
        graph_svg=svg,
    )


@dataclass(frozen=True)
class _TrigGraphValues:
    """The values the trig-graph stem shares with its parts."""

    a: int  # f(x) = a·cos x + q
    q: int
    b: int  # g(x) = sin(bx)
    bx: str  # g's argument as printed, "x" / "bx"
    period: int  # g's period, 360°/b
    level: sympy.Rational  # f ≤ 0 ⇔ cos x against this level, −q/a
    shift: int  # h is g shifted this many degrees to the right
    f_latex: str
    g_latex: str
    range_latex: str  # the part answers, as printed
    incr_latex: str
    prod_latex: str
    fneg_latex: str
    shift_latex: str


def _trig_graph_values(params: dict) -> _TrigGraphValues:
    b = params["b"]
    res = graph_analysis_model(params).results()
    return _TrigGraphValues(
        a=params["a"],
        q=params["q"],
        b=b,
        bx="x" if b == 1 else f"{b}x",
        period=int(res["answer_period"]),
        level=res["level"],
        shift=params["shift_deg"],
        f_latex=params["f_latex"],
        g_latex=params["g_latex"],
        range_latex=params["range_latex"],
        incr_latex=params["incr_latex"],
        prod_latex=params["prod_latex"],
        fneg_latex=params["fneg_latex"],
        shift_latex=params["shift_latex"],
    )


def _trig_graph_range(v: _TrigGraphValues, *, conv: Conventions) -> PartText:
    return PartText(
        r"Write down the range of $f$.",
        [MemoLine(rf"y \in {v.range_latex}", engine=1)],
    )


def _trig_graph_period(v: _TrigGraphValues, *, conv: Conventions) -> PartText:
    b = v.b
    return PartText(
        r"Write down the period of $g$.",
        [
            MemoLine(
                rf"\text{{period}} = \frac{{360^\circ}}{{{b}}} = {v.period}^\circ",
                engine=1,
            )
        ],
    )


def _trig_graph_increasing(v: _TrigGraphValues, *, conv: Conventions) -> PartText:
    a = v.a
    # f′ = −a sin x; dividing by −a flips the inequality when −a < 0 (a > 0)
    incr_rel = "<" if a > 0 else ">"
    return PartText(
        r"For which values of $x$ is $f$ increasing?",
        [
            MemoLine(
                rf"f'(x) = {-a}\sin x > 0 \Rightarrow \sin x {incr_rel} 0 "
                rf"\Rightarrow x \in {v.incr_latex}",
                engine=1,
            )
        ],
    )


def _trig_graph_prod_negative(v: _TrigGraphValues, *, conv: Conventions) -> PartText:
    a, b, bx = v.a, v.b, v.bx
    # g·f′ = −a·sin(bx)·sin x < 0; dividing by −a flips it when a > 0
    prod_rel = ">" if a > 0 else "<"
    prod_lhs = r"\sin^2 x" if b == 1 else rf"\sin {bx}\,\sin x"
    return PartText(
        r"Determine the values of $x$ for which $g(x)\cdot f'(x) < 0$.",
        [
            rf"g\cdot f' = {-a}\,{prod_lhs} < 0 \Rightarrow {prod_lhs} "
            rf"{prod_rel} 0",
            # an interval each
            _each(v.prod_latex.split(_CUP), _CUP, before=r"x \in ", engine=2),
        ],
    )


def _trig_graph_f_le_0(v: _TrigGraphValues, *, conv: Conventions) -> PartText:
    a = v.a
    c_l = sympy.latex(v.level)
    # a·cos x ≤ −q; dividing by a flips it when a < 0
    cos_rel = conv.le if a > 0 else conv.ge
    return PartText(
        rf"Determine the values of $x$ for which $f(x) {conv.le} 0$.",
        [
            rf"{v.f_latex} {conv.le} 0 \Rightarrow \cos x {cos_rel} {c_l}",
            MemoLine(rf"x \in {v.fneg_latex}", engine=3),
        ],
    )


def _trig_graph_shift(v: _TrigGraphValues, *, conv: Conventions) -> PartText:
    s, b, bx = v.shift, v.b, v.bx
    shift_in = rf"\sin(x - {s}^\circ)" if b == 1 else rf"\sin({b}(x - {s}^\circ))"
    shift_mid = "" if b == 1 else rf" = \sin({bx} - {b * s}^\circ)"
    return PartText(
        rf"The graph of $g$ is shifted ${s}^\circ$ to the right to obtain $h$. "
        r"Determine the equation of $h$ in its simplest form.",
        [  # the translation, then the co-ratio
            MemoLine.of(
                Ticked(rf"h(x) = {shift_in}{shift_mid}", engine=1),
                Ticked(rf" = {v.shift_latex}", engine=1),
            )
        ],
    )


# P2 Q7 numbers its parts 1, 2, 3, 4.1, 4.2, 5, so each states its suffix
TRIG_GRAPH_PARTS = (
    PartSpec(
        "range",
        _trig_graph_range,
        default_marks=1,
        suffix="1",
    ),
    PartSpec(
        "period",
        _trig_graph_period,
        default_marks=1,
        suffix="2",
    ),
    PartSpec(
        "increasing",
        _trig_graph_increasing,
        default_marks=1,
        suffix="3",
    ),
    PartSpec(
        "prod_negative",
        _trig_graph_prod_negative,
        default_marks=2,
        suffix="4.1",
    ),
    PartSpec(
        "f_le_0",
        _trig_graph_f_le_0,
        default_marks=3,
        suffix="4.2",
    ),
    PartSpec(
        "shift",
        _trig_graph_shift,
        default_marks=2,
        suffix="5",
    ),
)


def _sinusoid_tan_graph(v: _SinTanValues, *, with_g: bool) -> str:
    curves = [
        {
            "id": "f",
            "func": v.fn,
            "amplitude": v.a,
            "period_deg": 360,
            "phase_shift_deg": -v.p,
            "offset": 0,
        }
    ]
    if with_g:
        curves.append(
            {
                "id": "g",
                "func": "tan",
                "amplitude": v.k,
                "period_deg": 360,  # tan of the same angle: asymptotes at ±90°
                "asymptotes": True,
            }
        )
    graph = {"curves": curves, "x_domain_deg": [-180, 180]}
    return render_trig_graph(graph, width=500, height=250)


@registers(sinusoid_and_tan)
def template_sinusoid_and_tan(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for the 2026 May/June P2 Q7: f = a·sin(x − p)
    (or cos) is drawn; the student sketches g = k·tan x on the same axes, then
    reads values, a solution count and a shifted tan's asymptotes off the pair.
    The stem draws f alone; 3's memo draws both (the answer to the sketch)."""
    v = _sinusoid_tan_values(params)
    return ProblemCard(
        instruction=(
            rf"In the diagram, $f(x) = {v.f_latex}$ is drawn for "
            r"$x \in [-180^\circ;\ 180^\circ]$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(SINUSOID_TAN_PARTS, sinusoid_and_tan, v, detail),
        graph_svg=_sinusoid_tan_graph(v, with_g=False),
    )


@dataclass(frozen=True)
class _SinTanValues:
    """The values the sinusoid-and-tan stem shares with its parts."""

    fn: str  # "sin" | "cos"
    a: int  # f(x) = a·fn(x − p)
    p: int
    k: int  # g(x) = k·tan x
    x0: int  # where 4 evaluates g − f
    rel: str  # "ge" | "le": 2 asks f′(x) ≥ 0 or ≤ 0
    shift: int  # h is g moved this many degrees right (left when negative)
    f_latex: str
    g_latex: str
    deriv_intervals: list
    turning_points: list
    roots: list
    g_x0: sympy.Expr
    f_x0: sympy.Expr
    diff: sympy.Expr
    count: int
    asym: tuple[int, int]


def _sinusoid_tan_values(params: dict) -> _SinTanValues:
    res = sin_tan_model(params).results()
    return _SinTanValues(
        fn=params["fn"],
        a=params["a"],
        p=params["p"],
        k=params["k"],
        x0=params["x0"],
        rel=params["rel"],
        shift=params["shift"],
        f_latex=params["f_latex"],
        g_latex=params["g_latex"],
        deriv_intervals=res["deriv_intervals"],
        turning_points=res["turning_points"],
        roots=res["roots"],
        g_x0=res["g_x0"],
        f_x0=res["f_x0"],
        diff=res["answer_diff"],
        count=int(res["answer_count"]),
        asym=(int(res["answer_asym_1"]), int(res["answer_asym_2"])),
    )


_DOMAIN = r"x \in [-180^\circ;\ 180^\circ]"


def _st_amplitude(v: _SinTanValues) -> PartText:
    steps = [rf"\text{{amplitude}} = |{v.a}| = {abs(v.a)}"] if v.a < 0 else []
    return PartText(
        "Write down the amplitude of $f$.",
        steps + [MemoLine(rf"\text{{amplitude}} = {abs(v.a)}", engine=1)],
    )


def _st_deriv(v: _SinTanValues) -> PartText:
    rel = r"\geq" if v.rel == "ge" else r"\leq"
    trend = "increasing" if v.rel == "ge" else "decreasing"
    turns = r",\quad ".join(
        rf"\text{{{'max' if y > 0 else 'min'} at }} x = {x}^\circ"
        for x, y in v.turning_points
    )
    answer = [rf"[{lo}^\circ;\ {hi}^\circ]" for lo, hi in v.deriv_intervals]
    return PartText(
        rf"Determine the values of $x$, in the interval ${_DOMAIN}$, for which "
        rf"$f'(x) {rel} 0$.",
        [
            rf"f'(x) {rel} 0 \iff f \text{{ is {trend} (or stationary)}}",
            turns,
            _each(answer, _CUP, before=r"x \in ", engine=2),  # an interval each
        ],
    )


def _st_sketch(v: _SinTanValues) -> PartText:
    return PartText(
        rf"On the same set of axes, draw the graph of $g(x) = {v.g_latex}$ for "
        rf"${_DOMAIN}$.",
        # the sketch, by hand: asymptotes, intercepts, shape
        [
            MemoLine(
                r"\text{asymptotes } x = -90^\circ \text{ and } x = 90^\circ", hand=1
            ),
            MemoLine(
                r"x\text{-intercepts } {-180^\circ},\ 0^\circ,\ 180^\circ", hand=1
            ),
            MemoLine(
                rf"\text{{through }} (45^\circ;\ {v.k}) "
                rf"\text{{ and }} (-45^\circ;\ {-v.k})",
                hand=1,
            ),
        ],
        memo_svg=_sinusoid_tan_graph(v, with_g=True),
    )


def _st_diff(v: _SinTanValues) -> PartText:
    x0 = v.x0
    angle = x0 - v.p
    sign = "-" if v.p > 0 else "+"
    a_fn = rf"{_coef_tex(v.a)}\{v.fn}"
    return PartText(
        rf"Write down the value of $g({x0}^\circ) - f({x0}^\circ)$.",
        [
            rf"g({x0}^\circ) = {_coef_tex(v.k)}\tan({x0}^\circ) "
            rf"= {sympy.latex(v.g_x0)}",
            rf"f({x0}^\circ) = {a_fn}({x0}^\circ {sign} {abs(v.p)}^\circ) "
            rf"= {a_fn}({angle}^\circ) = {sympy.latex(v.f_x0)}",
            MemoLine(
                rf"g({x0}^\circ) - f({x0}^\circ) = {sympy.latex(v.diff)}", engine=1
            ),
        ],
    )


def _st_count(v: _SinTanValues) -> PartText:
    near = r",\ ".join(f"{round(r)}^\\circ" for r in v.roots)
    return PartText(
        r"How many solutions does the equation $g(x) - f(x) = 0$ have in the "
        rf"interval ${_DOMAIN}$?",
        [
            r"g(x) = f(x) \text{ where the two graphs cross}",
            rf"\text{{they cross near }} x \approx {near}",
            MemoLine(rf"{v.count} \text{{ solutions}}", engine=1),
        ],
    )


def _st_asymptotes(v: _SinTanValues) -> PartText:
    s = v.shift
    way = "right" if s > 0 else "left"
    lo, hi = v.asym
    moved = rf"x = -90^\circ {'+' if s > 0 else '-'} {abs(s)}^\circ \text{{ and }} "
    moved += rf"x = 90^\circ {'+' if s > 0 else '-'} {abs(s)}^\circ"
    steps = [r"g \text{ has asymptotes } x = -90^\circ + k \cdot 180^\circ", moved]
    if (lo, hi) != (-90 + s, 90 + s):
        steps.append(
            r"\text{one lies outside the interval: add or subtract } 180^\circ"
        )
    steps.append(
        MemoLine.of(  # an asymptote each
            Ticked(rf"x = {lo}^\circ", engine=1),
            r" \quad \text{and} \quad ",
            Ticked(rf"x = {hi}^\circ", engine=1),
        )
    )
    return PartText(
        rf"Graph $h$ is obtained when $g$ is translated ${abs(s)}^\circ$ to the "
        rf"{way}. Write down the equations of the asymptotes of $h$ in the interval "
        rf"${_DOMAIN}$.",
        steps,
    )


def _coef_tex(c: int) -> str:
    return {1: "", -1: "-"}.get(c, str(c))


SINUSOID_TAN_PARTS = (
    PartSpec("amplitude", _st_amplitude, default_marks=1),
    PartSpec("deriv", _st_deriv, default_marks=2),
    PartSpec("sketch", _st_sketch, default_marks=3),
    PartSpec("diff", _st_diff, default_marks=1),
    PartSpec("count", _st_count, default_marks=1),
    PartSpec("asymptotes", _st_asymptotes, default_marks=2),
)


# ── a sine and a shifted cosine on [0°; 180°] (2023 Nov P2 Q6) ─────────────────

_WINDOW = r"x \in [0^\circ;\ 180^\circ]"


def _deg(x) -> str:
    return rf"{sympy.latex(x)}^\circ"


def _degs(xs) -> str:
    return r",\ ".join(_deg(x) for x in xs)


def _ssc_f(p: dict, var: str = "x", a=None) -> str:
    a = p["a"] if a is None else a
    return rf"{_coef_tex(a)}\sin {p['b']}{var}"


def _plus_angle(var: str, t) -> str:
    """``var + t°`` (or − |t|°), t ≠ 0."""
    return rf"{var} {'+' if t > 0 else '-'} {abs(t)}^\circ"


def _ssc_g(p: dict) -> str:
    return rf"{_coef_tex(p['c'])}\cos({_plus_angle('x', p['theta'])})"


def _ivs_parts(ivs, open_: bool) -> list[str]:
    lb, rb = ("(", ")") if open_ else ("[", "]")
    return [rf"{lb}{_deg(lo)};\ {_deg(hi)}{rb}" for lo, hi in ivs]


def _ssc_graph(p: dict) -> str:
    xa, ya = p["point_a"]
    graph = {
        "curves": [
            {
                "id": "f",
                "func": "sin",
                "amplitude": p["a"],
                "period_deg": 360 // p["b"],
            },
            {
                "id": "g",
                "func": "cos",
                "amplitude": p["c"],
                "period_deg": 360,
                "phase_shift_deg": p["theta"],
            },
        ],
        "x_domain_deg": [0, 180],
        "points": [{"x": xa, "y": ya, "label": "A"}],
    }
    return render_trig_graph(graph, width=500, height=250)


@registers(sine_and_shifted_cosine)
def template_sine_and_shifted_cosine(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2023 Nov P2 Q6: f = a·sin(bx) and
    g = c·cos(x + θ) drawn on [0°; 180°], A marked on f where f = −e. 10 of the 12
    marks are engine-graded; 2's evaluation and 4's equation are hand-marked."""
    xa, ya = params["point_a"]
    return ProblemCard(
        instruction=(
            rf"The graphs of $f(x) = {_ssc_f(params)}$ and $g(x) = {_ssc_g(params)}$ "
            rf"are drawn for ${_WINDOW}$. The point $A({_deg(xa)};\ {ya})$ lies on "
            r"$f$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(SSC_PARTS, conv), sine_and_shifted_cosine, params, detail
        ),
        graph_svg=_ssc_graph(params),
    )


def _ssc_period(p: dict, *, conv: Conventions) -> PartText:
    res = ssc_model(p).results()
    return PartText(
        "Write down the period of $f$.",
        [
            MemoLine(
                rf"\text{{period}} = \frac{{360^\circ}}{{{p['b']}}} "
                rf"= {res['answer_period']}^\circ",
                engine=1,
            )
        ],
    )


def _ssc_range(p: dict, *, conv: Conventions) -> PartText:
    res = ssc_model(p).results()
    c, theta = p["c"], p["theta"]
    lines = [r"\text{the least and greatest values lie at the ends or a turning point}"]
    for x, y in res["g_points"]:
        turn = "" if x in (0, 180) else r"\quad\text{(turning point)}"
        lines.append(
            rf"g({_deg(x)}) = {_coef_tex(c)}\cos({_deg(x + theta)}) "
            rf"= {sympy.latex(y)}{turn}"
        )
    lines.append(rf"y \in [{sympy.latex(res['g_lo'])};\ {sympy.latex(res['g_hi'])}]")
    return PartText(
        rf"Determine the range of $g$ for ${_WINDOW}$.",
        # by hand: the evaluation at an end; the engine grades the range
        _ticked(lines, {1: (0, 1), -1: (1, 0)}),
    )


def _ssc_prod(p: dict, *, conv: Conventions) -> PartText:
    res = ssc_model(p).results()
    rel = ">" if p["prod_rel"] == "gt" else "<"
    same_or_not = "the same sign" if rel == ">" else "opposite signs"
    return PartText(
        rf"For which values of $x$, ${_WINDOW}$, is $f(x)\cdot g(x) {rel} 0$?",
        [
            rf"f(x) = 0 \text{{ at }} x = {_degs(res['f_zeros'])}",
            rf"g(x) = 0 \text{{ at }} x = {_degs(res['g_zeros'])}",
            rf"f(x)\cdot g(x) {rel} 0 \text{{ where }} f \text{{ and }} g "
            rf"\text{{ have {same_or_not}}}",
            _each(  # an interval each
                _ivs_parts(res["prod_intervals"], open_=True),
                _CUP,
                before=r"x \in ",
                engine=2,
            ),
        ],
    )


def _plus_const(e: int) -> str:
    return rf"{'+' if e > 0 else '-'} {abs(e)}"


def _ssc_level(p: dict, *, conv: Conventions) -> PartText:
    res = ssc_model(p).results()
    a, b, e = p["a"], p["b"], p["e"]
    le = p["level_rel"] == "le"
    rel = conv.le if le else conv.ge
    # dividing by a flips the inequality when a < 0
    sin_rel = rel if a > 0 else (conv.ge if le else conv.le)
    return PartText(
        rf"For which values of $x$, ${_WINDOW}$, is $f(x) {_plus_const(e)} {rel} 0$?",
        [
            rf"{_ssc_f(p)} {rel} {res['level']} \Rightarrow \sin {b}x {sin_rel} "
            rf"{sympy.latex(sympy.Rational(res['level'], a))}",
            rf"f(x) = {res['level']} \text{{ at }} x = {_degs(res['level_xs'])}"
            r"\quad\text{(A is the first)}",
            _each(  # an interval each
                _ivs_parts(res["level_intervals"], open_=False),
                _CUP,
                before=r"x \in ",
                engine=2,
            ),
        ],
    )


def _ssc_k(p: dict, *, conv: Conventions) -> PartText:
    res = ssc_model(p).results()
    a, b, d = p["a"], p["b"], p["d"]
    ks = res["answer_k"]
    return PartText(
        rf"Let $p(x) = -f(x)$. The point $D(k;\ {d})$ lies on $p$. Determine every "
        rf"value of $k$ with ${_WINDOW.replace('x', 'k')}$.",
        [
            rf"p(x) = {_ssc_f(p, a=-a)}",
            MemoLine(
                rf"{_ssc_f(p, 'k', a=-a)} = {d} \Rightarrow \sin {b}k "
                rf"= {sympy.latex(sympy.Rational(d, -a))}",
                hand=1,
            ),
            rf"{b}k = {_degs(b * k for k in ks)}",
            _each((_deg(k) for k in ks), r",\ ", before="k = ", engine=2),
        ],
    )


def _ssc_shift(p: dict, *, conv: Conventions) -> PartText:
    res = ssc_model(p).results()
    s, c, theta = p["shift"], p["c"], p["theta"]
    way = "left" if s > 0 else "right"
    inner = _plus_angle(_plus_angle("x", s), theta)
    total = theta + s
    moved = (
        rf"{_coef_tex(c)}\cos x"
        if total == 0
        else (rf"{_coef_tex(c)}\cos({_plus_angle('x', total)})")
    )
    return PartText(
        rf"The graph of $g$ is translated ${abs(s)}^\circ$ to the {way} to give $h$. "
        r"Write $h(x)$ in its simplest form.",
        [
            rf"h(x) = g({_plus_angle('x', s)}) = {_coef_tex(c)}\cos({inner})",
            # the translation, then the co-ratio (one term when they coincide)
            MemoLine(rf"h(x) = {moved}", engine=2)
            if total == 0
            else MemoLine.of(
                Ticked(rf"h(x) = {moved}", engine=1),
                Ticked(rf" = {sympy.latex(res['answer_shift'])}", engine=1),
            ),
        ],
    )


SSC_PARTS = (
    PartSpec("period", _ssc_period, default_marks=1, suffix="1"),
    PartSpec("range", _ssc_range, default_marks=2, suffix="2"),
    PartSpec("prod", _ssc_prod, default_marks=2, suffix="3.1"),
    PartSpec("level", _ssc_level, default_marks=2, suffix="3.2"),
    PartSpec("k", _ssc_k, default_marks=3, suffix="4"),
    PartSpec("shift", _ssc_shift, default_marks=2, suffix="5"),
)

# ── tan x and 1 ± cos 2x (2024 Nov P2 Q7) ──────────────────────────────────────


def _half_tex(half: str) -> str:
    lo, hi = TAD_HALVES[half]
    return rf"x \in [{lo}^\circ;\ {hi}^\circ]"


def _tad_f(p: dict) -> str:
    return rf"{_coef_tex(p['t'])}\tan x"


def _tad_g(p: dict) -> str:
    return rf"1 {'+' if p['g_sign'] > 0 else '-'} \cos 2x"


_OR = r" \text{ or } "


def _set_parts(s) -> list[str]:
    """A union of points and intervals as the memo writes it, joined by ``_OR``:
    x = −180° or x ∈ (−90°; 0°]. A point or an interval each."""
    parts = s.args if isinstance(s, sympy.Union) else (s,)
    out = []
    for piece in sorted(parts, key=lambda q: float(q.inf)):
        if isinstance(piece, sympy.FiniteSet):
            out += [rf"x = {_deg(x)}" for x in sorted(piece)]
        else:
            lb = "(" if piece.left_open else "["
            rb = ")" if piece.right_open else "]"
            out.append(rf"x \in {lb}{_deg(piece.start)};\ {_deg(piece.end)}{rb}")
    return out


def _tad_graph(p: dict, with_g: bool = False) -> str:
    curves = [
        {
            "id": "f",
            "func": "tan",
            "amplitude": p["t"],
            "period_deg": 360,
            "asymptotes": True,
        }
    ]
    if with_g:
        curves.append(
            {
                "id": "g",
                "func": "cos",
                "amplitude": p["g_sign"],
                "period_deg": 180,
                "offset": 1,
            }
        )
    # tan alone sets no y-window; both graphs share one that holds g's 0 to 2
    graph = {"curves": curves, "x_domain_deg": [-180, 180], "y_extent": [-2, 2]}
    return render_trig_graph(graph, width=500, height=280)


@registers(tan_and_double_angle)
def template_tan_and_double_angle(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2024 Nov P2 Q7: f = t·tan x drawn on
    [−180°; 180°], then g = 1 ± cos 2x. 4 of the 11 marks are engine-graded; the
    sketch of g and the general solution are hand-marked."""
    return ProblemCard(
        instruction=(
            rf"The graph of $f(x) = {_tad_f(params)}$ is drawn for ${_DOMAIN}$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(TAD_PARTS, conv), tan_and_double_angle, params, detail
        ),
        graph_svg=_tad_graph(params),
    )


def _tad_asymptote(p: dict, *, conv: Conventions) -> PartText:
    res = tad_model(p).results()
    return PartText(
        "Write down the equation of the asymptote of $f$ for "
        rf"${_half_tex(p['asym_half'])}$.",
        [
            r"\tan x \text{ is undefined where } \cos x = 0:\ "
            r"x = 90^\circ + k \cdot 180^\circ",
            MemoLine(rf"x = {_deg(res['answer_asymptote'])}", engine=1),
        ],
    )


def _tad_sign(p: dict, *, conv: Conventions) -> PartText:
    res = tad_model(p).results()
    lo, hi = TAD_HALVES[p["sign_half"]]
    rel = conv.le if p["sign_rel"] == "le" else conv.ge
    asym = 90 if lo == 0 else -90
    zeros = [x for x in (-180, 0, 180) if lo <= x <= hi]
    return PartText(
        rf"For which values of $x$, ${_half_tex(p['sign_half'])}$, is "
        rf"$f(x) {rel} 0$?",
        [
            rf"f(x) = 0 \text{{ at }} x = {_degs(zeros)}; "
            rf"\text{{ asymptote at }} x = {_deg(asym)}",
            rf"f(x) {rel} 0 \text{{ where the graph is on or "
            rf"{'below' if p['sign_rel'] == 'le' else 'above'} the }} x\text{{-axis}}",
            _each(_set_parts(res["answer_sign"]), _OR, engine=2),  # a piece each
        ],
    )


def _tad_period(p: dict, *, conv: Conventions) -> PartText:
    res = tad_model(p).results()
    return PartText(
        rf"Given $g(x) = {_tad_g(p)}$. Write down the period of $g$.",
        [
            MemoLine(
                rf"\text{{period}} = \frac{{360^\circ}}{{2}} = "
                rf"{res['answer_period']}^\circ",
                engine=1,
            )
        ],
    )


def _points_tex(xs, y: int) -> str:
    return ",\\ ".join(rf"({x}^\circ;\ {y})" for x in xs)


def _tad_sketch(p: dict, *, conv: Conventions) -> PartText:
    up = p["g_sign"] > 0
    tops, bottoms = ((-180, 0, 180), (-90, 90)) if up else ((-90, 90), (-180, 0, 180))
    return PartText(
        rf"On the same set of axes, draw the graph of $g(x) = {_tad_g(p)}$ for "
        rf"${_DOMAIN}$. Show the intercepts and the turning points.",
        [
            # the sketch, by hand: a mark a line (the shape is the drawn graph)
            MemoLine(rf"\text{{maxima }} {_points_tex(tops, 2)}", hand=1),
            MemoLine(
                rf"\text{{minima on the }} x\text{{-axis }} {_points_tex(bottoms, 0)}",
                hand=1,
            ),
            MemoLine(rf"y\text{{-intercept }} (0;\ {2 if up else 0})", hand=1),
        ],
        memo_svg=_tad_graph(p, with_g=True),
    )


def _tad_general(p: dict, *, conv: Conventions) -> PartText:
    t, up = p["t"], p["g_sign"] > 0
    sin_term = rf"{'-' if t > 0 else '+'} \sin x"
    t_tan = rf"{_coef_tex(t)}\tan x"
    if up:
        equation = rf"2\cos^3 x {sin_term} = 0"
        steps = [
            rf"2\cos^3 x = {_coef_tex(t)}\sin x \Rightarrow 2\cos^2 x "
            rf"= {_coef_tex(t)}\frac{{\sin x}}{{\cos x}} = {t_tan}",
            rf"2\cos^2 x = 1 + \cos 2x, \text{{ so }} 1 + \cos 2x = {t_tan}",
        ]
    else:
        equation = rf"2\sin^2 x \cos x {sin_term} = 0"
        steps = [
            rf"2\sin^2 x \cos x = {_coef_tex(t)}\sin x \Rightarrow 2\sin^2 x "
            rf"= {_coef_tex(t)}\frac{{\sin x}}{{\cos x}} = {t_tan}",
            rf"2\sin^2 x = 1 - \cos 2x, \text{{ so }} 1 - \cos 2x = {t_tan}",
        ]
    meets = p["meets"]
    steps.append(
        rf"f(x) = g(x) \text{{ where the graphs meet: }} x = {_degs(meets)}"
        r" \text{ (repeating every } 180^\circ)"
    )
    steps.append(
        r" \text{ or } ".join(
            rf"x = {_deg(m)} + k \cdot 180^\circ" if m else r"x = k \cdot 180^\circ"
            for m in meets
        )
        + r",\ k \in \mathbb{Z}"
    )
    return PartText(
        f"Use the graphs to determine the general solution of ${equation}$.",
        # by hand, a mark a line: the quotient, the double angle, the
        # intersection, the general solution
        _ticked(steps, {0: (0, 1), 1: (0, 1), 2: (0, 1), 3: (0, 1)}),
    )


TAD_PARTS = (
    PartSpec("asymptote", _tad_asymptote, default_marks=1, suffix="1"),
    PartSpec("sign", _tad_sign, default_marks=2, suffix="2"),
    PartSpec("period", _tad_period, default_marks=1, suffix="3.1"),
    PartSpec("sketch", _tad_sketch, default_marks=3, suffix="3.2"),
    PartSpec("general", _tad_general, default_marks=4, suffix="4"),
)


def _trig_3d_scene(params: dict) -> str:
    """Elevated-axonometric wireframe for P2 Q8: the vertical tower FT over the
    ground triangle AFB. Not to scale — positions are schematic; only the lettered
    points
    and the given angles (α at A, β at B, the elevation θ at A, the right angle at
    F) are shown, so no answer (AF, TF) is read off the figure."""
    alpha, beta, theta = params["alpha"], params["beta"], params["theta"]
    # AB is the front base (both on y=0); F is the back vertex the tower rises from,
    # so from A the rays to B (flat), F (shallow) and T (steep) fan out at distinct
    # screen angles. Positions are schematic (not to scale).
    A, B, F, T = (-4.0, 0.0, 0.0), (4.0, 0.0, 0.0), (0.6, 3.0, 0.0), (0.6, 3.0, 5.2)

    def _mesh(p0, p1, p2, n, color):
        """A faint triangular grid over triangle p0-p1-p2: lines parallel to p0→p1
        and to p0→p2, clipped to the triangle. The two families show the plane's
        two in-plane directions, so which way it recedes is unambiguous."""

        def q(s, t):
            return tuple(
                p0[i] + s * (p1[i] - p0[i]) + t * (p2[i] - p0[i]) for i in range(3)
            )

        lines = []
        for k in range(1, n):
            f = k / n
            lines.append(Guide(q(f, 0.0), q(f, 1 - f), color=color, width=0.5))
            lines.append(Guide(q(0.0, f), q(1 - f, f), color=color, width=0.5))
        return lines

    scene = Scene3D(
        points=[
            Point3D("A", *A, label_dir=(-0.7, -0.9)),
            Point3D("B", *B, label_dir=(1.0, -0.3)),
            Point3D("F", *F, label_dir=(0.5, -1.0)),
            Point3D("T", *T, label_dir=(0.0, 1.0)),
        ],
        faces=[
            # one horizontal ground plane (amber) and the two vertical tower walls
            # (blues, a shade apart so the fold at FT reads); the tint contrast is
            # what makes the tower stand upright out of the ground.
            Face(("A", "B", "F"), fill="#d97706", opacity=0.13),
            Face(("B", "F", "T"), fill="#1d4ed8", opacity=0.09),  # back wall
            Face(("A", "F", "T"), fill="#3b82f6", opacity=0.11),  # front wall
        ],
        guides=(
            _mesh(A, B, F, 4, "#b45309")  # ground grid (amber-grey)
            + _mesh(A, F, T, 3, "#60a5fa")  # front-wall grid (blue-grey)
            + _mesh(B, F, T, 3, "#60a5fa")  # back-wall grid
        ),
        segments=[
            Segment("A", "B"),  # front base
            Segment("A", "F"),
            Segment("B", "F"),
            Segment("F", "T", ticks=1),  # the vertical tower
            Segment("A", "T"),
            Segment("B", "T", dashed=True),  # back slant edge (depth cue)
        ],
        angles=[
            Angle(vertex="F", a="A", b="T", right=True),  # FT ⟂ ground
            # The elevated view opens the ground triangle, so FÂB and FB̂A are real
            # wedges (~25–30° on screen), not slivers. Each degree label rides just
            # beyond its own arc along the opening bisector (default placement) — no
            # reverse-bisector stacking. The arcs reach well into the plane so the
            # number has breathing room; θ's arc is nested wider than α's so the two
            # marks at A clear each other.
            Angle(vertex="A", a="B", b="F", label=f"{alpha}°", radius=22),  # FÂB
            Angle(vertex="A", a="F", b="T", label=f"{theta}°", radius=38),  # elev.
            Angle(vertex="B", a="A", b="F", label=f"{beta}°", radius=22),  # FB̂A
        ],
        view=View(azimuth_deg=25.0, elevation_deg=35.0),
        width=380,
        height=300,
        pad=48,
        axes=True,  # x/y/z triad to anchor the oblique projection
    )
    return _render_scene3d(scene)


@registers(trig_3d_tower)
def template_trig_3d_tower(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for P2 Q8. One vertical tower FT over a
    horizontal triangle AFB drives three sub-parts: AF by the sine rule, the
    "show that TF = AF·tan θ" relation, and the height TF. Auto 3+0+3 = the
    canonical 6; 8.2 is a hand-marked derivation (8+... the 8-mark split)."""
    v = _tower_values(params)
    alpha, beta, theta, d = v.alpha, v.beta, v.theta, v.d
    return ProblemCard(
        instruction=(
            r"$F$ is the foot of a vertical tower $FT$. $A$ and $B$ are two points "
            rf"in the same horizontal plane as $F$, with $AB = {d}$ m. "
            rf"$F\hat{{A}}B = {alpha}^\circ$, $F\hat{{B}}A = {beta}^\circ$ and the "
            rf"angle of elevation of $T$ from $A$ is ${theta}^\circ$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(bind_conv(TOWER_PARTS, conv), trig_3d_tower, v, detail),
        graph_svg=_trig_3d_scene(params),
    )


@dataclass(frozen=True)
class _TowerValues:
    """The values the 3D-tower stem shares with its parts."""

    alpha: int  # FÂB
    beta: int  # FB̂A
    theta: int  # the angle of elevation of T from A
    d: int  # AB, in metres
    angle_f: int  # AF̂B, the ground triangle's third angle
    af: float  # AF, in metres
    tf: float  # TF, the tower's height in metres


def _tower_values(params: dict) -> _TowerValues:
    return _TowerValues(
        alpha=params["alpha"],
        beta=params["beta"],
        theta=params["theta"],
        d=params["d"],
        angle_f=params["angle_F"],
        af=params["answer_AF"],
        tf=params["answer_TF"],
    )


def _tower_af(v: _TowerValues, *, conv: Conventions) -> PartText:
    alpha, beta, d, third, af = v.alpha, v.beta, v.d, v.angle_f, v.af
    return PartText(
        r"Calculate the length of $AF$.",
        [
            rf"\hat{{F}} = 180^\circ - {alpha}^\circ - {beta}^\circ "
            rf"= {third}^\circ",
            r"\frac{AF}{\sin\hat{B}} = \frac{AB}{\sin\hat{F}}"
            r"\quad(\text{sine rule in } \triangle AFB)",
            MemoLine(
                rf"AF = \frac{{{d}\sin {beta}^\circ}}{{\sin {third}^\circ}} "
                rf"= {conv.dp2tex(af)}\text{{ m}}",
                engine=3,
            ),
        ],
    )


def _tower_show_tf(v: _TowerValues, *, conv: Conventions) -> PartText:
    return PartText(
        r"$FT$ is vertical. Show that $TF = AF\tan\theta$, where "
        r"$\theta$ is the angle of elevation of $T$ from $A$.",
        [
            MemoLine(
                r"FT \perp \text{ horizontal plane} \Rightarrow \hat{TFA} = 90^\circ",
                hand=1,
            ),
            MemoLine(
                r"\tan\theta = \frac{TF}{AF} \Rightarrow TF = AF\tan\theta", hand=1
            ),
        ],
    )


def _tower_tf(v: _TowerValues, *, conv: Conventions) -> PartText:
    theta, af, tf = v.theta, v.af, v.tf
    return PartText(
        r"Hence calculate the height $TF$ of the tower.",
        [
            MemoLine.of(  # the ratio, the substitution, the answer
                Ticked(rf"TF = AF\tan {theta}^\circ", engine=1),
                Ticked(rf" = {conv.dp2tex(af)}\tan {theta}^\circ", engine=1),
                Ticked(rf" = {conv.dp2tex(tf)}\text{{ m}}", engine=1),
            ),
        ],
    )


TOWER_PARTS = (
    PartSpec("AF", _tower_af, default_marks=3),
    PartSpec("show_TF", _tower_show_tf, default_marks=2),
    PartSpec("TF", _tower_tf, default_marks=3),
)


# ── trigonometry (ladder 9) ───────────────────────────────────────────────────
_FN_TEX = {
    "sin": r"\sin",
    "cos": r"\cos",
    "tan": r"\tan",
    "cosec": r"\csc",
    "cot": r"\cot",
}
_OP_TEX = {"+": "+", "-": "-", "*": r"\times", "/": r"\div"}
_FN_SYMPY = {
    "sin": sympy.sin,
    "cos": sympy.cos,
    "tan": sympy.tan,
    "cosec": lambda a: 1 / sympy.sin(a),
    "cot": lambda a: sympy.cos(a) / sympy.sin(a),
}


def _special_val_latex(fn: str, deg: int) -> str:
    """Exact special-angle value of fn(deg°) as LaTeX (e.g. cos 30° → √3/2)."""
    rad = sympy.pi * deg / 180
    return sympy.latex(sympy.simplify(_FN_SYMPY[fn](rad)))


@registers(trig_cast_ratios)
def template_trig_cast_ratios(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    x, y, r = params["x"], params["y"], params["hyp"]
    sin_l = sympy.latex(params["answer_sin"])
    cos_l = sympy.latex(params["answer_cos"])
    tan_l = sympy.latex(params["answer_tan"])
    full = [
        rf"r = \sqrt{{({x})^2 + ({y})^2}} = {r}",
        rf"\sin\theta = \dfrac{{y}}{{r}} = {sin_l}",
        rf"\cos\theta = \dfrac{{x}}{{r}} = {cos_l}",
        rf"\tan\theta = \dfrac{{y}}{{x}} = {tan_l}",
    ]
    return ProblemCard(
        instruction=(
            r"The point $P$ lies on the terminal arm of $\theta$. "
            r"Determine $\sin\theta$, $\cos\theta$ and $\tan\theta$."
        ),
        display_math=rf"P({x};\ {y})",
        worked_steps=full if detail == "full" else full[1:],
    )


@registers(trig_equation)
def template_trig_equation(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    fn, n, theta = params["trig"], params["n"], params["theta"]
    beta = int(params["answer"])
    rhs_l = sympy.latex(params["rhs"])
    lhs = rf"\{fn}({n}\beta)"
    # Domain nβ ∈ [0°, 90°] keeps the ratio monotonic → the solution is unique.
    full = [
        rf"{lhs} = {rhs_l} \Rightarrow {n}\beta = {theta}^\circ",
        rf"\beta = \dfrac{{{theta}^\circ}}{{{n}}} = {beta}^\circ",
    ]
    return ProblemCard(
        instruction=rf"Solve for $\beta \in [0°;\ {90 // n}°]$:",
        display_math=rf"{lhs} = {rhs_l}",
        worked_steps=full if detail == "full" else full[1:],
    )


@registers(trig_special_angles)
def template_trig_special_angles(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    f1, a1 = params["func1"], params["angle1"]
    f2, a2 = params["func2"], params["angle2"]
    op_tex = _OP_TEX[params["op"]]
    t1 = rf"{_FN_TEX[f1]} {a1}^\circ"
    t2 = rf"{_FN_TEX[f2]} {a2}^\circ"
    v1 = _special_val_latex(f1, a1)
    v2 = _special_val_latex(f2, a2)
    ans_l = sympy.latex(params["answer"])
    expr = rf"{t1} {op_tex} {t2}"
    full = [
        rf"{expr} = {v1} {op_tex} {v2}",
        rf"= {ans_l}",
    ]
    return ProblemCard(
        instruction="Evaluate without a calculator, leaving the answer in exact form:",
        display_math=expr,
        worked_steps=full if detail == "full" else full[1:],
    )


@registers(trig_simplify_reduce)
def template_trig_simplify_reduce(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    from content.problems.trig_simplify import arg_latex, ratio_latex, reduced_latex

    num, den = params["num"], params["den"]

    def _factor(func: str, tkey: str) -> str:
        return rf"\{func}\left({arg_latex(tkey)}\right)"

    def _side(factors: list) -> str:
        tex = [_factor(f, t) for f, t in factors]
        if len(tex) < 3:
            return r" \cdot ".join(tex)
        # three factors on one line overran an A5 print column: split the side
        # \splitfrac-style, the last factor hanging right on a second line
        head = r" \cdot ".join(tex[:-1])
        return rf"\begin{{aligned}}&{head}\\ &\qquad{{}}\cdot {tex[-1]}\end{{aligned}}"

    num_tex = _side(num)
    den_tex = _side(den)
    expr = rf"\dfrac{{{num_tex}}}{{{den_tex}}}"

    # the method line: replace every factor by what it reduces to, then the answer
    rnum = r" \cdot ".join(reduced_latex(f, t) for f, t in num)
    rden = r" \cdot ".join(reduced_latex(f, t) for f, t in den)
    steps = [
        MemoLine(rf"{expr} = \dfrac{{{rnum}}}{{{rden}}}", hand=3),  # the reductions
        MemoLine(rf"= {ratio_latex(params['answer'])}", engine=3),
    ]
    return ProblemCard(
        instruction=(
            "Simplify to a single trigonometric ratio, without using a calculator:"
        ),
        display_math=expr,
        worked_steps=steps if detail == "full" else steps[-1:],
    )


@registers(trig_simplify_product)
def template_trig_simplify_product(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    import sympy

    from content.problems.trig_simplify import special_value_latex

    factors = params["factors"]
    expr = r" \cdot ".join(rf"\{f}\,{d}^\circ" for f, d in factors)
    values = r" \cdot ".join(
        rf"\left({special_value_latex(f, d)}\right)" for f, d in factors
    )
    steps = [
        # rewrite each ratio at its reference angle (the reduction method line)
        MemoLine(rf"{expr} = {values}", hand=2),
        MemoLine(rf"= {sympy.latex(params['answer'])}", engine=2),
    ]
    return ProblemCard(
        instruction="Evaluate the following without using a calculator:",
        display_math=expr,
        worked_steps=steps if detail == "full" else steps[-1:],
    )


# ── P2 Q6.2 — prove a sum-to-product identity, hence simplify, hence solve ────


@dataclass(frozen=True)
class _SumToProductValues:
    """The values the Q6.2 stem shares with its three parts."""

    identity_latex: str  # what 6.2.1 asks the student to prove
    expand_latex: str  # its two compound-angle expansions
    product_latex: str  # the right-hand side, in A and B
    lhs_latex: str  # the expression 6.2.2 simplifies
    simplified_latex: str  # what it simplifies to
    rhs_latex: str  # the equation's right-hand side, one of the factors
    factor_latex: str  # the factorised equation
    half_latex: str  # 1/coef, the special-angle value
    a: int
    b: int
    upper_deg: int
    solutions: tuple  # exact degrees, in printing order


def _sum_to_product_values(params: dict) -> _SumToProductValues:
    return _SumToProductValues(
        identity_latex=params["identity_latex"],
        expand_latex=params["expand_latex"],
        product_latex=params["product_latex"],
        lhs_latex=params["lhs_latex"],
        simplified_latex=params["product_latex"],
        rhs_latex=params["rhs_latex"],
        factor_latex=params["factor_latex"],
        half_latex=params["half_latex"],
        a=params["a"],
        b=params["b"],
        upper_deg=params["upper_deg"],
        solutions=params["solutions_sorted"],
    )


def _s2p_prove(v: _SumToProductValues) -> PartText:
    # The identity is in A and B, so the proof is the same two expansions whatever
    # the draw; what varies is which of the four forms is asked for. Hand-marked —
    # a free-form derivation has no auto-grader.
    lhs, rhs = v.identity_latex.split("=", 1)
    return PartText(
        "Prove the following identity:",
        [
            # the two expansions, by hand
            _cut_ticked(  # an expansion each
                rf"\text{{LHS}}={v.expand_latex}",
                (re.compile(r"(?<=\))[-+]\("), 0, 1),
                (None, 0, 1),
            ),
            rf"={rhs}=\text{{RHS}}",
        ],
        # Broken before the relation rather than set on one line: all four forms
        # run to ~104mm, and the A5 compact column is 98mm, so a one-liner makes
        # Chrome silently shrink every page of the paper. Breaking here rather
        # than in the content module keeps ``identity_latex`` the mathematics and
        # leaves the line-fitting to the layer that knows about columns; it also
        # renders all four forms to the same width, so the block no longer
        # changes size with the seed.
        display_math=rf"\begin{{aligned}}&{lhs}\\&={rhs}\end{{aligned}}",
    )


def _s2p_simplify(v: _SumToProductValues) -> PartText:
    # A = the half-sum of the two printed multiples, B = their half-difference.
    return PartText(
        rf"Hence simplify ${v.lhs_latex}$ to a product.",
        [
            rf"A={v.a if v.a != 1 else ''}x,\quad B={v.b if v.b != 1 else ''}x",
            MemoLine(rf"{v.lhs_latex}={v.simplified_latex}", engine=2),
        ],
    )


def _s2p_solve(v: _SumToProductValues) -> PartText:
    sols = [rf"x={s}^\circ" for s in v.solutions]
    return PartText(
        (
            rf"Hence solve for $x \in [0^\circ;\ {v.upper_deg}^\circ]$: "
            rf"${v.lhs_latex} = {v.rhs_latex}$"
        ),
        [
            # by hand: the product substituted, the common factor, both factors
            # set to zero; the engine grades the solutions
            MemoLine(rf"{v.simplified_latex}={v.rhs_latex}", hand=1),
            MemoLine(v.factor_latex, hand=1),
            MemoLine(
                rf"{v.rhs_latex}=0\quad\text{{or}}\quad\text{{the bracket}}=0", hand=1
            ),
            _each(sols, r",\quad ", before=r"\Rightarrow\ ", engine=2),
        ],
    )


SUM_TO_PRODUCT_PARTS = (
    PartSpec("prove", _s2p_prove, default_marks=2),
    PartSpec("simplify", _s2p_simplify, default_marks=2),
    PartSpec("solve", _s2p_solve, default_marks=5),
)


@registers(trig_sum_to_product)
def template_trig_sum_to_product(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for P2 Q6.2. One sum-to-product identity drives
    three chained sub-parts: prove it (6.2.1, hand-marked), hence simplify a
    difference of sines to a product (6.2.2), hence solve the equation that product
    factorises (6.2.3). Engine-graded auto 0+2+2 = 4 of the 9 headline marks; the
    proof, the expansions and the general-solution work are hand-marked. No
    diagram — every part follows from the identity in the stem."""
    v = _sum_to_product_values(params)
    return ProblemCard(
        instruction="Consider the compound-angle expansions of $\\sin(A\\pm B)$ "
        "and $\\cos(A\\pm B)$.",
        display_math="",
        worked_steps=[],
        subparts=compose_parts(SUM_TO_PRODUCT_PARTS, trig_sum_to_product, v, detail),
    )


# ── P2 Q5.1 — derive a compound-angle expansion, hence solve what it collapses ──


@registers(compound_angle_collapse)
def template_compound_angle_collapse(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2026 May/June P2 5.1. The stem gives one
    compound-angle expansion; 5.1.1 derives its partner (hand-marked), and 5.1.2
    solves an equation whose right-hand side is that partner over angles in which
    x cancels. Engine-graded: the solution set, 2 of the 6 headline marks."""
    return ProblemCard(
        instruction="Given:",
        display_math=params["given_latex"],
        worked_steps=[],
        subparts=compose_parts(
            COMPOUND_ANGLE_COLLAPSE_PARTS, compound_angle_collapse, params, detail
        ),
    )


def _compound_angle_collapse_derive(p: dict) -> PartText:
    target = p["derived_latex"].split("=", 1)[0]
    return PartText(
        rf"Use the formula given above to derive a formula for ${target}$.",
        # the substitution of -B, then the expansion: a hand mark each
        [MemoLine(line, hand=1) for line in p["derive_steps"]],
    )


def _compound_angle_collapse_solve(p: dict) -> PartText:
    # The right-hand side runs to four factors, so it breaks after its first term,
    # and the left side stands on its own line (the A5 column is 98mm; see
    # _s2p_prove): "lhs = first term" on one line overran it.
    rhs = p["rhs_latex"]
    cut = max(rhs.rfind("+\\"), rhs.rfind("-\\"))
    sols = [rf"x={s}^\circ" for s in p["solutions_sorted"]]
    if p["k"] == 1:
        isolate = []
    else:
        isolate = [rf"\{p['g']} x={p['w_latex']}"]
    return PartText(
        r"Hence, without using a calculator, solve for $x \in [0^\circ;\ 360^\circ]$:",
        [
            # the compound angle and its special-angle value, by hand
            MemoLine.of(
                Ticked(rf"\text{{RHS}}={p['collapse_latex']}", hand=1),
                Ticked(rf"={p['value_latex']}", hand=1),
            ),
            rf"{p['lhs_latex']}={p['value_latex']}",
            *isolate,
            _each(  # a solution each
                sols,
                r",\quad ",
                before=rf"\text{{reference angle }}{p['reference']}^\circ"
                r"\ \Rightarrow\ ",
                engine=2,
            ),
        ],
        display_math=(
            rf"\begin{{aligned}}&{p['lhs_latex']}\\&\quad={rhs[:cut]}\\"
            rf"&\qquad{rhs[cut:]}\end{{aligned}}"
        ),
    )


COMPOUND_ANGLE_COLLAPSE_PARTS = (
    PartSpec("derive", _compound_angle_collapse_derive, default_marks=2),
    PartSpec("solve", _compound_angle_collapse_solve, default_marks=4),
)


@registers(trig_half_angle_show)
def template_trig_half_angle_show(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for 2026 May/June P2 5.3: show, without a calculator, that a ratio
    past 90° is a root of a double-angle cosine. Hand-marked throughout; the memo
    is the reduction, the co-ratio, the double angle and the root."""
    return ProblemCard(
        instruction="Without using a calculator, show that:",
        display_math=rf"{params['lhs_latex']}={params['rhs_latex']}",
        # the reduction and the co-ratio; the double angle; the rearranging
        worked_steps=_ticked(
            params["steps"],
            {0: (("=", 0, 1), (None, 0, 1)), 1: (0, 1), 2: (0, 1)},
        ),
    )


@registers(reduce_to_compound_ratio)
def template_reduce_to_compound_ratio(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2026 May/June P2 6.1. The stem gives a sum of
    two products of ratios past 90°; 6.1.1 reduces it to f(θ), and 6.1.2 writes a
    double angle of θ in terms of p = f(θ). Engine-graded: the single ratio and the
    expression in p, 3 of the 8 headline marks."""
    return ProblemCard(
        instruction="Given:",
        display_math=params["expr_latex"],
        worked_steps=[],
        subparts=compose_parts(
            REDUCE_TO_COMPOUND_RATIO_PARTS, reduce_to_compound_ratio, params, detail
        ),
    )


# two reductions to a line, a tick each
_TWO_REDUCTIONS = ((r",\quad ", 0, 1), (None, 0, 1))


def _reduce_to_compound_ratio_reduce(p: dict) -> PartText:
    return PartText(
        "Without using a calculator, simplify the expression above to a single "
        "trigonometric ratio.",
        # the four reductions, two to a line; the compound angle is the answer
        _ticked(
            p["reduce_steps"],
            {0: _TWO_REDUCTIONS, 1: _TWO_REDUCTIONS, -1: (1, 0)},
        ),
    )


def _reduce_to_compound_ratio_hence(p: dict) -> PartText:
    return PartText(
        # names the stem's expression rather than repeating it: one level deeper
        # than the stem, the expression alone overran an A5 print column
        rf"Hence, if the expression above equals $p$, determine "
        rf"${p['target_latex']}$ in terms of $p$.",
        # by hand: the co-ratio from the triangle, or the double-angle formula
        # where there is none
        _ticked(p["hence_steps"], {0: (0, 1), -1: (2, 0)}),
    )


REDUCE_TO_COMPOUND_RATIO_PARTS = (
    PartSpec("reduce", _reduce_to_compound_ratio_reduce, default_marks=5),
    PartSpec("hence", _reduce_to_compound_ratio_hence, default_marks=3),
)


_OR_GENERAL = r"\ \text{or}\ "  # between the two families of a general solution


@registers(exp_trig_quadratic)
def template_exp_trig_quadratic(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for 2026 May/June P2 6.2: an exponential equation whose exponents
    are a quadratic in sin x, and a sign condition on sin x; the general solution.
    Engine-graded: the value of sin x kept (1 of 6); the memo is the exponential
    law, the equation from the exponents, the factorising and the solution."""
    return ProblemCard(
        instruction=(
            "It is given that the equation below holds. Determine the general "
            rf"solution for $x$ if ${params['condition_latex']}$."
        ),
        display_math=params["equation_latex"],
        # by hand: the two exponent steps, equating exponents, the general
        # solution; the engine grades the value of sin x kept
        worked_steps=_ticked(
            params["steps"],
            {
                0: (0, 1),
                1: (0, 1),
                2: (0, 1),
                5: (1, 0),
                # a solution each, before the k ∈ ℤ they share; one solution
                # (sin x = ±1, on an axis) earns both
                -1: ((_OR_GENERAL, 0, 1), (r",\ k\in", 0, 1))
                if _OR_GENERAL in params["steps"][-1]
                else (0, 2),
            },
        ),
    )


def _sine_rule_figure(p: dict) -> str:
    """The triangle on the axes for P2 8.1: one vertex at the origin, one on the
    positive x-axis, the apex above, and the two sides from the apex labelled.
    Not to scale; the apex's place is a layout, nothing is read off it."""
    o, a, r = p["origin"], p["axis"], p["apex"]
    base = p["base"]
    ax, ay = p["apex_xy"]
    labels = p["side_labels"]

    def _side(name: str, x0: float, y0: float, nx: float, ny: float) -> Point:
        # a bare label at the side's midpoint, pushed out along its normal
        return Point(
            name, (x0 + ax) / 2, (y0 + ay) / 2, dot=False,
            label=labels[r + name[-1]], label_dir=(nx, ny),
        )  # fmt: skip

    fig = GeometryFigure(
        points=[
            Point(o, 0.0, 0.0, label_dir=(-0.8, -0.9)),
            Point(a, base, 0.0, label_dir=(0.3, -1.0)),
            Point(r, ax, ay, label_dir=(0.0, 1.0)),
            Point("x-", -0.8, 0.0, dot=False, label=""),
            Point("x+", base + 1.4, 0.0, dot=False, label="x", label_dir=(1, 0)),
            Point("y-", 0.0, -0.7, dot=False, label=""),
            Point("y+", 0.0, ay + 1.0, dot=False, label="y", label_dir=(0, 1)),
            _side("s" + o, 0.0, 0.0, -ay, ax),
            _side("s" + a, base, 0.0, ay, base - ax),
        ],
        segments=[
            Segment("x-", "x+"),
            Segment("y-", "y+"),
            Segment(o, r),
            Segment(a, r),
            Segment(o, a),
        ],
        width=300,
        height=220,
    )
    return render_figure(fig)


@registers(sine_rule_proof)
def template_sine_rule_proof(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for 2026 May/June P2 8.1: a triangle on the axes with two sides
    labelled; prove the sine rule for its two base angles. Hand-marked; the memo
    is the height route."""
    o, a, r = params["origin"], params["axis"], params["apex"]
    sides = ",\\ ".join(
        f"{edge} = {label}" for edge, label in params["side_labels"].items()
    )
    return ProblemCard(
        instruction=(
            rf"In the diagram, $\triangle {r}{o}{a}$ has ${o}$ at the origin and "
            rf"${a}$ on the positive $x$-axis, with ${sides}$. Use the diagram to "
            "prove that:"
        ),
        display_math=params["statement_latex"],
        # the construction, the two heights, equating them: a hand mark each
        worked_steps=_ticked(
            params["steps"], {0: (0, 1), 1: (0, 1), 2: (0, 1), 3: (0, 1)}
        ),
        graph_svg=_sine_rule_figure(params),
    )


def _flagpole_scene(p: dict) -> str:
    """The flagpole AB over the horizontal triangle BCD for P2 8.2. Not to scale;
    only the letters, h and the angles in letters are shown."""
    B, C, D = (0.0, 2.5, 0.0), (4.4, 0.4, 0.0), (-1.6, -1.6, 0.0)
    A = (0.0, 2.5, 4.6)
    if p["at"] == "top":
        theta = [Angle(vertex="A", a="B", b="C", label="θ", radius=30)]
    else:
        theta = [Angle(vertex="C", a="A", b="B", label="θ", radius=40)]
    scene = Scene3D(
        points=[
            Point3D("A", *A, label_dir=(0.0, 1.0)),
            Point3D("B", *B, label_dir=(-1.0, 0.3)),
            Point3D("C", *C, label_dir=(1.0, -0.2)),
            Point3D("D", *D, label_dir=(-0.6, -1.0)),
            Point3D(
                "h",
                0.0,
                2.5,
                2.3,
                dot=False,
                label=str(p["h"]),
                label_dir=(-1.0, 0.0),
            ),  # fmt: skip
        ],
        faces=[
            Face(("B", "C", "D"), fill="#d97706", opacity=0.13),  # the ground
            Face(("A", "B", "C"), fill="#3b82f6", opacity=0.10),  # upright ABC
        ],
        segments=[
            Segment("A", "B"),
            Segment("A", "C"),
            Segment("B", "C"),
            Segment("B", "D"),
            Segment("C", "D"),
        ],
        angles=[
            Angle(vertex="B", a="A", b="C", right=True),
            *theta,
            Angle(vertex="C", a="B", b="D", label="θ", radius=24),
            Angle(vertex="D", a="B", b="C", label="α", radius=26),
        ],
        view=View(azimuth_deg=35.0, elevation_deg=32.0),
        width=360,
        height=280,
        pad=40,
    )
    return _render_scene3d(scene)


@registers(flagpole_sine_rule_show)
def template_flagpole_sine_rule_show(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2026 May/June P2 8.2. The stem is the
    flagpole AB over the horizontal triangle BCD, the angles in letters; 8.2.1
    shows BC from the right triangle and 8.2.2 shows DC by the sine rule. Wholly
    hand-marked."""
    h = params["h"]
    return ProblemCard(
        instruction=(
            rf"$AB$ is a vertical flagpole with $AB = {h}$. The points $B$, $C$ and "
            r"$D$ lie in the same horizontal plane. "
            rf"${params['theta_at_latex']} = B\hat{{C}}D = \theta$ and "
            r"$B\hat{D}C = \alpha$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            FLAGPOLE_SINE_RULE_SHOW_PARTS, flagpole_sine_rule_show, params, detail
        ),
        graph_svg=_flagpole_scene(params),
    )


def _flagpole_sine_rule_show_bc(p: dict) -> PartText:
    return PartText(
        rf"Show that $BC = {p['bc_latex']}$.", _ticked(p["bc_steps"], {0: (0, 1)})
    )


def _flagpole_sine_rule_show_dc(p: dict) -> PartText:
    return PartText(
        "Show that:",
        # by hand: the sine rule; the reduction and the expansion; the split;
        # the quotient identity
        _ticked(
            p["dc_steps"],
            {1: (0, 1), 2: (("=", 0, 1), (None, 0, 1)), 4: (0, 1), 5: (0, 1)},
        ),
        display_math=rf"DC={p['dc_latex']}",
    )


FLAGPOLE_SINE_RULE_SHOW_PARTS = (
    PartSpec("bc", _flagpole_sine_rule_show_bc, default_marks=1),
    PartSpec("dc", _flagpole_sine_rule_show_dc, default_marks=5),
)


# ── a mast over a triangle of known area (2023 Nov P2 Q7) ────────────────────────

_MAA_BETA = {
    "depression": r"The angle of depression from $M$ to $B$ is $\beta$.",
    "elevation": r"From $B$, the angle of elevation of $M$ is $\beta$.",
    "top": r"$N\hat{M}B = \beta$.",
}


def _mast_scene(p: dict) -> str:
    """The mast MN over the horizontal triangle NAB. Not to scale; only the
    letters, p and the angles in letters are shown."""
    N, B = (0.0, 2.5, 0.0), (4.4, 0.4, 0.0)
    # α drawn acute or obtuse as the question says, so the figure does not
    # contradict it (not to scale otherwise)
    A = (-1.6, -1.6, 0.0) if p["acute"] else (-2.6, -0.2, 0.0)
    M = (0.0, 2.5, 4.6)
    mid = ((N[0] + A[0]) / 2, (N[1] + A[1]) / 2, 0.0)
    points = [
        Point3D("M", *M, label_dir=(0.0, 1.0)),
        Point3D("N", *N, label_dir=(-1.0, 0.3)),
        Point3D("A", *A, label_dir=(-0.6, -1.0)),
        Point3D("B", *B, label_dir=(1.0, -0.2)),
        Point3D(
            "p",
            *mid,
            dot=False,
            label="p",
            label_dir=(-0.4, -1.0) if p["acute"] else (-1.0, 0.3),
        ),
    ]
    segments = [
        Segment("M", "N"),
        Segment("M", "B"),
        Segment("N", "B"),
        Segment("N", "A"),
        Segment("A", "B"),
    ]
    if p["at"] == "depression":
        # the horizontal through M, parallel to NB: β opens below it
        points.append(
            Point3D("H", 2.42, 1.345, 4.6, dot=False, label="")
        )  # fmt: skip
        segments.append(Segment("M", "H", dashed=True))
        beta = Angle(vertex="M", a="H", b="B", label="β", radius=34)
    elif p["at"] == "elevation":
        beta = Angle(vertex="B", a="N", b="M", label="β", radius=40)
    else:
        beta = Angle(vertex="M", a="N", b="B", label="β", radius=30)
    scene = Scene3D(
        points=points,
        faces=[
            Face(("N", "A", "B"), fill="#d97706", opacity=0.16),  # the ground
            Face(("M", "N", "B"), fill="#3b82f6", opacity=0.10),  # upright MNB
        ],
        segments=segments,
        angles=[
            Angle(vertex="N", a="M", b="B", right=True),
            Angle(vertex="N", a="A", b="B", label="α", radius=24),
            beta,
        ],
        view=View(azimuth_deg=35.0, elevation_deg=32.0),
        width=360,
        height=280,
        pad=40,
    )
    return _render_scene3d(scene)


@registers(mast_area_angle)
def template_mast_area_angle(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2023 Nov P2 Q7: the mast MN over the
    horizontal triangle NAB of area q. NB in letters (1 of 2 engine-graded), the
    show-that for MN (hand-marked), and α from numbers (1 of 3 engine-graded)."""
    return ProblemCard(
        instruction=(
            r"$MN$ is a vertical mast with its foot $N$ on level ground. The points "
            r"$N$, $A$ and $B$ lie in the same horizontal plane. "
            r"$A\hat{N}B = \alpha$, $NA = p$ metres and the area of "
            rf"$\triangle NAB$ is $q$ m$^2$. {_MAA_BETA[params['at']]}"
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(MAA_PARTS, conv), mast_area_angle, params, detail
        ),
        graph_svg=_mast_scene(params),
    )


def _maa_height_tex(at: str) -> str:
    if at == "top":
        return r"\dfrac{2q}{p\sin\alpha\tan\beta}"
    return r"\dfrac{2q\tan\beta}{p\sin\alpha}"


def _maa_side(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        r"Write $NB$ in terms of $p$, $q$ and $\alpha$.",
        [
            r"\text{Area }\triangle NAB = \tfrac{1}{2}\,NA\cdot NB\sin A\hat{N}B",
            MemoLine(r"q = \tfrac{1}{2}\,p\cdot NB\sin\alpha", hand=1),
            MemoLine(r"NB = \dfrac{2q}{p\sin\alpha}", engine=1),
        ],
    )


def _maa_show(p: dict, *, conv: Conventions) -> PartText:
    at = p["at"]
    if at == "depression":
        reason = (
            r"M\hat{B}N = \beta\quad(\text{alternate }\angle\text{s; the horizontal "
            r"through } M \parallel NB)"
        )
    elif at == "elevation":
        reason = r"M\hat{B}N = \beta\quad(\text{angle of elevation})"
    else:
        reason = r"N\hat{M}B = \beta\quad(\text{given})"
    if at == "top":
        ratio, solved = r"\tan\beta = \dfrac{NB}{MN}", r"MN = \dfrac{NB}{\tan\beta}"
    else:
        ratio, solved = r"\tan\beta = \dfrac{MN}{NB}", r"MN = NB\tan\beta"
    return PartText(
        rf"Show that $MN = {_maa_height_tex(at)}$.",
        [
            reason,
            MemoLine(rf"{ratio}\quad(\triangle MNB,\ M\hat{{N}}B = 90^\circ)", hand=1),
            MemoLine(rf"{solved} = {_maa_height_tex(at)}", hand=1),
        ],
    )


def _maa_angle(p: dict, *, conv: Conventions) -> PartText:
    h, pp, q, beta = p["h"], p["p"], p["q"], p["beta"]
    which = "<" if p["acute"] else ">"
    tan = rf"\tan {beta}^\circ"
    if p["at"] == "top":
        sub = rf"{h} = \dfrac{{2({q})}}{{{pp}\sin\alpha\,{tan}}}"
        sin = rf"\sin\alpha = \dfrac{{2({q})}}{{{pp}({h}){tan}}}"
    else:
        sub = rf"{h} = \dfrac{{2({q}){tan}}}{{{pp}\sin\alpha}}"
        sin = rf"\sin\alpha = \dfrac{{2({q}){tan}}}{{{pp}({h})}}"
    v = float(p["sin_value"])
    shown = f"{int(v * 10**4) / 10**4:.4f}".replace(".", conv.decimal_tex) + r"\ldots"
    alpha = conv.dp2tex(float(p["answer_alpha"]))
    if p["acute"]:
        last = [
            rf"\sin\alpha = {shown}",
            rf"\alpha = {alpha}^\circ\quad(\alpha < 90^\circ)",
        ]
    else:
        ref = conv.dp2tex(float(180 - p["answer_alpha"]))
        last = [
            rf"\sin\alpha = {shown}:\ \text{{reference angle }} {ref}^\circ",
            rf"\alpha = 180^\circ - {ref}^\circ = {alpha}^\circ"
            r"\quad(\alpha > 90^\circ)",
        ]
    # by hand: the substitution, sin α alone; the engine grades α
    last[-1] = MemoLine(last[-1], engine=1)
    return PartText(
        _maa_ask(p, which), [MemoLine(sub, hand=1), MemoLine(sin, hand=1), *last]
    )


def _maa_ask(p: dict, which: str) -> str:
    return (
        rf"Calculate $\alpha$ if $\alpha {which} 90^\circ$, $MN = {p['h']}$ m, "
        rf"$p = {p['p']}$ m, $q = {p['q']}$ m$^2$ and $\beta = {p['beta']}^\circ$."
    )


# ── a worker on a building (2024 Nov P2 Q8) ──────────────────────────────────────


def _bw_deg_text(x, conv: Conventions) -> str:
    """An angle for the figure, as plain text: 122°, or 46,85° (NSC's comma)."""
    x = sympy.Rational(x)
    if x == int(x):
        return f"{int(x)}°"
    return f"{float(x):.2f}°".replace(".", conv.decimal_text)


def _bw_num(x, conv: Conventions) -> str:
    """A length or angle for the memo: whole, or to two decimals."""
    x = sympy.Rational(x)
    return str(int(x)) if x == int(x) else conv.dp2tex(float(x))


def _building_scene(p: dict, conv: Conventions) -> str:
    """The building KL over the ground triangle PKQ, the worker W on KL. Not to
    scale (W's place on KL is fixed); the given angles are labelled."""
    K, L, W = (0.6, 3.0, 0.0), (0.6, 3.0, 5.2), (0.6, 3.0, 2.2)
    P, Q = (-4.0, 0.0, 0.0), (4.0, 0.0, 0.0)
    points = [
        Point3D("P", *P, label_dir=(-0.7, -0.9)),
        Point3D("Q", *Q, label_dir=(1.0, -0.3)),
        Point3D("K", *K, label_dir=(-1.0, 0.4)),
        Point3D("L", *L, label_dir=(0.0, 1.0)),
        Point3D("W", *W, label_dir=(-1.0, 0.0)),
    ]
    segments = [
        Segment("P", "Q"),
        Segment("P", "K"),
        Segment("K", "Q"),
        Segment("K", "L"),
        Segment("P", "L"),
        Segment("W", "Q"),
    ]
    theta = _bw_deg_text(p["theta"], conv)
    if p["at_p"] == "elevation":
        # the wedge KPL is thin on screen: a long arc, where it is wide enough
        at_p = Angle(
            vertex="P", a="K", b="L", label=theta, radius=62, label_offset=(6, -2)
        )
    else:
        points.append(Point3D("H", -1.7, 1.5, 5.2, dot=False, label=""))
        segments.append(Segment("L", "H", dashed=True))
        at_p = Angle(
            vertex="L", a="H", b="P", label=theta, radius=34, label_offset=(-16, 2)
        )
    given = _bw_deg_text(p["given_w"], conv)
    if p["at_w"] == "obtuse_at_w":
        at_w = Angle(vertex="W", a="L", b="Q", label=given, radius=22)
    else:
        at_w = Angle(vertex="Q", a="K", b="W", label=given, radius=40)
    scene = Scene3D(
        points=points,
        faces=[
            Face(("P", "Q", "K"), fill="#d97706", opacity=0.13),  # the ground
            Face(("K", "Q", "L"), fill="#3b82f6", opacity=0.09),  # upright KQL
        ],
        segments=segments,
        angles=[
            Angle(vertex="K", a="L", b="Q", right=True),
            Angle(vertex="K", a="P", b="Q", label=_bw_deg_text(p["angle_k"], conv)),
            at_p,
            at_w,
        ],
        view=View(azimuth_deg=25.0, elevation_deg=35.0),
        width=380,
        height=300,
        pad=48,
    )
    return _render_scene3d(scene)


_BW_AT_P = {
    "elevation": "The angle of elevation of $L$ from $P$ is ${t}$.",
    "depression": "The angle of depression from $L$ to $P$ is ${t}$.",
}
_BW_AT_W = {
    "obtuse_at_w": r"$L\hat{{W}}Q = {g}$.",
    "elevation_of_w": "The angle of elevation of $W$ from $Q$ is ${g}$.",
}


def _bw_deg(x, conv: Conventions) -> str:
    return rf"{_bw_num(x, conv)}^\circ"


@registers(building_worker)
def template_building_worker(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2024 Nov P2 Q8: a building KL, observers P
    and Q on the ground, a worker at W on KL. PK by tan (1 of 2 engine-graded);
    LW by the cosine rule's quadratic, tan and a difference (1 of 7)."""
    p = params
    return ProblemCard(
        instruction=(
            rf"$KL$ is a vertical building with its foot $K$ and its top $L$, and "
            rf"$KL = {p['h']}$ m. Two observers stand at $P$ and $Q$, "
            rf"${p['d']}$ m apart, in the same horizontal plane as $K$. A worker "
            r"is at $W$ on $KL$. "
            + _BW_AT_P[p["at_p"]].format(t=_bw_deg(p["theta"], conv))
            + rf" $P\hat{{K}}Q = {_bw_deg(p['angle_k'], conv)}$. "
            + _BW_AT_W[p["at_w"]].format(g=_bw_deg(p["given_w"], conv))
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(BW_PARTS, conv), building_worker, params, detail
        ),
        graph_svg=_building_scene(params, conv),
    )


def _bw_base(p: dict, *, conv: Conventions) -> PartText:
    t = _bw_deg(p["theta"], conv)
    reason = r"\quad(\text{alt. }\angle\text{s})" if p["at_p"] == "depression" else ""
    return PartText(
        "How far is $P$ from $K$?",
        [
            MemoLine(
                rf"\tan {t} = \dfrac{{KL}}{{PK}} = \dfrac{{{p['h']}}}{{PK}}{reason}",
                hand=1,
            ),
            MemoLine(
                rf"PK = \dfrac{{{p['h']}}}{{\tan {t}}} ="
                rf" {_bw_num(p['answer_base'], conv)}"
                r"\text{ m}",
                engine=1,
            ),
        ],
    )


def _bw_signed(x, conv: Conventions) -> str:
    x = sympy.Rational(x)
    return f"{'+' if x >= 0 else '-'} {_bw_num(abs(x), conv)}"


def _bw_below(p: dict, *, conv: Conventions) -> PartText:
    pk, d, k = _bw_num(p["answer_base"], conv), p["d"], _bw_deg(p["angle_k"], conv)
    side, rise = _bw_num(p["side"], conv), _bw_num(p["rise"], conv)
    if p["at_w"] == "obtuse_at_w":
        angle = _bw_deg(p["angle_w"], conv)
        at_w = [
            rf"Q\hat{{W}}K = 180^\circ - {_bw_deg(p['given_w'], conv)} = {angle}"
            r"\quad(\angle\text{s on a straight line})",
            rf"\tan {angle} = \dfrac{{KQ}}{{KW}}:\ KW = \dfrac{{{side}}}"
            rf"{{\tan {angle}}} = {rise}\text{{ m}}",
        ]
    else:
        phi = _bw_deg(p["given_w"], conv)
        at_w = [
            rf"W\hat{{Q}}K = {phi},\ W\hat{{K}}Q = 90^\circ",
            rf"\tan {phi} = \dfrac{{KW}}{{KQ}}:\ KW = {side}\tan {phi} = {rise}"
            r"\text{ m}",
        ]
    return PartText(
        "Find $LW$, how far the worker is below the top.",
        # by hand, a mark a line; the engine grades LW
        _ticked(
            [
                r"PQ^2 = KQ^2 + PK^2 - 2(KQ)(PK)\cos P\hat{K}Q"
                r"\quad(\text{cosine rule})",
                rf"{d}^2 = x^2 + {pk}^2 - 2x({pk})\cos {k}",
                rf"x^2 {_bw_signed(p['b'], conv)}x {_bw_signed(p['c'], conv)} = 0",
                rf"KQ = x = {side}\text{{ m}}\quad(x > 0)",
                *at_w,
                rf"LW = {p['h']} - {rise} = {_bw_num(p['answer_below'], conv)}\text{{"
                rf" m}}",
            ],
            {i: (0, 1) for i in range(6)} | {6: (1, 0)},
        ),
    )


BW_PARTS = (
    PartSpec("base", _bw_base, default_marks=2),
    PartSpec("below", _bw_below, default_marks=7),
)


MAA_PARTS = (
    PartSpec("side", _maa_side, default_marks=2),
    PartSpec("show", _maa_show, default_marks=2),
    PartSpec("angle", _maa_angle, default_marks=3),
)


# ── one ratio, sin 2θ and a reduction past 360° (2023 Nov P2 Q5.1) ─────────────

_S, _C = sympy.symbols("S C")
_RATIO_TEX = {_S: r"\sin\theta", _C: r"\cos\theta"}


def _ratio_expr_tex(expr) -> str:
    """±S or ±C as ±sin θ or ±cos θ."""
    return sympy.latex(expr, symbol_names=_RATIO_TEX)


def _angle_tex(base: int, sign: int) -> str:
    if base == 0:
        return r"\theta" if sign > 0 else r"-\theta"
    return rf"{base}^\circ {'+' if sign > 0 else '-'} \theta"


@registers(ratio_double_reduction)
def template_ratio_double_reduction(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2023 Nov P2 Q5.1: sin θ or cos θ given on an
    interval; the other ratio, sin 2θ and a ratio of an angle past 360°. All 9
    marks are engine-graded on the exact value."""
    lo, hi = params["lo"], params["hi"]
    return ProblemCard(
        instruction=(
            rf"Given: $\{params['fn']}\theta = {sympy.latex(params['value'])}$, "
            rf"where $\theta \in ({_deg(lo)};\ {_deg(hi)})$. Without using a "
            "calculator, determine the value of each of the following."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(RDR_PARTS, ratio_double_reduction, params, detail),
    )


def _rdr_other(p: dict) -> PartText:
    res = rdr_model(p).results()
    fn, value = p["fn"], p["value"]
    other = "cos" if fn == "sin" else "sin"
    q = res["quad"]
    sq = 1 - value**2
    rel = "<" if res["answer_other"] < 0 else ">"
    return PartText(
        rf"$\{other}\theta$",
        [
            rf"\theta \in ({_deg(p['lo'])};\ {_deg(p['hi'])}) \text{{ and }} "
            rf"\{fn}\theta {'<' if value < 0 else '>'} 0, \text{{ so }} \theta "
            rf"\text{{ is in quadrant {q}, where }} \{other}\theta {rel} 0",
            rf"\{other}^2\theta = 1 - \{fn}^2\theta = 1 - {sympy.latex(value**2)}"
            rf" = {sympy.latex(sq)}",
            MemoLine(
                rf"\{other}\theta = {_root_tex(sq, res['answer_other'] < 0)}"
                rf"{sympy.latex(res['answer_other'])}",
                engine=3,
            ),
        ],
    )


def _root_tex(sq, negative: bool) -> str:
    """±√n/q followed by "=", when n has a square factor to take out (√48/7 before
    4√3/7); nothing when the root is already simplest or whole."""
    n, q = sympy.fraction(sq)
    if not isinstance(sympy.sqrt(n), sympy.Mul):  # whole, or already simplest
        return ""
    den = sympy.sqrt(q)  # q is a square: the given ratio's denominator squared
    return rf"{'-' if negative else ''}\frac{{\sqrt{{{n}}}}}{{{den}}} = "


def _rdr_double(p: dict) -> PartText:
    res = rdr_model(p).results()
    s, c = (
        (p["value"], res["answer_other"])
        if p["fn"] == "sin"
        else (res["answer_other"], p["value"])
    )
    return PartText(
        r"$\sin 2\theta$",
        [
            r"\sin 2\theta = 2\sin\theta\cos\theta",
            MemoLine(
                rf"= 2\left({sympy.latex(s)}\right)\left({sympy.latex(c)}\right) "
                rf"= {sympy.latex(res['answer_double'])}",
                engine=3,
            ),
        ],
    )


def _rdr_reduce(p: dict) -> PartText:
    res = rdr_model(p).results()
    fn, base, sign, base0 = p["red_fn"], p["base"], p["sign"], res["base0"]
    turns = (base - base0) // 360
    ratio = reduce_quarter(fn, base0, sign, _S, _C)
    lhs = rf"\{fn}({_angle_tex(base, sign)})"
    whole = r"360^\circ" if turns == 1 else rf"{turns}(360^\circ)"
    pm = "+" if sign > 0 else "-"
    through = (
        rf"{whole} + {base0}^\circ {pm} \theta" if base0 else rf"{whole} {pm} \theta"
    )
    return PartText(
        rf"${lhs}$",
        [
            rf"{lhs} = \{fn}({through})"
            + (
                ""
                if base0 == 0 and sign > 0
                else rf" = \{fn}({_angle_tex(base0, sign)})"
            ),
            MemoLine(
                rf"= {_ratio_expr_tex(ratio)} = {sympy.latex(res['answer_reduce'])}",
                engine=3,
            ),
        ],
    )


RDR_PARTS = (
    PartSpec("other", _rdr_other, default_marks=3, suffix="1"),
    PartSpec("double", _rdr_double, default_marks=3, suffix="2"),
    PartSpec("reduce", _rdr_reduce, default_marks=3, suffix="3"),
)


# ── a quotient identity, where it is undefined, its minimum (2023 Nov P2 Q5.2) ──


def _qi_bits(p: dict) -> dict:
    """The quotient's pieces as LaTeX: the ratio r, the other o, the numerator,
    the denominator and the simplified form 1 ∓ r."""
    r = rf"\{p['ratio']} x"
    o_fn = "cos" if p["ratio"] == "sin" else "sin"
    o4, prod = rf"\{o_fn}^4 x", r"\sin^2 x\cos^2 x"
    num = f"{o4} + {prod}" if p["order"] == "quartic_first" else f"{prod} + {o4}"
    plus = p["den_sign"] > 0
    return {
        "r": r,
        "o2": rf"\{o_fn}^2 x",
        "r2": rf"\{p['ratio']}^2 x",
        "num": num,
        "den": f"1 {'+' if plus else '-'} {r}",
        "simp": f"1 {'-' if plus else '+'} {r}",
    }


def _qi_quotient(p: dict) -> str:
    b = _qi_bits(p)
    return rf"\dfrac{{{b['num']}}}{{{b['den']}}}"


@registers(quotient_identity)
def template_quotient_identity(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2023 Nov P2 Q5.2: a quotient that simplifies
    to 1 ∓ sin x or 1 ∓ cos x. The proof (4) is hand-marked; where it is undefined
    (2) and its minimum (2) are engine-graded."""
    return ProblemCard(
        instruction="Consider the expression",
        display_math=_qi_quotient(params),
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(QI_PARTS, conv), quotient_identity, params, detail
        ),
    )


def _qi_prove(p: dict, *, conv: Conventions) -> PartText:
    b = _qi_bits(p)
    den = b["den"]
    return PartText(
        f"Prove that the expression is equal to ${b['simp']}$.",
        [
            rf"\text{{LHS}} = {_qi_quotient(p)}",
            # by hand, a mark a line: the common factor, the square identity
            # twice, the difference of squares
            MemoLine(rf"= \dfrac{{{b['o2']}({b['o2']} + {b['r2']})}}{{{den}}}", hand=1),
            MemoLine(
                rf"= \dfrac{{{b['o2']}}}{{{den}}} \quad ({b['o2']} + {b['r2']} = 1)",
                hand=1,
            ),
            MemoLine(rf"= \dfrac{{1 - {b['r2']}}}{{{den}}}", hand=1),
            MemoLine(rf"= \dfrac{{({b['simp']})({den})}}{{{den}}}", hand=1),
            rf"= {b['simp']} = \text{{RHS}}",
        ],
    )


def _qi_undefined(p: dict, *, conv: Conventions) -> PartText:
    b = _qi_bits(p)
    zero = int(p["zero"])
    return PartText(
        rf"For which value(s) of $x \in [{_deg(p['lo'])};\ {_deg(p['hi'])}]$ is "
        "the expression undefined?",
        [
            f"{b['den']} = 0",
            f"{b['r']} = {zero}",
            MemoLine(rf"x = {_degs(p['answer_undefined'])}", engine=2),
        ],
    )


def _qi_minimum(p: dict, *, conv: Conventions) -> PartText:
    b = _qi_bits(p)
    q = p["q"]
    tail = "" if q == 0 else rf" {'+' if q > 0 else '-'} {abs(q)}"
    end = -int(p["zero"])
    return PartText(
        rf"Write down the minimum value of $y = {_qi_quotient(p)}{tail}$.",
        [
            rf"y = {b['simp']}{tail}, \text{{ and }} -1 {conv.le} {b['r']} {conv.le} 1",
            rf"\text{{least at }} {b['r']} = {end} \text{{, where }} {b['den']} \ne 0",
            MemoLine(
                rf"\text{{minimum}} = 0{tail} = {sympy.latex(p['answer_min'])}"
                if q
                else r"\text{minimum} = 0",
                engine=2,
            ),
        ],
    )


# ── derive sin(A ± B), then a general solution with it (2023 Nov P2 Q5.3) ────────


def _x_term(c) -> str:
    return {1: "x", -1: "-x"}.get(int(c), f"{c}x")


def _lin_tex(expr, const_first: bool = False) -> str:
    """c·x + d in degrees: 48° − x, 90° − 2x, 3x − 129°, 2x."""
    c, d = expr.coeff(_SCE_X), expr.subs(_SCE_X, 0)
    if d == 0:
        return _x_term(c)
    if c == 0:
        return _deg(d)
    if const_first:
        sign = "+" if c > 0 else "-"
        return rf"{_deg(d)} {sign} {_x_term(abs(c))}"
    sign = "+" if d > 0 else "-"
    return rf"{_x_term(c)} {sign} {_deg(abs(d))}"


def _sce_sides(p: dict) -> tuple[str, str]:
    """The equation's two sides as printed."""
    a = _deg(p["a"])
    if p["a_first"]:
        pm = "+" if p["op"] > 0 else "-"
        left = rf"\sin {a}\cos x {pm} \cos {a}\sin x"
    else:
        left = rf"\sin x\cos {a} - \cos x\sin {a}"
    return left, rf"\{p['rhs']} 2x"


def _sce_formula(op: int) -> tuple[str, str]:
    pm = "+" if op > 0 else "-"
    return rf"\sin(A {pm} B)", rf"\sin A\cos B {pm} \cos A\sin B"


@registers(sine_compound_equation)
def template_sine_compound_equation(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2023 Nov P2 Q5.3: derive sin(A ∓ B) from
    cos(A − B), then a general solution with it. Both parts are hand-marked."""
    return ProblemCard(
        instruction=(r"Given: $\cos(A - B) = \cos A\cos B + \sin A\sin B$."),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(SCE_PARTS, sine_compound_equation, params, detail),
    )


def _sce_derive(p: dict) -> PartText:
    lhs, rhs = _sce_formula(p["op"])
    if p["op"] < 0:
        steps = [
            r"\sin(A - B) = \cos\left(90^\circ - (A - B)\right)",
            r"= \cos\left((90^\circ - A) - (-B)\right)",
            r"= \cos(90^\circ - A)\cos(-B) + \sin(90^\circ - A)\sin(-B)",
            r"= \sin A\cos B + \cos A(-\sin B)",
            r"= \sin A\cos B - \cos A\sin B",
        ]
    else:
        steps = [
            r"\sin(A + B) = \cos\left(90^\circ - (A + B)\right)",
            r"= \cos\left((90^\circ - A) - B\right)",
            r"= \cos(90^\circ - A)\cos B + \sin(90^\circ - A)\sin B",
            r"= \sin A\cos B + \cos A\sin B",
        ]
    return PartText(
        f"Use this identity to deduce that ${lhs} = {rhs}$.",
        # by hand: the co-ratio, the expansion, the reduction
        _ticked(steps, {0: (0, 1), 2: (0, 1), 3: (0, 1)}),
    )


def _sce_general(p: dict) -> PartText:
    left, right = _sce_sides(p)
    u = rf"\sin({_lin_tex(p['u'], const_first=p['a_first'])})"
    v = rf"\sin({_lin_tex(p['v'], const_first=True)})"
    vt = _lin_tex(p["v"], const_first=True)
    ut = _lin_tex(p["u"], const_first=p["a_first"])
    k360 = r"k \cdot 360^\circ"
    # by hand: the compound angle; the co-ratio (or, with sin 2x already on
    # the right, the equation it gives); the two cases; a solution each
    cos = p["rhs"] == "cos"
    steps = [MemoLine(rf"{left} = {u}", hand=1)]
    if cos:
        steps.append(MemoLine(rf"\cos 2x = {v}", hand=1))
    steps += [
        MemoLine(rf"{u} = {v}", hand=int(not cos)),
        MemoLine(
            rf"{ut} = {vt} + {k360} \quad \text{{or}} \quad "
            rf"{ut} = 180^\circ - ({vt}) + {k360}",
            hand=1,
        ),
        # a line per case, as the memo gives each its marks; then both together
        *(
            MemoLine(
                rf"{_lin_tex(p[c])} = {k360}, \text{{ so }} x = {_deg(p[b])} + k \cdot "
                rf"{_deg(p[t])}",
                hand=1,
            )
            for c, b, t in (
                ("case1", "base1", "period1"),
                ("case2", "base2", "period2"),
            )
        ),
        rf"x = {_deg(p['base1'])} + k \cdot {_deg(p['period1'])} \quad \text{{or}}"
        rf" \quad x = {_deg(p['base2'])} + k \cdot {_deg(p['period2'])},"
        r"\ k \in \mathbb{Z}",
    ]
    return PartText(
        f"Hence, or otherwise, find the general solution of ${left} = {right}$.",
        steps,
    )


SCE_PARTS = (
    PartSpec("derive", _sce_derive, default_marks=3, suffix="1"),
    PartSpec("general", _sce_general, default_marks=5, suffix="2"),
)


QI_PARTS = (
    PartSpec("prove", _qi_prove, default_marks=4, suffix="1"),
    PartSpec("undefined", _qi_undefined, default_marks=2, suffix="2"),
    PartSpec("minimum", _qi_minimum, default_marks=2, suffix="3"),
)


# ── f 3x ± f x over 1 ± cos 2x or a second sum, to one ratio (2023 Nov P2 Q5.4) ──

# the letters of trig_ratios, as LaTeX; S2 can be printed as its expansion
_TAQ_TEX = {_TAQ_S2: r"\sin 2x", _TAQ_C2: r"\cos 2x", _TAQ_S: r"\sin x"}
_TAQ_TEX[_TAQ_C] = r"\cos x"


def _taq_signed(terms) -> str:
    """[(sign, tex), …] joined: a − b + c, a leading − kept."""
    out = ""
    for i, (s, t) in enumerate(terms):
        out += ("-" if s < 0 else "") if i == 0 else (" - " if s < 0 else " + ")
        out += t
    return out


def _taq_ordered(lead, other, lead_first: bool) -> list:
    return [lead, other] if lead_first else [other, lead]


def _taq_mono(e, expand_s2: bool = False) -> str:
    """A monomial in the letters as LaTeX: 2\\sin 2x\\cos x, -2\\sin^2 x, 1."""
    k, rest = sympy.Mul(e).as_coeff_Mul()
    powers = rest.as_powers_dict() if rest != 1 else {}
    body = ""
    for letter in (_TAQ_S2, _TAQ_C2, _TAQ_S, _TAQ_C):
        n = powers.get(letter, 0)
        if not n:
            continue
        if letter == _TAQ_S2 and expand_s2:
            body += r"(2\sin x\cos x)" if n == 1 else rf"(2\sin x\cos x)^{n}"
            continue
        tex = _TAQ_TEX[letter]
        body += tex if n == 1 else tex.replace(" ", f"^{n} ", 1)
    if not body:
        return sympy.latex(k)
    return {1: "", -1: "-"}.get(int(k), sympy.latex(k)) + body


def _taq_frac(q, expand_s2: bool = False) -> str:
    n, d = sympy.fraction(sympy.factor_terms(q))
    if d == 1:
        return _taq_mono(n, expand_s2)
    neg = sympy.Mul(n).as_coeff_Mul()[0] < 0
    top = _taq_mono(-n if neg else n, expand_s2)
    return ("-" if neg else "") + rf"\dfrac{{{top}}}{{{_taq_mono(d, expand_s2)}}}"


def _taq_sum_side(fn: str, s3: int, s1: int, lead_first: bool) -> dict:
    """f 3x ± f x as printed, and about 2x: rewritten and expanded."""
    lead = (s3, rf"\{fn} 3x")
    other = (s1, rf"\{fn} x")
    plus, minus = (rf"\{fn}(2x + x)", rf"\{fn}(2x - x)")
    split = {lead[1]: (s3, plus), other[1]: (s1, minus)}
    expand = {
        "sin": {
            plus: ((1, r"\sin 2x\cos x"), (1, r"\cos 2x\sin x")),
            minus: ((1, r"\sin 2x\cos x"), (-1, r"\cos 2x\sin x")),
        },
        "cos": {
            plus: ((1, r"\cos 2x\cos x"), (-1, r"\sin 2x\sin x")),
            minus: ((1, r"\cos 2x\cos x"), (1, r"\sin 2x\sin x")),
        },
    }[fn]
    order = _taq_ordered(lead, other, lead_first)
    four = [
        (s * t_sign, t_tex)
        for _, tex in order
        for s, arg in (split[tex],)
        for t_sign, t_tex in expand[arg]
    ]
    return {
        "print": _taq_signed(order),
        "split": _taq_signed([split[tex] for _, tex in order]),
        "four": _taq_signed(four),
    }


def _taq_double_side(s2: int, s0: int, lead_first: bool) -> dict:
    """s2·cos 2x + s0 as printed, and with cos 2x written so the 1 cancels."""
    cos2 = r"2\cos^2 x - 1" if s2 == s0 else r"1 - 2\sin^2 x"
    sub = cos2 if s2 > 0 else rf"({cos2})"
    order = _taq_ordered((s2, r"\cos 2x"), (s0, "1"), lead_first)
    subbed = [(s2, sub) if t == r"\cos 2x" else (s, t) for s, t in order]
    return {"print": _taq_signed(order), "sub": _taq_signed(subbed)}


def _taq_sides(p: dict) -> tuple[dict, dict]:
    num = _taq_sum_side(*p["num"], p["num_lead_first"])
    den = p["den"]
    if den[0] == "double":
        return num, _taq_double_side(den[1], den[2], p["den_lead_first"])
    return num, _taq_sum_side(*den[1:], p["den_lead_first"])


def _taq_expr(p: dict) -> str:
    num, den = _taq_sides(p)
    return rf"\dfrac{{{num['print']}}}{{{den['print']}}}"


@registers(triple_angle_quotient)
def template_triple_angle_quotient(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """2023 Nov P2 Q5.4: f 3x ± f x over 1 ± cos 2x (or a second such sum), to a
    single ratio. The memo writes 3x and x about 2x, makes cos 2x cancel the
    constant, then sin 2x = 2 sin x cos x; the answer (1) is engine-graded under
    the single-ratio form gate, the working (5) is hand-marked."""
    p = params
    num, den = _taq_sides(p)
    num_c, den_c = _taq_mono(p["num_c"]), _taq_mono(p["den_c"])
    if "four" in den:
        den_line = rf"{den['print']} = {den['split']} = {den_c}"
    else:
        den_line = rf"{den['print']} = {den['sub']} = {den_c}"
    raw = rf"\dfrac{{{num_c}}}{{{den_c}}}"
    if p["q_sub"] != p["q"]:  # sin 2x opened up, before cancelling
        then = rf"\dfrac{{{_taq_mono(p['num_c'], True)}}}{{{den_c}}}"
    else:
        then = _taq_frac(p["q"])
    # by hand, a mark a line: the split, the expansion, the denominator, the
    # quotient, the double angle; the engine grades the ratio
    steps = [
        MemoLine(rf"{num['print']} = {num['split']}", hand=1),
        MemoLine(rf"= {num['four']} = {num_c}", hand=1),
        MemoLine(den_line, hand=1),
        MemoLine(rf"\text{{expression}} = {raw}", hand=1),
        MemoLine(f"= {then}", hand=1),
        MemoLine(f"= {_taq_answer(p['answer'])}", engine=1),
    ]
    return ProblemCard(
        instruction="Simplify to a single trigonometric ratio:",
        display_math=_taq_expr(p),
        worked_steps=steps if detail == "full" else steps[-1:],
    )


def _taq_answer(a) -> str:
    k, ratio = a.as_coeff_Mul()
    arg = "2x" if ratio.args[0] != _SCE_X else "x"
    name = type(ratio).__name__
    return {1: "", -1: "-"}.get(int(k), sympy.latex(k)) + rf"\{name} {arg}"


# ── a point on the terminal arm, a double and a compound angle (2024 Nov P2 Q5.1)


def _terminal_arm_svg(x: int, y: int) -> str:
    """O, the arm OP to P(x; y), and A's arc from the positive x-axis turning
    anticlockwise to OP. No ticks: the coordinates are on P."""
    reach = max(abs(x), abs(y)) * 1.45
    turn = math.degrees(math.atan2(y, x)) % 360
    arc_r = reach * 0.22
    arc = tuple(
        (
            arc_r * math.cos(math.radians(turn * i / 40)),
            arc_r * math.sin(math.radians(turn * i / 40)),
        )
        for i in range(41)
    )
    mid = math.radians(turn / 2)
    scene = CartesianScene(
        x_min=-reach,
        x_max=reach,
        y_min=-reach,
        y_max=reach,
        items=(
            Polyline(points=((0, 0), (x, y)), color="#2563EB"),
            Polyline(points=arc, color="#DC2626", width=1.5),
            Label(
                arc_r * 1.45 * math.cos(mid),
                arc_r * 1.45 * math.sin(mid),
                "A",
                color="#DC2626",
                italic=True,
            ),
            Label(-reach * 0.06, -reach * 0.09, "O", color="#111827"),
            CartPoint(x, y, label=f"P({x}; {y})"),
        ),
        equal_aspect=True,
    )
    return render_scene(scene, width=300, height=300)


def _tac_ratios(p: dict, res: dict) -> tuple:
    """(sin A, cos A, sin B, cos B) as the model holds them."""
    a1, a2 = res["answer_ratio"], res["other_a"]
    sa, ca = (a1, a2) if p["fn1"] == "sin" else (a2, a1)
    b1, b2 = p["value_b"], res["other_b"]
    sb, cb = (b1, b2) if p["fn_b"] == "sin" else (b2, b1)
    return sa, ca, sb, cb


@registers(terminal_arm_compound)
def template_terminal_arm_compound(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2024 Nov P2 Q5.1: P(x; y) drawn on the
    terminal arm of A; a ratio of A, a double angle of A, then a compound angle
    with B given by one ratio and an interval. All 8 marks are engine-graded on the
    exact value."""
    return ProblemCard(
        instruction=(
            rf"In the diagram, $P({params['x']};\ {params['y']})$ lies on the "
            r"terminal arm of the angle $A$, measured anticlockwise from the "
            r"positive $x$-axis. Without using a calculator, determine the value of "
            "each of the following."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(TAC_PARTS, terminal_arm_compound, params, detail),
        graph_svg=_terminal_arm_svg(params["x"], params["y"]),
    )


def _tac_ratio(p: dict) -> PartText:
    res = tac_model(p).results()
    fn, x, y = p["fn1"], p["x"], p["y"]
    side = "y" if fn == "sin" else "x"
    return PartText(
        rf"$\{fn} A$",
        [
            rf"r = \sqrt{{({x})^2 + ({y})^2}} = {res['r']}",
            MemoLine(
                rf"\{fn} A = \frac{{{side}}}{{r}} = {sympy.latex(res['answer_ratio'])}",
                engine=2,
            ),
        ],
    )


def _tac_double(p: dict) -> PartText:
    res = tac_model(p).results()
    sa, ca, _, _ = _tac_ratios(p, res)
    other = "cos" if p["fn1"] == "sin" else "sin"
    first = rf"\{other} A = {sympy.latex(res['other_a'])}"
    if p["dbl"] == "cos":
        steps = [
            first,
            r"\cos 2A = \cos^2 A - \sin^2 A",
            MemoLine.of(  # the substitution, then the answer
                Ticked(
                    rf"= \left({sympy.latex(ca)}\right)^2 "
                    rf"- \left({sympy.latex(sa)}\right)^2",
                    engine=1,
                ),
                Ticked(rf" = {sympy.latex(res['answer_double'])}", engine=1),
            ),
        ]
    else:
        steps = [
            first,
            r"\sin 2A = 2\sin A\cos A",
            MemoLine.of(  # the substitution, then the answer
                Ticked(
                    rf"= 2\left({sympy.latex(sa)}\right)\left({sympy.latex(ca)}\right)",
                    engine=1,
                ),
                Ticked(rf" = {sympy.latex(res['answer_double'])}", engine=1),
            ),
        ]
    return PartText(rf"$\{p['dbl']} 2A$", steps)


def _tac_compound(p: dict) -> PartText:
    res = tac_model(p).results()
    sa, ca, sb, cb = _tac_ratios(p, res)
    fn_b, vb, lo, hi = p["fn_b"], p["value_b"], p["lo"], p["hi"]
    other_b = "cos" if fn_b == "sin" else "sin"
    q = res["quad_b"]
    pm = "+" if p["op"] > 0 else "-"
    mp = "-" if p["op"] > 0 else "+"
    comp = p["comp_fn"]
    L = sympy.latex
    if comp == "sin":
        rule = rf"\sin(A {pm} B) = \sin A\cos B {pm} \cos A\sin B"
        sub = rf"= ({L(sa)})({L(cb)}) {pm} ({L(ca)})({L(sb)})"
    else:
        rule = rf"\cos(A {pm} B) = \cos A\cos B {mp} \sin A\sin B"
        sub = rf"= ({L(ca)})({L(cb)}) {mp} ({L(sa)})({L(sb)})"
    return PartText(
        rf"$\{comp}(A {pm} B)$, given that $\{fn_b} B = {L(vb)}$ and "
        rf"${lo}^\circ < B < {hi}^\circ$",
        [
            rf"\{fn_b} B {'<' if vb < 0 else '>'} 0 \text{{ on }} "
            rf"({lo}^\circ;\ {hi}^\circ) \text{{ only in quadrant {q}}}",
            rf"\{other_b} B = {L(res['other_b'])}",
            rule,
            MemoLine(rf"{sub} = {L(res['answer_compound'])}", engine=4),
        ],
    )


TAC_PARTS = (
    PartSpec("ratio", _tac_ratio, default_marks=2, suffix="1"),
    PartSpec("double", _tac_double, default_marks=2, suffix="2"),
    PartSpec("compound", _tac_compound, default_marks=4, suffix="3"),
)


# ── a double angle in disguise: its max or min, and where (2024 Nov P2 Q6.3)


def _dae_g_tex(p: dict) -> str:
    """g(x) as printed: the double angle hidden in sin²x, cos²x or sin x cos x."""
    c, k, form = p["c"], p["k"], p["form"]
    if form == "sin_sq":
        top = rf"{c} {'-' if c > 0 else '+'} {abs(2 * c)}\sin^2 x"
    elif form == "cos_sq":
        top = rf"{2 * c}\cos^2 x {'-' if c > 0 else '+'} {abs(c)}"
    else:
        top = rf"{2 * c}\sin x\cos x"
    return rf"\dfrac{{{top}}}{{{k}}}"


def _dae_word(p: dict) -> str:
    return "maximum" if p["which"] == "max" else "minimum"


def _dae_interval(p: dict) -> str:
    left = "(" if p["lo_open"] else "["
    right = ")" if p["hi_open"] else "]"
    return rf"{left}{_deg(p['lo'])};\ {_deg(p['hi'])}{right}"


@registers(double_angle_extreme)
def template_double_angle_extreme(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2024 Nov P2 Q6.3: g(x) with a double angle
    in disguise; its maximum or minimum value, then the smallest x in an interval
    where g takes it. All 4 marks are engine-graded."""
    return ProblemCard(
        instruction=rf"Given: $g(x) = {_dae_g_tex(params)}$.",
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(DAE_PARTS, conv), double_angle_extreme, params, detail
        ),
    )


def _dae_value(p: dict, *, conv: Conventions) -> PartText:
    res = dae_model(p).results()
    c, k, form, fn2 = p["c"], p["k"], p["form"], res["fn2"]
    inner = {
        "sin_sq": r"1 - 2\sin^2 x",
        "cos_sq": r"2\cos^2 x - 1",
        "sin_cos": r"2\sin x\cos x",
    }[form]
    L = sympy.latex
    amp = res["amp"]
    top = (which := p["which"]) == "max"
    edge = 1 if top == (amp > 0) else -1
    coeff = {1: "", -1: "-"}.get(amp, L(amp))
    return PartText(
        rf"Determine the {_dae_word(p)} value of $g$.",
        [
            rf"g(x) = \frac{{{c}({inner})}}{{{k}}} = {coeff}\{fn2} 2x",
            rf"-1 {conv.le} \{fn2} 2x {conv.le} 1",
            MemoLine(
                rf"\text{{{which} }} g = {L(res['amp'])}({edge}) "
                rf"= {L(res['answer_value'])}",
                engine=3,
            ),
        ],
    )


def _dae_x(p: dict, *, conv: Conventions) -> PartText:
    res = dae_model(p).results()
    fn2, amp, x = res["fn2"], res["amp"], res["answer_x"]
    edge = 1 if (p["which"] == "max") == (amp > 0) else -1
    first = x % 180
    return PartText(
        rf"Hence, determine the smallest value of $x \in {_dae_interval(p)}$ for "
        rf"which $g$ takes its {_dae_word(p)} value.",
        [
            rf"\{fn2} 2x = {edge}",
            rf"2x = {_deg(2 * first)} + k \cdot 360^\circ,\ k \in \mathbb{{Z}}",
            rf"x = {_deg(first)} + k \cdot 180^\circ",
            MemoLine(rf"x \in {_dae_interval(p)}:\ x = {_deg(x)}", engine=1),
        ],
    )


DAE_PARTS = (
    PartSpec("value", _dae_value, default_marks=3, suffix="1"),
    PartSpec("x", _dae_x, default_marks=1, suffix="2"),
)


# ── a double angle of a shifted half-angle, in terms of p (2024 Nov P2 Q5.2)


def _dip_theta(sign: int, shift: int) -> str:
    """θ as printed: α/2 ± s°, or s° − α/2."""
    half = r"\frac{\alpha}{2}"
    if sign > 0:
        return rf"{half} {'+' if shift > 0 else '-'} {abs(shift)}^\circ"
    return rf"{shift}^\circ - {half}"


def _dip_two_theta(sign: int, base: int) -> str:
    """2θ: α ± 2s°, or 2s° − α."""
    if sign > 0:
        return rf"\alpha {'+' if base > 0 else '-'} {abs(base)}^\circ"
    return rf"{base}^\circ - \alpha"


def _dip_over(top: str, k: int) -> str:
    # \dfrac: the memo prints inline, and α/2 nests inside this fraction
    return top if k == 1 else rf"\dfrac{{{top}}}{{{k}}}"


@registers(double_angle_in_p)
def template_double_angle_in_p(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for 2024 Nov P2 Q5.2: given sin α or cos α as p, an expression in
    a shifted half of α, in terms of p. All 4 marks engine-graded; the memo is the
    double angle, the reduction and the substitution."""
    res = dip_model(params).results()
    k, form, given, fn2 = params["k"], params["form"], params["given"], res["fn2"]
    th = rf"\left({_dip_theta(params['sign'], params['shift'])}\right)"
    expr = {
        "sin_cos": rf"\cos{th}\sin{th}",
        "diff_sq": rf"\cos^2{th} - \sin^2{th}",
        "sin_sq": rf"1 - 2\sin^2{th}",
        "cos_sq": rf"2\cos^2{th} - 1",
    }[form]
    two = rf"\{fn2}\left({_dip_two_theta(params['sign'], res['base'])}\right)"
    red = res["reduced"]
    red_tex = rf"{'-' if red.could_extract_minus_sign() else ''}\{given}\alpha"
    steps = []
    if form == "sin_cos":
        steps.append(_dip_over(rf"2\cos{th}\sin{th}", 2 * k))
        k2 = 2 * k
    else:
        k2 = k
    steps += [
        _dip_over(two, k2),
        _dip_over(red_tex, k2),
        sympy.latex(res["answer"]),
    ]
    return ProblemCard(
        instruction=(
            rf"If $\{given}\alpha = p$, express the following in terms of $p$, "
            "without using a calculator:"
        ),
        display_math=_dip_over(expr, k),
        worked_steps=[_dip_over(expr, k)]
        + ["= " + s for s in steps[:-1]]
        + [MemoLine("= " + steps[-1], engine=4)],
    )


# ── √(quadratic in sin x or cos x) = d on an interval (2024 Nov P2 Q6.2) ─────────


_RTQ_AXIS = {("sin", 1): 90, ("sin", -1): 270, ("cos", 1): 0, ("cos", -1): 180}


def _rtq_angle(x, conv: Conventions) -> str:
    """A solution as the memo prints it: whole degrees exactly, else 2 places."""
    return _deg(x) if x == int(x) else rf"{conv.dp2tex(float(x))}^\circ"


def _rtq_term(c: int, body: str, first: bool) -> str:
    sign = ("-" if c < 0 else "") if first else (" - " if c < 0 else " + ")
    mag = abs(c)
    return sign + (body if mag == 1 and body else f"{mag}{body}")


def _rtq_red_tex(red) -> str:
    fn, base, sign = red
    x = "x" if sign > 0 else "-x"
    arg = x if base == 0 else rf"{base}^\circ {'+' if sign > 0 else '-'} x"
    return rf"\{fn}({arg})"


def _rtq_value(v) -> str:
    if v.q == 1:
        return str(v.p)
    return rf"{'-' if v < 0 else ''}\frac{{{abs(v.p)}}}{{{v.q}}}"


def _rtq_factor(v, r: str) -> str:
    """(q·r − p) for the root p/q."""
    lead = "" if v.q == 1 else str(v.q)
    return rf"({lead}{r} {'-' if v > 0 else '+'} {abs(v.p)})"


def _rtq_interval(p: dict) -> str:
    lo, hi, closed = p["interval"]
    left, right = ("[", "]") if closed else ("(", ")")
    return rf"x \in {left}{_deg(lo)};\ {_deg(hi)}{right}"


def _rtq_radicand(p: dict) -> str:
    r = p["ratio"]
    return (
        _rtq_term(p["a"], rf"\{r}^2 x", True)
        + _rtq_term(p["b"], _rtq_red_tex(p["red"]), False)
        + _rtq_term(p["c"], "", False)
    )


@registers(root_trig_quadratic)
def template_root_trig_quadratic(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """2024 Nov P2 Q6.2: f(x) = √(a·r² + b·(a reduction of r) + c) = d, solved on
    an interval. The memo squares, reduces, factorises, rejects a root outside
    [−1; 1] and finds the angles; the solution set (2) is engine-graded, the
    working (4) hand-marked."""
    p = params
    r = rf"\{p['ratio']} x"
    a, b = p["a"], p["b"]
    eps = p["red_value"] / (_TAQ_S if p["ratio"] == "sin" else _TAQ_C)
    lin = int(b * eps)
    k = p["c"] - p["d"] ** 2
    quad = (
        _rtq_term(a, rf"\{p['ratio']}^2 x", True)
        + _rtq_term(lin, r, False)
        + _rtq_term(k, "", False)
    )
    lo, hi, closed = p["interval"]
    roots, kept = p["roots"], p["kept"]
    vals = [rf"{r} = {_rtq_value(v)}" for v in roots]
    out = [v for v in roots if v not in kept]
    if out:
        why = ">" if out[0] > 1 else "<"
        bound = "1" if why == ">" else "-1"
        vals[roots.index(out[0])] += (
            rf"\ \text{{(no solution: }}{_rtq_value(out[0])} {why} {bound}\text{{)}}"
        )
    refs = []
    for v in kept:
        if abs(v) == 1:  # no reference angle: one angle on the axis, each turn
            at = _deg(_RTQ_AXIS[p["ratio"], v])
            refs.append(rf"{r} = {_rtq_value(v)}:\ x = {at} + k \cdot 360^\circ")
        else:
            ref = _rtq_angle(rtq_ref_angle(p["ratio"], v), conv)
            refs.append(rf"{r} = {_rtq_value(v)}:\ \text{{reference angle }} {ref}")
    xs = [rf"x = {_rtq_angle(x, conv)}" for x in p["answer_x"]]
    note = ""
    if p["ratio"] == "cos" and 1 in kept and not closed:
        note = (
            rf"\ \ (\text{{at }} \cos x = 1\text{{, }} x = {_deg(lo)} \text{{ or }} "
            rf"{_deg(hi)}\text{{, outside the interval}})"
        )
    # by hand: squaring, the reduction, the factors, the two values; the
    # engine grades the solutions
    steps = [
        MemoLine(rf"{_rtq_radicand(p)} = {p['d'] ** 2}", hand=1),
        MemoLine(
            rf"{_rtq_red_tex(p['red'])} = {'' if eps > 0 else '-'}{r}:\ \ {quad} = 0",
            hand=1,
        ),
        MemoLine(rf"{_rtq_factor(roots[0], r)}{_rtq_factor(roots[1], r)} = 0", hand=1),
        MemoLine(r" \text{ or } ".join(vals), hand=1),
        r";\ \ ".join(refs),
        _each(xs, r" \text{ or } ", after=note, engine=2),  # a solution each
    ]
    return ProblemCard(
        instruction=(
            rf"Let $f(x) = \sqrt{{{_rtq_radicand(p)}}}$. Find every $x$ with "
            rf"${_rtq_interval(p)}$ for which $f(x) = {p['d']}$."
        ),
        display_math="",
        worked_steps=steps if detail == "full" else steps[-1:],
    )


# ── tan θ = k: a co-function, a double-angle quotient, a compound angle (2025 Nov
# P2 Q5.1)


def _tgk_fraction(p: dict) -> str:
    a = _deg(p["half"])
    den = TGK_DENOMINATORS[p["den_form"]][0].format(a=a)
    return rf"\dfrac{{2\sin {a}\cos {a}}}{{{den}}}"


@registers(tan_given_in_k)
def template_tan_given_in_k(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2025 Nov P2 5.1: tan θ = k for a whole θ;
    three ratios in terms of k, without a calculator. The co-function and the
    quotient are engine-graded; the compound angle is hand-marked."""
    return ProblemCard(
        instruction=(
            rf"It is given that $\tan {_deg(params['theta'])} = k$. Without using a "
            r"calculator, write each of the following in terms of $k$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(TAN_GIVEN_IN_K_PARTS, tan_given_in_k, params, detail),
    )


def _tgk_triangle(p: dict, hand: int = 0) -> list[str]:
    """The reference triangle; ``hand`` ticks on its hypotenuse (Pythagoras)."""
    t, L = _deg(p["theta"]), sympy.latex
    return [
        rf"\tan {t} = \frac{{k}}{{1}}:\ \text{{opposite }} k,\ \text{{adjacent }} 1",
        MemoLine(
            rf"\text{{hypotenuse}} = \sqrt{{k^2 + 1^2}} = {L(p['hyp'])}", hand=hand
        ),
    ]


def _tan_given_in_k_cofunction(p: dict) -> PartText:
    t, c, L = _deg(p["theta"]), _deg(p["cof_angle"]), sympy.latex
    fn = p["cof_fn"]
    co = "cos" if fn == "sin" else "sin"
    return PartText(
        rf"$\{fn} {c}$",
        [
            *_tgk_triangle(p, hand=1),
            rf"\{fn} {c} = \{fn}(90^\circ - {t}) = \{co} {t}",
            MemoLine(rf"= {L(p['ans_cof'])}", engine=1),
        ],
    )


def _tan_given_in_k_quotient(p: dict) -> PartText:
    t, a, L = _deg(p["theta"]), _deg(p["half"]), sympy.latex
    m = p["multiple"]
    form = p["den_form"]
    inner = r"1 - 2\sin^2" if form < 2 else r"2\cos^2"
    tail = "" if form < 2 else " - 1"
    pulled = {0: "-2", 1: "2", 2: "2", 3: "-2"}[form]
    return PartText(
        rf"${_tgk_fraction(p)}$",
        [
            MemoLine(rf"2\sin {a}\cos {a} = \sin(2 \times {a}) = \sin {t}", hand=1),
            MemoLine(
                rf"{TGK_DENOMINATORS[form][0].format(a=a)} = "
                rf"{pulled}({inner} {a}{tail}) = {m}\cos {t}",
                hand=1,
            ),
            # the double angle in the fraction, and the quotient identity
            MemoLine.of(
                Ticked(
                    rf"{_tgk_fraction(p)} = \frac{{\sin {t}}}{{{m}\cos {t}}}", hand=1
                ),
                Ticked(rf" = \frac{{\tan {t}}}{{{m}}}", hand=1),
            ),
            MemoLine(rf"= {L(p['ans_quot'])}", engine=1),
        ],
    )


def _tan_given_in_k_compound(p: dict) -> PartText:
    th, L = p["theta"], sympy.latex
    t, c, angle = _deg(th), _deg(90 - th), _deg(p["comp_angle"])
    big, small = (t, c) if th > 45 else (c, t)
    # sin(big − small) = sin big cos small − cos big sin small; cos(90° − θ) = sin θ
    sq = r"\sin^2" if th > 45 else r"\cos^2"
    other = r"\cos^2" if th > 45 else r"\sin^2"
    sin2 = L(p["sin"] ** 2)
    cos2 = L(p["cos"] ** 2)
    first, second = (sin2, cos2) if th > 45 else (cos2, sin2)
    return PartText(
        rf"$\sin {angle}$",
        [
            *_tgk_triangle(p),
            MemoLine(rf"\sin {angle} = \sin({big} - {small})", hand=1),
            MemoLine(rf"= \sin {big}\cos {small} - \cos {big}\sin {small}", hand=1),
            rf"= {sq} {t} - {other} {t}",
            # the two terms substituted: a hand mark each
            MemoLine.of(Ticked(rf"= {first}", hand=1), Ticked(rf" - {second}", hand=1)),
            rf"= {L(p['ans_comp'])}",
        ],
    )


TAN_GIVEN_IN_K_PARTS = (
    PartSpec("cofunction", _tan_given_in_k_cofunction, default_marks=2),
    PartSpec("quotient", _tan_given_in_k_quotient, default_marks=5),
    PartSpec("compound", _tan_given_in_k_compound, default_marks=4),
)


# ── reductions past a whole turn, then where the root is real (2025 Nov P2 Q5.2)


def _rsr_arg(base: int, sign: int, x: str = "x") -> str:
    bare = x if sign > 0 else f"-{x}"
    return bare if base == 0 else rf"{base}^\circ {'+' if sign > 0 else '-'} {x}"


def _rsr_factor(p: dict, f: str) -> str:
    return rf"\{p[f + '_fn']}({_rsr_arg(p[f + '_base'], p[f + '_sign'])})"


def _rsr_quotient(p: dict) -> str:
    top = _rsr_factor(p, "f1") + _rsr_factor(p, "f2")
    return rf"\dfrac{{{top}}}{{{_rsr_factor(p, 'f3')}}}"


def _rsr_ratio(r) -> str:
    """±S or ±C as ±sin x or ±cos x."""
    name = r"\sin x" if r.has(RSR_S) else r"\cos x"
    return ("-" if r.could_extract_minus_sign() else "") + name


def _rsr_reduction(p: dict, f: str) -> str:
    fn, base, sign = p[f + "_fn"], p[f + "_base"], p[f + "_sign"]
    line = _rsr_factor(p, f)
    rest = base % 360
    if base >= 360 and (rest or sign < 0):  # a whole turn (or two) off first
        line += rf" = \{fn}({_rsr_arg(rest, sign)})"
    return line + rf" = {_rsr_ratio(p['r_' + f])}"


_RSR_CUP = r" \cup "


def _rsr_set(s) -> str:
    """A union of intervals and points in degrees, as {0°} ∪ (a°; b°] ∪ ..."""
    return _RSR_CUP.join(_rsr_parts(s))


def _rsr_parts(s) -> list[str]:
    """``_rsr_set``'s pieces: an interval or a point each."""
    parts = []
    for piece in s.args if isinstance(s, sympy.Union) else (s,):
        if isinstance(piece, sympy.FiniteSet):
            parts += [(float(v), rf"\{{{_deg(v)}\}}") for v in piece]
        else:
            left = "(" if piece.left_open else "["
            right = ")" if piece.right_open else "]"
            text = rf"{left}{_deg(piece.start)};\ {_deg(piece.end)}{right}"
            parts.append((float(piece.start), text))
    return [text for _, text in sorted(parts)]


@registers(reduce_sqrt_real)
def template_reduce_sqrt_real(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2025 Nov P2 5.2: a quotient of three
    reduction factors; simplify it to one ratio, then where its square root is
    real on [0°; 360°]. The ratio (1 of 4) and the set (2) are engine-graded."""
    return ProblemCard(
        instruction=(rf"Given: $E = {_rsr_quotient(params)}$."),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(REDUCE_SQRT_REAL_PARTS, conv), reduce_sqrt_real, params, detail
        ),
    )


def _reduce_sqrt_real_simplify(p: dict, *, conv: Conventions) -> PartText:
    rs = [_rsr_ratio(p["r_" + f]) for f in ("f1", "f2", "f3")]
    rs = [rf"({r})" if r.startswith("-") else r for r in rs]
    return PartText(
        "Without using a calculator, simplify $E$ to a single trigonometric ratio "
        "of $x$.",
        [
            *(MemoLine(_rsr_reduction(p, f), hand=1) for f in ("f1", "f2", "f3")),
            MemoLine(
                rf"E = \dfrac{{{rs[0]}{rs[1]}}}{{{rs[2]}}} = {_rsr_ratio(p['ratio'])}",
                engine=1,
            ),
        ],
    )


def _reduce_sqrt_real_real(p: dict, *, conv: Conventions) -> PartText:
    ratio, den = _rsr_ratio(p["ratio"]), _rsr_ratio(p["r_f3"])
    zeros = r",\ ".join(_deg(z) for z in sorted(p["undefined"]))
    return PartText(
        r"For which values of $x \in [0^\circ;\ 360^\circ]$ is $\sqrt{E}$ real?",
        [
            rf"\sqrt{{E}} \text{{ is real where }} E = {ratio} {conv.ge} 0",
            rf"{ratio} {conv.ge} 0:\ x \in {_rsr_set(p['region'])}",
            rf"E \text{{ is undefined where }} {den} = 0:\ x = {zeros}",
            _each(  # an interval each
                _rsr_parts(p["answer_real"]), _RSR_CUP, before=r"x \in ", engine=2
            ),
        ],
    )


REDUCE_SQRT_REAL_PARTS = (
    PartSpec("simplify", _reduce_sqrt_real_simplify, default_marks=4),
    PartSpec("real", _reduce_sqrt_real_real, default_marks=2),
)


# ── a reduction identity through a sum or difference of cubes (2025 Nov P2 Q6.1)


_CIP_LETTERS = {"x": "x", "theta": r"\theta", "alpha": r"\alpha", "beta": r"\beta"}


def _cip_sides(p: dict) -> tuple[str, str, list]:
    """(LHS, RHS, the memo's lines) for the drawn reduction, in the drawn letter."""
    x = _CIP_LETTERS[p["letter"]]
    eps, tan = p["eps"], p["left"] == "tan"
    sin, cos = rf"\sin {x}", rf"\cos {x}"
    sin2, cos2 = rf"\sin^2 {x}", rf"\cos^2 {x}"
    given, other, sq = (
        (rf"1 - {cos2}", cos2, sin2) if tan else (rf"1 - {sin2}", sin2, cos2)
    )
    minus = "-" if eps < 0 else ""
    ratio = rf"\tan {x}" if tan else rf"\frac{{1}}{{\tan {x}}}"
    quotient = rf"\frac{{{sin}}}{{{cos}}}" if tan else rf"\frac{{{cos}}}{{{sin}}}"
    den = (f"-{cos}" if eps < 0 else cos) if tan else sin
    if eps < 0:
        cubes, pair = rf"\sin^3 {x} - \cos^3 {x}", f"({sin} - {cos})"
        square, rest = f"{sin2} + {sin}{cos} + {cos2}", f"1 + {sin}{cos}"
    else:
        cubes, pair = rf"\sin^3 {x} + \cos^3 {x}", f"({sin} + {cos})"
        square, rest = f"{sin2} - {sin}{cos} + {cos2}", f"1 - {sin}{cos}"
    lhs = rf"\tan({_rsr_arg(p['base'], p['sign'], x)})({given}) + {other}"
    rhs = rf"\dfrac{{{pair}({rest})}}{{{den}}}"
    steps = [
        rf"\text{{LHS}} = {lhs}",
        # by hand: the reduction, then the square identity
        MemoLine.of(
            Ticked(rf"= {minus}{ratio}", hand=1),
            Ticked(rf"\,({sq})", hand=1),
            rf" + {other}",
        ),
        rf"= {minus}{quotient}\cdot {sq} + {other}",
        rf"= \dfrac{{{cubes}}}{{{den}}}",
        rf"= \dfrac{{{pair}({square})}}{{{den}}}",
        rf"= {rhs} = \text{{RHS}}",
    ]
    return lhs, rhs, steps


@registers(cubes_identity_proof)
def template_cubes_identity_proof(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for 2025 Nov P2 6.1: prove a reduction identity whose right side
    is a factored sum or difference of cubes. Hand-marked; the memo goes left
    to right, a line per mark."""
    lhs, rhs, steps = _cip_sides(params)
    # by hand: the reduction and the square identity; the quotient; one
    # fraction; the cubes' factors; the square identity again
    steps = _ticked(steps, {2: (0, 1), 3: (0, 1), 4: (0, 1), 5: (0, 1)})
    return ProblemCard(
        instruction="Prove that:",
        display_math=rf"{lhs} = {rhs}",
        worked_steps=steps if detail == "full" else steps[-1:],
    )


# ── three terms in an arithmetic sequence → tan x → the general solution (2025
# Nov P2 Q6.2)

_SIN, _COS, _SC = r"\sin x", r"\cos x", r"\sin x\cos x"
_SIN2, _COS2, _SIN2X = r"\sin^2 x", r"\cos^2 x", r"\sin 2x"


def _atgs_coef(k, body: str, first: bool) -> str:
    """k·body as a term of a sum: 1 and −1 dropped, a sign joined unless first."""
    k = sympy.Rational(k)
    mag = abs(k)
    if mag == 1:
        num = ""
    elif mag.q == 1:
        num = str(mag)
    else:
        num = rf"\frac{{{mag.p}}}{{{mag.q}}}"
    sign = ("-" if k < 0 else "") if first else (" - " if k < 0 else " + ")
    return f"{sign}{num}{body}"


def _atgs_term(p: dict, name: str, expanded: bool = False) -> str:
    """A term as printed: a sin²x, b cos²x or (c/2) sin 2x; ``expanded`` writes
    the last as c sin x cos x."""
    if name == "sin":
        return _atgs_coef(p["a"], _SIN2, True)
    if name == "cos":
        return _atgs_coef(p["b"], _COS2, True)
    if expanded:
        return _atgs_coef(p["c"], _SC, True)
    return _atgs_coef(sympy.Rational(p["c"], 2), _SIN2X, True)


def _atgs_difference(p: dict, expanded: bool) -> str:
    """T₂ − T₁ = T₃ − T₂."""
    f, m, last = (
        rf"\left({_atgs_term(p, p[k + '_name'], expanded)}\right)"
        for k in ("first", "middle", "last")
    )
    return rf"{m} - {f} = {last} - {m}"


def _atgs_factor(t) -> str:
    """(q sin x − p cos x) for tan x = p/q."""
    t = sympy.Rational(t)
    return rf"({_atgs_coef(t.q, _SIN, True)}{_atgs_coef(-t.p, _COS, False)})"


def _atgs_angle(deg: float, conv: Conventions) -> str:
    """An angle to two places, a whole one without its ".0"."""
    return _rtq_angle(int(deg) if deg == int(deg) else deg, conv)


@registers(ap_trig_general_solution)
def template_ap_trig_general_solution(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for 2025 Nov P2 6.2: three trig terms in an arithmetic sequence
    with d ≠ 0; the general solution. The tan values and x₀ are engine-graded;
    the memo sets up equal differences, factorises, rejects the d = 0 root."""
    p = params
    A, B, C = sympy.Poly(p["quadratic"], sympy.Symbol("t")).all_coeffs()
    g = sympy.gcd_list([A, B, C]) * (1 if A > 0 else -1)
    A, B, C = A / g, B / g, C / g
    standard = _atgs_coef(A, _SIN2, True)
    if B != 0:
        standard += _atgs_coef(B, _SC, False)
    standard += _atgs_coef(C, _COS2, False)
    kept, rejected = p["tan_kept"], p["tan_rejected"]
    L = sympy.latex
    ref = round(math.degrees(math.atan(abs(float(kept)))), 2)
    x0 = _atgs_angle(p["answer_x"], conv)
    steps = [
        MemoLine(_atgs_difference(p, expanded=False), hand=1),
        MemoLine(_atgs_difference(p, expanded=True), hand=1),  # the double angle
        MemoLine(rf"{standard} = 0", hand=1),
        MemoLine(rf"{_atgs_factor(kept)}{_atgs_factor(rejected)} = 0", hand=1),
        MemoLine(
            rf"\tan x = {L(kept)} \quad\text{{or}}\quad \tan x = {L(rejected)}",
            engine=1,
        ),
        rf"\tan x = {L(rejected)}:\ \text{{each term is }} "
        rf"{_atgs_coef(p['b'], _COS2, True)}"
        r",\ \text{so } d = 0\text{: rejected}",
        MemoLine(
            rf"\text{{ref }}\angle = {_atgs_angle(ref, conv)};\quad x = {x0}", engine=1
        ),
        MemoLine(rf"x = {x0} + k \cdot 180^\circ,\ k \in \mathbb{{Z}}", hand=1),
    ]
    seq = r";\ ".join(
        _atgs_term(p, p[k + "_name"]) for k in ("first", "middle", "last")
    )
    return ProblemCard(
        instruction=(
            rf"The terms ${seq}$ are the first three terms of an arithmetic "
            "sequence whose common difference is not zero. Determine the general "
            "solution for $x$."
        ),
        display_math="",
        worked_steps=steps if detail == "full" else steps[-1:],
    )


def _dat_deg(x, conv: Conventions) -> str:
    """An angle as the memo prints it: 22,5° (NSC) for a half degree, 45° whole."""
    v = sympy.Rational(x)
    if v.q == 1:
        return rf"{v}^\circ"
    whole, frac = f"{float(v):.2f}".rstrip("0").split(".")
    return rf"{whole}{conv.decimal_tex}{frac}^\circ"


def _dat_f(p: dict) -> str:
    return rf"{_coef_tex(p['a'])}\{p['fn']} 2x"


def _dat_g(p: dict) -> str:
    return rf"\tan 2x {'+' if p['q'] > 0 else '-'} 1"


def _dat_factor(p: dict) -> str:
    """σ·(tan 2x + q) as printed: (tan 2x ± 1), or (c − tan 2x) when σ = −1."""
    if p["sigma"] > 0:
        return rf"({_dat_g(p)})"
    return rf"({-p['q']} - \tan 2x)"


def _dat_window(p: dict, conv: Conventions) -> str:
    lo, hi = DAT_HALVES[p["half"]]
    return rf"[{_dat_deg(lo, conv)};\ {_dat_deg(hi, conv)}]"


_DAT_CUP = r" \cup "


def _dat_set_parts(s, conv: Conventions) -> list[str]:
    """x ∈ [0°; 22,5°] ∪ [112,5°; 135°) after "x ∈", joined by ``_DAT_CUP``,
    a lone point as {x}: an interval or a point each."""
    parts = s.args if isinstance(s, sympy.Union) else (s,)
    out = []
    for piece in sorted(parts, key=lambda q: float(q.inf)):
        if isinstance(piece, sympy.FiniteSet):
            out += [rf"\{{{_dat_deg(x, conv)}\}}" for x in sorted(piece)]
        else:
            lb = "(" if piece.left_open else "["
            rb = ")" if piece.right_open else "]"
            out.append(
                rf"{lb}{_dat_deg(piece.start, conv)};\ {_dat_deg(piece.end, conv)}{rb}"
            )
    return out


def _dat_graph(p: dict, with_g: bool) -> str:
    curves = [
        {
            "id": "f",
            "func": p["fn"],
            "amplitude": p["a"],
            "period_deg": 180,
        }
    ]
    if with_g:
        curves.append(
            {
                "id": "g",
                "func": "tan",
                "amplitude": 1,
                "period_deg": 180,  # tan 2x: asymptotes at 45° + k·90°
                "offset": p["q"],
                "asymptotes": True,
            }
        )
    graph = {"curves": curves, "x_domain_deg": list(DAT_DOMAIN), "x_step_deg": 45}
    return render_trig_graph(graph, width=500, height=250)


@registers(double_angle_tan_graph)
def template_double_angle_tan_graph(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2025 Nov P2 7: f = a·fn(2x) is drawn; the
    student sketches g = tan 2x ± 1 on the same axes, then f's period, f shifted,
    the range of the shift and where a product of the two has a sign. The stem
    draws f alone; 2's memo draws both."""
    return ProblemCard(
        instruction=(
            rf"In the diagram, the graph of $f(x) = {_dat_f(params)}$ is drawn for "
            r"$x \in [-135^\circ;\ 135^\circ]$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(DOUBLE_ANGLE_TAN_GRAPH_PARTS, conv),
            double_angle_tan_graph,
            params,
            detail,
        ),
        graph_svg=_dat_graph(params, with_g=False),
    )


def _double_angle_tan_graph_period(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        "Write down the period of $f$.",
        [
            MemoLine(
                rf"\text{{period}} = \frac{{360^\circ}}{{2}} = "
                rf"{p['answer_period']}^\circ",
                engine=1,
            )
        ],
    )


def _double_angle_tan_graph_sketch(p: dict, *, conv: Conventions) -> PartText:
    zeros = tan_zeros(p["q"], *DAT_DOMAIN)
    return PartText(
        rf"On the same set of axes, draw the graph of $g(x) = {_dat_g(p)}$ for "
        r"$x \in [-135^\circ;\ 135^\circ]$.",
        # the sketch, by hand: a mark a line (the shape is the drawn graph)
        [
            MemoLine(
                r"\text{asymptotes } x = -135^\circ,\ -45^\circ,\ 45^\circ,\ 135^\circ",
                hand=1,
            ),
            MemoLine(
                rf"\tan 2x = {-p['q']}:\ x\text{{-intercepts }} "
                + r",\ ".join("{" + _dat_deg(z, conv) + "}" for z in zeros),
                hand=1,
            ),
            MemoLine(rf"y\text{{-intercept }} (0;\ {p['q']})", hand=1),
        ],
        memo_svg=_dat_graph(p, with_g=True),
    )


def _double_angle_tan_graph_shift(p: dict, *, conv: Conventions) -> PartText:
    s = p["shift"]
    way = "left" if s > 0 else "right"
    sign = "+" if s > 0 else "-"
    a_fn = rf"{_coef_tex(p['a'])}\{p['fn']}"
    shifted = sympy.latex(p["answer_shift"]).replace(r"{\left(2 x \right)}", " 2x")
    return PartText(
        rf"Graph $f$ is translated ${abs(s)}^\circ$ to the {way} to form graph $h$. "
        r"Determine the equation of $h$ in its simplest form.",
        [
            rf"h(x) = {a_fn} 2(x {sign} {abs(s)}^\circ) "
            rf"= {a_fn}(2x {sign} {2 * abs(s)}^\circ)",
            MemoLine(rf"h(x) = {shifted}", engine=1),
        ],
    )


def _double_angle_tan_graph_range(p: dict, *, conv: Conventions) -> PartText:
    m = abs(p["a"])
    return PartText(
        "Write down the range of $h$.",
        [
            r"\text{a sideways shift keeps the range of } f",
            MemoLine(rf"y \in [-{m};\ {m}]", engine=1),
        ],
    )


def _double_angle_tan_graph_sign(p: dict, *, conv: Conventions) -> PartText:
    rel = r"\geq" if p["rel"] == "ge" else r"\leq"
    product = rf"{_dat_factor(p)}({_dat_f(p)})"
    steps = [
        MemoLine(
            rf"\tan 2x = {-p['q']}:\ x = "
            + r",\ ".join(_dat_deg(z, conv) for z in p["answer_zeros"]),
            engine=1,
        )
    ]
    # one hand mark: the flip of the inequality where the factor is turned
    # round, otherwise the sign reading it stands for
    g_rel = p["rel"]
    if p["sigma"] < 0:
        g_rel = "le" if g_rel == "ge" else "ge"
        flip = r"\leq" if g_rel == "le" else r"\geq"
        steps.append(
            MemoLine(
                rf"{product} {rel} 0 \iff ({_dat_g(p)})({_dat_f(p)}) {flip} 0",
                hand=1,
            )
        )
    same = "the same sign" if g_rel == "ge" else "opposite signs"
    lo, hi = DAT_HALVES[p["half"]]
    asym = [x for x in (-135, -45, 45, 135) if lo <= x <= hi]
    out = r",\ ".join(_dat_deg(x, conv) for x in asym)
    steps.append(
        MemoLine(
            rf"g \text{{ and }} f \text{{ have {same} (or one is 0); }} "
            rf"x = {out} \text{{ are out}}",
            hand=int(p["sigma"] > 0),
        )
    )
    steps.append(  # a piece each
        _each(
            _dat_set_parts(p["answer_sign"], conv), _DAT_CUP, before=r"x \in ", engine=2
        )
    )
    return PartText(
        rf"Determine the values of $x$ for which ${product} {rel} 0$ in the "
        rf"interval $x \in {_dat_window(p, conv)}$.",
        steps,
    )


DOUBLE_ANGLE_TAN_GRAPH_PARTS = (
    PartSpec("period", _double_angle_tan_graph_period, default_marks=1),
    PartSpec("sketch", _double_angle_tan_graph_sketch, default_marks=3),
    PartSpec("shift", _double_angle_tan_graph_shift, default_marks=1),
    PartSpec("range", _double_angle_tan_graph_range, default_marks=1),
    PartSpec("sign", _double_angle_tan_graph_sign, default_marks=4),
)


def _ps_kappa(p: dict, conv: Conventions) -> str:
    """κ as printed: one decimal, with the syllabus's decimal mark."""
    return f"{float(p['kappa']):.1f}".replace(".", conv.decimal_tex)


def _ps_scene(p: dict, conv: Conventions) -> str:
    """The stage as a presentation figure, seen straight on as the source draws
    it: BC level, the base going down the page and flaring out to K and L. Not to
    scale, but it moves with the draw inside ranges tuned to read well: the
    backdrop keeps AB : BC = 1 : r, and K and L flare further out (and the base
    gets shallower) as β grows. Only the letters, the area and the two base angles
    carry numbers."""
    r = p["r"]
    t = (p["beta"] - 100) / 30  # 0 at β = 100°, 1 at 130°
    w, h = 6.0, 6.0 / r  # the backdrop, BC by AB
    flare, depth = 1.2 + 1.4 * t, 5.0 - 1.0 * t
    kx, ky = -flare, -depth
    kappa = float(p["kappa"])
    scene = Scene3D(
        points=[
            Point3D("A", 0.0, 0.0, h, label_dir=(-0.8, 0.6)),
            Point3D("B", 0.0, 0.0, 0.0, label_dir=(0.9, 0.5)),
            Point3D("C", w, 0.0, 0.0, label_dir=(-0.9, 0.5)),
            Point3D("D", w, 0.0, h, label_dir=(0.8, 0.6)),
            Point3D("K", kx, ky, 0.0, label_dir=(-0.6, -0.8)),
            Point3D("L", w - kx, ky, 0.0, label_dir=(0.6, -0.8)),
            Point3D(
                "area",
                w / 2,
                0.0,
                0.6 * h,
                dot=False,
                label=f"Area = {p['area']} cm²",
                label_dir=(0.0, 0.0),
            ),
        ],
        faces=[
            Face(("B", "K", "L", "C"), fill="#d97706", opacity=0.15),  # the base
            Face(("A", "B", "C", "D"), fill="#3b82f6", opacity=0.10),  # backdrop
            Face(("A", "B", "K"), fill="#64748b", opacity=0.08),
            Face(("D", "C", "L"), fill="#64748b", opacity=0.08),
        ],
        segments=[
            Segment("A", "B"),
            Segment("B", "C"),
            Segment("C", "D"),
            Segment("D", "A"),
            Segment("B", "K"),
            Segment("K", "L"),
            Segment("L", "C"),
            Segment("A", "K"),
            Segment("D", "L"),
            Segment("K", "C"),
        ],
        angles=[
            Angle(
                vertex="B",
                a="K",
                b="C",
                label=f"{p['beta']}°",
                radius=20,
            ),
            Angle(
                vertex="K",
                a="B",
                b="C",
                label=f"{kappa:.1f}°".replace(".", conv.decimal_text),
                radius=34,
            ),
            Angle(vertex="B", a="A", b="K", right=True),
            Angle(vertex="C", a="D", b="L", right=True),
        ],
        view=View(azimuth_deg=0.0, elevation_deg=35.0),
        projection="presentation",
        width=380,
        height=280,
        pad=40,
    )
    return _render_scene3d(scene)


@registers(puppet_stage)
def template_puppet_stage(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2025 Nov P2 8: the vertical rectangle
    ABCD on the horizontal base BKLC, with triangular sides ABK and DCL. The
    stem gives the area, the ratio and the two base angles; the parts go area →
    Pythagoras → sine rule → cosine rule."""
    p = params
    return ProblemCard(
        instruction=(
            rf"A stand is a vertical rectangle $ABCD$ on the edge $BC$ of a "
            rf"horizontal base $BKLC$, closed at the sides by the triangles $ABK$ "
            rf"and $DCL$. In the base, $K\hat{{B}}C = {p['beta']}^\circ$ and "
            rf"$B\hat{{K}}C = {_ps_kappa(p, conv)}^\circ$. The area of $ABCD$ is "
            rf"${p['area']}\ \text{{cm}}^2$ and $AB : BC = 1 : {p['r']}$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(PUPPET_STAGE_PARTS, conv), puppet_stage, params, detail
        ),
        graph_svg=_ps_scene(params, conv),
    )


def _puppet_stage_show(p: dict, *, conv: Conventions) -> PartText:
    r, ab = p["r"], p["ab"]
    return PartText(
        rf"Show that $AB = {ab}\ \text{{cm}}$.",
        [
            MemoLine(rf"BC = {r}AB", hand=1),
            MemoLine(
                rf"\text{{Area}} = AB \cdot BC:\quad {p['area']} = {r}AB^2", hand=1
            ),
            rf"AB^2 = {p['area'] // r};\quad AB = {ab}\ \text{{cm}}",
        ],
    )


def _ps_surd(x, conv: Conventions) -> str:
    return rf"{sympy.latex(x)} = {conv.dp2tex(float(x))}"


def _puppet_stage_diagonal(p: dict, *, conv: Conventions) -> PartText:
    ab, bc = p["ab"], p["bc"]
    return PartText(
        "Calculate the length of $AC$.",
        [
            MemoLine(
                rf"AC^2 = AB^2 + BC^2 = {ab}^2 + {bc}^2 = {ab**2 + bc**2}", hand=1
            ),
            MemoLine(rf"AC = {_ps_surd(p['answer_ac'], conv)}\ \text{{cm}}", engine=1),
        ],
    )


def _puppet_stage_base(p: dict, *, conv: Conventions) -> PartText:
    k = _ps_kappa(p, conv)
    return PartText(
        "Calculate the length of $KC$.",
        [
            MemoLine(
                rf"\frac{{KC}}{{\sin K\hat{{B}}C}} = \frac{{BC}}{{\sin B\hat{{K}}C}}:"
                rf"\quad \frac{{KC}}{{\sin {p['beta']}^\circ}} = "
                rf"\frac{{{p['bc']}}}{{\sin {k}^\circ}}",
                hand=1,
            ),
            MemoLine(
                rf"KC = \frac{{{p['bc']} \sin {p['beta']}^\circ}}{{\sin {k}^\circ}} "
                rf"= {conv.dp2tex(float(p['answer_kc']))}\ \text{{cm}}",
                engine=1,
            ),
        ],
    )


def _puppet_stage_apex(p: dict, *, conv: Conventions) -> PartText:
    ab, ak, ac, kc = p["ab"], p["answer_ak"], p["answer_ac"], p["answer_kc"]
    cos_a = (ak**2 + ac**2 - kc**2) / (2 * ak * ac)
    L = sympy.latex
    kc_t = conv.dp2tex(float(kc))
    return PartText(
        r"If $AB = BK$, calculate the size of $K\hat{A}C$.",
        [
            MemoLine(
                rf"AK^2 = AB^2 + BK^2 = {ab}^2 + {ab}^2;\quad AK = {_ps_surd(ak, conv)}"
                r"\ \text{cm}",
                engine=1,
            ),
            r"KC^2 = AK^2 + AC^2 - 2 \cdot AK \cdot AC \cos K\hat{A}C",
            MemoLine(
                rf"({kc_t})^2 = ({L(ak)})^2 + ({L(ac)})^2 - 2({L(ak)})({L(ac)})"
                r"\cos K\hat{A}C",
                hand=1,
            ),
            MemoLine(
                rf"\cos K\hat{{A}}C = {conv.num_tex(f'{float(cos_a):.4f}')}", hand=1
            ),
            MemoLine(
                rf"K\hat{{A}}C = {conv.dp2tex(float(p['answer_kac']))}^\circ", engine=1
            ),
        ],
    )


PUPPET_STAGE_PARTS = (
    PartSpec("show", _puppet_stage_show, default_marks=2),
    PartSpec("diagonal", _puppet_stage_diagonal, default_marks=2),
    PartSpec("base", _puppet_stage_base, default_marks=2),
    PartSpec("apex", _puppet_stage_apex, default_marks=4),
)


@registers(quadrilateral_two_triangles)
def template_quadrilateral_two_triangles(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for Cambridge 0580 2025 Specimen P4 13: the
    quadrilateral ABCD of two triangles on AC, right-angled at B; (a) angle BAC,
    (b) BD, (c) the distance from D to AC (see
    ``content/problems/quadrilateral_two_triangles.py``)."""
    p = params
    return ProblemCard(
        instruction=(
            f"The diagram shows a quadrilateral $ABCD$ made of the triangles $ABC$ "
            f"and $ACD$. Angle $ABC = 90^\\circ$, $AB = {p['ab']}$ cm, "
            f"$BC = {p['bc']}$ cm, $AD = {p['ad']}$ cm and angle "
            f"$DAC = {p['dac']}^\\circ$."
        ),
        display_math="",
        worked_steps=[],
        graph_svg=quadrilateral_two_triangles_svg(p),
        subparts=compose_parts(
            bind_conv(QUADRILATERAL_TWO_TRIANGLES_PARTS, conv),
            quadrilateral_two_triangles,
            params,
            detail,
        ),
    )


def quadrilateral_two_triangles_svg(p: dict) -> str:
    """ABCD drawn to scale: A at the origin, AB along the x-axis, BC up from B,
    and D on the far side of AC from B. BD, the length asked for, is not drawn."""
    ab, bc, ad = p["ab"], p["bc"], p["ad"]
    to_d = math.atan2(bc, ab) + math.radians(p["dac"])
    dx, dy = ad * math.cos(to_d), ad * math.sin(to_d)

    def side(name: str, x0: float, y0: float, x1: float, y1: float, text: str):
        # a bare label at the side's midpoint, pushed out on its right-hand normal
        # (each side runs anticlockwise round the figure, so right is outside)
        return Point(
            name, (x0 + x1) / 2, (y0 + y1) / 2, dot=False,
            label=text, label_dir=(y1 - y0, x0 - x1),
        )  # fmt: skip

    fig = GeometryFigure(
        points=[
            Point("A", 0.0, 0.0, label_dir=(-1.0, -0.4)),
            Point("B", float(ab), 0.0, label_dir=(1.0, -0.4)),
            Point("C", float(ab), float(bc)),
            Point("D", dx, dy),
            side("sAB", 0.0, 0.0, ab, 0.0, f"{ab} cm"),
            side("sBC", ab, 0.0, ab, bc, f"{bc} cm"),
            side("sAD", dx, dy, 0.0, 0.0, f"{ad} cm"),
        ],
        segments=[
            Segment("A", "B"),
            Segment("B", "C"),
            Segment("C", "D"),
            Segment("D", "A"),
            Segment("A", "C"),
        ],
        angles=[
            Angle(vertex="B", a="A", b="C", right=True),
            Angle(vertex="A", a="C", b="D", label=f"{p['dac']}°", radius=34),
        ],
        width=320,
        height=260,
    )
    return render_figure(fig)


_QTT_DP1 = ("dp", 1)
_QTT_DEG = r"^\circ"
_QTT_CM = r"\ \text{cm}"
_QTT_SF3 = ("sf", 3)


def _quadrilateral_two_triangles_angle(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        "Calculate angle $BAC$.",
        [
            MemoLine(
                rf"\tan(\text{{angle }} BAC) = \frac{{BC}}{{AB}}"
                rf" = \frac{{{p['bc']}}}{{{p['ab']}}}",
                engine=1,
            ),
            MemoLine(
                r"\text{angle } BAC = "
                + _calc_value(p["bac"], _QTT_DP1, conv, _QTT_DEG),
                engine=1,
            ),
        ],
    )


def _quadrilateral_two_triangles_diagonal(p: dict, *, conv: Conventions) -> PartText:
    ab, ad = p["ab"], p["ad"]
    bad = _calc_long(p["bad"], _QTT_DP1, conv)
    return PartText(
        "Calculate $BD$.",
        [
            MemoLine(
                rf"\text{{angle }} BAD = {p['dac']}^\circ + "
                rf"{_calc_long(p['bac'], _QTT_DP1, conv)}^\circ"
                rf" = {_calc_value(p['bad'], _QTT_DP1, conv, _QTT_DEG)}",
                engine=1,
            ),
            MemoLine(
                rf"BD^2 = {ab}^2 + {ad}^2 - 2 \times {ab} \times {ad}"
                rf" \cos {bad}^\circ = {_calc_long(p['bd2'], _QTT_SF3, conv)}",
                engine=2,
            ),
            MemoLine(
                rf"BD = {_calc_value(p['bd'], _QTT_SF3, conv, _QTT_CM)}", engine=1
            ),
        ],
    )


def _quadrilateral_two_triangles_distance(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        "Calculate the shortest distance from $D$ to $AC$.",
        [
            r"\text{the shortest distance is along the perpendicular from } D"
            r"\text{ to } AC",
            rf"\sin {p['dac']}^\circ = \frac{{\text{{distance}}}}{{{p['ad']}}}",
            MemoLine(
                rf"\text{{distance}} = {p['ad']} \sin {p['dac']}^\circ"
                rf" = {_calc_value(p['distance'], _QTT_SF3, conv, _QTT_CM)}",
                engine=3,
            ),
        ],
    )


QUADRILATERAL_TWO_TRIANGLES_PARTS = (
    PartSpec("angle", _quadrilateral_two_triangles_angle, default_marks=2),
    PartSpec("diagonal", _quadrilateral_two_triangles_diagonal, default_marks=4),
    PartSpec("distance", _quadrilateral_two_triangles_distance, default_marks=3),
)


@registers(triangle_area_sine)
def template_triangle_area_sine(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0580 2025 Specimen P4 17: two sides and the angle
    x between them drawn, the area given; sin x by the area rule (see
    ``content/problems/triangle_area_sine.py``)."""
    a, b, area = params["a"], params["b"], params["area"]
    sin_x = _calc_value(params["sin_x"], ("sf", 3), conv)
    full = [
        MemoLine(
            rf"\tfrac{{1}}{{2}} \times {a} \times {b} \times \sin x = {area}",
            engine=1,
        ),
        MemoLine(
            rf"\sin x = \frac{{2 \times {area}}}{{{a} \times {b}}}"
            rf" = \frac{{{2 * area}}}{{{a * b}}} = {sin_x}",
            engine=1,
        ),
    ]
    return ProblemCard(
        instruction=(
            f"The diagram shows a triangle with sides of {a} cm and {b} cm and the "
            f"angle $x^\\circ$ between them. The area of this triangle is "
            f"{area} cm². Find $\\sin x$."
        ),
        display_math="",
        worked_steps=full if detail == "full" else full[-1:],
        graph_svg=triangle_area_sine_svg(params),
    )


def triangle_area_sine_svg(p: dict) -> str:
    """The triangle, not to scale: the vertex at x on the left, side a along the
    bottom and side b up at a fixed 50°, each drawn in proportion to its length.
    The third side carries no label."""
    a, b = p["a"], p["b"]
    up = math.radians(50)
    bx, by = b * math.cos(up), b * math.sin(up)
    return render_figure(
        GeometryFigure(
            points=[
                Point("V", 0.0, 0.0, dot=False, label=""),
                Point("P", float(a), 0.0, dot=False, label=""),
                Point("Q", bx, by, dot=False, label=""),
                Point(
                    "sa",
                    a / 2,
                    0.0,
                    dot=False,
                    label=f"{a} cm",
                    label_dir=(0.0, -1.0),
                ),
                Point(
                    "sb",
                    bx / 2,
                    by / 2,
                    dot=False,
                    label=f"{b} cm",
                    label_dir=(-1.0, 0.25),
                ),
            ],  # fmt: skip
            segments=[Segment("V", "P"), Segment("P", "Q"), Segment("Q", "V")],
            angles=[Angle(vertex="V", a="P", b="Q", label="x°", radius=30)],
            width=300,
            height=220,
        )
    )


@registers(prism_equilateral_surface)
def template_prism_equilateral_surface(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0580 2025 Specimen P4 19: a prism with an
    equilateral cross-section; its total surface area (see
    ``content/problems/prism_equilateral_surface.py``)."""
    s, length = params["side"], params["length"]
    sf3 = ("sf", 3)
    cm2 = r"\ \text{cm}^2"
    ends = _calc_long(params["ends"], sf3, conv)
    full = [
        MemoLine(
            rf"\text{{three rectangles}} = 3 \times {s} \times {length}"
            rf" = {params['rectangles']}",
            engine=1,
        ),
        MemoLine(
            rf"\text{{two ends}} = 2 \times \tfrac{{1}}{{2}} \times {s} \times {s}"
            rf" \times \sin 60^\circ = {ends}",
            engine=1,
        ),
        MemoLine(
            rf"\text{{total}} = {params['rectangles']} + {ends}"
            rf" = {_calc_value(params['area'], sf3, conv, cm2)}",
            engine=2,
        ),
    ]
    return ProblemCard(
        instruction=(
            f"A prism is {length} cm long. Its cross-section is an equilateral "
            f"triangle with sides of {s} cm. Calculate the total surface area of "
            "the prism."
        ),
        display_math="",
        worked_steps=full if detail == "full" else full[-1:],
    )


@registers(cuboid_spheres_left)
def template_cuboid_spheres_left(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for Cambridge 0580 2025 Specimen P4 6: a solid
    metal cuboid of known volume; (a) its height, (b) the metal left after casting
    spheres (see ``content/problems/cuboid_spheres_left.py``)."""
    return ProblemCard(
        instruction=(
            f"A cuboid of solid metal has a volume of {params['volume']} cm³."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(CUBOID_SPHERES_LEFT_PARTS, conv),
            cuboid_spheres_left,
            params,
            detail,
        ),
    )


def _cuboid_spheres_left_height(p: dict, *, conv: Conventions) -> PartText:
    ln, w, v = p["length"], p["width"], p["volume"]
    return PartText(
        f"The base of the cuboid measures {ln} cm by {w} cm. "
        "Calculate the height of the cuboid.",
        [
            MemoLine(rf"{ln} \times {w} \times h = {v}", engine=1),
            MemoLine(
                rf"h = \frac{{{v}}}{{{ln} \times {w}}} = {p['height']}\ \text{{cm}}",
                engine=1,
            ),
        ],
    )


def _cuboid_spheres_left_left(p: dict, *, conv: Conventions) -> PartText:
    sf3, cm3 = ("sf", 3), r"\ \text{cm}^3"
    r = _dec_exact(p["radius"], conv)
    spheres = _calc_long(p["spheres_volume"], sf3, conv)
    radius = conv.num_text(_dec_exact(p["radius"], CAMBRIDGE))
    return PartText(
        f"The cuboid is melted down and cast into {p['count']} spheres, each of "
        f"radius {radius} cm, with some metal left over. Find the volume of the "
        "metal left over.",
        [
            MemoLine(
                rf"\text{{volume of the spheres}} = {p['count']} \times"
                rf" \tfrac{{4}}{{3}} \pi \times {r}^3 = {spheres}",
                engine=1,
            ),
            MemoLine(
                rf"\text{{left over}} = {p['volume']} - {spheres}"
                rf" = {_calc_value(p['left'], sf3, conv, cm3)}",
                engine=1,
            ),
        ],
    )


CUBOID_SPHERES_LEFT_PARTS = (
    PartSpec("height", _cuboid_spheres_left_height, default_marks=2),
    PartSpec("left", _cuboid_spheres_left_left, default_marks=2),
)


@registers(map_bearing_back)
def template_map_bearing_back(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for Cambridge 0580 2025 Specimen P4 5: a map to
    scale; (a) an actual distance, (b) a measured bearing, (c) the bearing back
    (see ``content/problems/map_bearing_back.py``)."""
    return ProblemCard(
        instruction=(
            "The map shows two villages, $P$ and $Q$, with a north line at each. "
            f"It is drawn to a scale of 1 cm to {params['scale']} km."
        ),
        display_math="",
        worked_steps=[],
        graph_svg=map_bearing_back_svg(params),
        subparts=compose_parts(
            bind_conv(MAP_BEARING_BACK_PARTS, conv), map_bearing_back, params, detail
        ),
    )


def _cm(mm: int, conv: Conventions) -> str:
    """A whole number of millimetres in centimetres to 1 dp, as measured: 11.0."""
    return conv.num_tex(f"{mm // 10}.{mm % 10}")


def _map_bearing_back_distance(p: dict, *, conv: Conventions) -> PartText:
    k, cm = p["scale"], _cm(p["map_mm"], conv)
    lo = _cm(p["map_mm"] - 1, conv)
    hi = _cm(p["map_mm"] + 1, conv)
    km = _dec_exact(p["distance"], conv)
    band_lo = _dec_exact(p["distance"] - p["distance_tolerance"], conv)
    band_hi = _dec_exact(p["distance"] + p["distance_tolerance"], conv)
    return PartText(
        "Find the actual distance from $P$ to $Q$, in kilometres.",
        [
            rf"PQ = {cm}\ \text{{cm on the map (accept {lo} to {hi})}}",
            MemoLine(
                rf"{cm} \times {k} = {km}\ \text{{km}}"
                rf"\quad \text{{(accept {band_lo} to {band_hi})}}",
                engine=1,
            ),
        ],
    )


def _accept_degrees(b: int) -> str:
    """The memo's band for a bearing measured to a degree: (accept 118° to 120°)."""
    return (
        rf"\text{{(accept }}{b - 1:03d}^\circ\text{{ to }}{b + 1:03d}^\circ"
        r"\text{)}"
    )


def _map_bearing_back_bearing(p: dict, *, conv: Conventions) -> PartText:
    b = p["bearing"]
    return PartText(
        "Measure the bearing of $Q$ from $P$.",
        [
            MemoLine(
                rf"{b:03d}^\circ \quad" + _accept_degrees(b),
                engine=1,
            ),
        ],
    )


def _map_bearing_back_back(p: dict, *, conv: Conventions) -> PartText:
    b, back = p["bearing"], p["back"]
    return PartText(
        "Work out the bearing of $P$ from $Q$. Show your working.",
        [
            r"\text{the bearings of a line from each end differ by } 180^\circ",
            MemoLine(
                rf"{b:03d}^\circ + 180^\circ = {back:03d}^\circ \quad"
                + _accept_degrees(back),
                engine=2,
            ),
            r"\text{(follow through: their (b)} + 180^\circ \text{ earns both marks)}",
        ],
    )


MAP_BEARING_BACK_PARTS = (
    PartSpec("distance", _map_bearing_back_distance, default_marks=1),
    PartSpec("bearing", _map_bearing_back_bearing, default_marks=1),
    PartSpec("back", _map_bearing_back_back, default_marks=2),
)


def _map_north(x: float, y: float) -> str:
    """A north line standing on (x, y), in the map's millimetres, with its arrow."""
    return (
        f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{x:.2f}" y2="{y - 12:.2f}" '
        'stroke="#000" stroke-width="0.3"/>'
        f'<path d="M{x - 1.2:.2f},{y - 9.5:.2f} L{x:.2f},{y - 12:.2f} '
        f'L{x + 1.2:.2f},{y - 9.5:.2f}" fill="none" stroke="#000" '
        'stroke-width="0.3"/>'
        f'<text x="{x - 1.3:.2f}" y="{y - 13.2:.2f}" font-size="3.5">N</text>'
    )


def _map_scale_bar(x: float, y: float, scale: int) -> str:
    """A 4 cm scale bar from (x, y), a segment a centimetre, labelled in km. It is
    part of the drawing, so if a printer shrinks the page it shrinks with the map
    and the distance still comes out right."""
    out = []
    for i in range(4):
        fill = "#000" if i % 2 == 0 else "#fff"
        out.append(
            f'<rect x="{x + 10 * i:.2f}" y="{y:.2f}" width="10" height="1.5" '
            f'fill="{fill}" stroke="#000" stroke-width="0.25"/>'
        )
    for i in range(5):
        out.append(
            f'<text x="{x + 10 * i:.2f}" y="{y + 4.8:.2f}" font-size="3" '
            f'text-anchor="middle">{scale * i}</text>'
        )
    out.append(f'<text x="{x + 44:.2f}" y="{y + 4.8:.2f}" font-size="3">km</text>')
    return "".join(out)


def map_bearing_back_svg(p: dict) -> str:
    """The map, drawn to true size: the SVG's width and height are in millimetres,
    so a page printed at 100% measures PQ at the drawn length and the bearing at
    the drawn angle (an angle survives any shrinking; the scale bar keeps the
    distance)."""
    d, theta = p["map_mm"], math.radians(p["bearing"])
    dx, dy = d * math.sin(theta), -d * math.cos(theta)  # y grows down the page
    px, py = 12.0, 20.0  # room for P's label and its north line above
    qx, qy = px + dx, py + dy
    bar_y = max(py, qy) + 10
    width = max(qx + 12, 12 + 50)
    height = bar_y + 8
    body = (
        f'<line x1="{px:.2f}" y1="{py:.2f}" x2="{qx:.2f}" y2="{qy:.2f}" '
        'stroke="#000" stroke-width="0.35"/>'
        f'<circle cx="{px:.2f}" cy="{py:.2f}" r="0.7"/>'
        f'<circle cx="{qx:.2f}" cy="{qy:.2f}" r="0.7"/>'
        f'<text x="{px - 5:.2f}" y="{py + 1.3:.2f}" font-size="4" '
        'font-style="italic">P</text>'
        f'<text x="{qx + 2:.2f}" y="{qy + 4.5:.2f}" font-size="4" '
        'font-style="italic">Q</text>'
        + _map_north(px, py)
        + _map_north(qx, qy)
        + _map_scale_bar(12, bar_y, p["scale"])
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.1f}mm" '
        f'height="{height:.1f}mm" viewBox="0 0 {width:.1f} {height:.1f}" '
        f'font-family="serif">{body}</svg>'
    )
