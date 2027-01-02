"""
Analytical geometry templates: lines, circles, tangents, inclination, the
perpendicular foot and circumcentre, and the triangle-SRT, triangle-ACD and
circle-and-tangent compounds with their schematic diagrams.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import sympy

from content.problems.analytic_geometry_acd import problem as analytic_geometry_acd
from content.problems.analytic_geometry_srt import problem as analytic_geometry_srt
from content.problems.analytic_geometry_triangle import (
    problem as analytic_geometry_triangle,
)
from content.problems.angle_between_lines import angle_between_lines
from content.problems.circle_common_tangent import circle_common_tangent
from content.problems.circle_common_tangent import model as common_tangent_model
from content.problems.circle_diameter_tangent import circle_diameter_tangent
from content.problems.circle_diameter_tangent import model as diameter_tangent_model
from content.problems.circle_equation import circle_equation
from content.problems.circle_equation import model as circle_equation_model
from content.problems.circle_perpendicular_tangents import (
    circle_perpendicular_tangents,
)
from content.problems.circle_perpendicular_tangents import (
    model as perp_tangents_model,
)
from content.problems.circle_tangent import circle_tangent
from content.problems.circle_tangent import model as circle_tangent_model
from content.problems.circle_tangent_chain import model as circle_chain_model
from content.problems.circle_tangent_chain import problem as circle_tangent_chain
from content.problems.circle_tangents_apex import circle_tangents_apex
from content.problems.circumcentre import circumcentre
from content.problems.inclination_angle import inclination_angle
from content.problems.line_equation import line_equation
from content.problems.parallel_lines_circle import parallel_lines_circle
from content.problems.parallelogram_foot_area import parallelogram_foot_area
from content.problems.perpendicular_foot import perpendicular_foot
from content.problems.right_triangle_circumcentre import right_triangle_circumcentre
from content.problems.segment_length_perpendicular import segment_length_perpendicular
from content.problems.triangle_vectors_collinear import A as AV
from content.problems.triangle_vectors_collinear import B as BV
from content.problems.triangle_vectors_collinear import triangle_vectors_collinear
from content.steps import lines
from problem_instantiation_tool.model import ProblemModel
from render.cartesian import (
    CartesianScene,
    Circle,
    Polyline,
    render_scene,
)
from render.cartesian import Point as ScenePoint
from render.geometry import GeometryFigure, Segment, render_figure
from render.geometry import Point as FigPoint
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
    _par_tex,
    _signed,
)
from worksheets.templates._line_steps import (
    _coef,
    acute_between_memo,
    gradient_memo,
    inclination_memo,
    intercept_memo,
    length_memo,
    line_memo,
    line_rhs,
    midpoint_memo,
    on_line_memo,
    perpendicular_memo,
)

_AG_TRI_COLOR = "#2563EB"  # triangle edges (blue)
_AG_PERP_COLOR = "#DC2626"  # the perpendicular VR (red)


def _ml(text: str, e: int = 0, h: int = 0) -> MemoLine:
    """A memo line with ``e`` engine ticks and ``h`` hand ticks."""
    return MemoLine(text, engine=e, hand=h)


class TermCutError(ValueError):
    """A memo line has no term where its ticks were to be placed: the marker a
    cut looks for is missing, or the line doesn't end in the point it should."""


def _cut(text: str, marker: str, *, last: bool = False) -> int:
    """The offset of ``marker`` in ``text`` (its last occurrence if ``last``): a
    term ends there, so its ticks sit there."""
    at = text.rfind(marker) if last else text.find(marker)
    if at < 0:
        raise TermCutError(f"no {marker!r} in memo line {text!r}")
    return at


def _ticks_at(text: str, *cuts: tuple[int, int, int]) -> MemoLine:
    """``text`` with ``(offset, engine, hand)`` ticks straight after the term
    ending at each offset; whatever follows the last cut earns nothing."""
    parts: list[str | Ticked] = []
    prev = 0
    for at, e, h in cuts:
        parts.append(Ticked(text[prev:at], engine=e, hand=h))
        prev = at
    parts.append(text[prev:])
    return MemoLine.of(*parts)


def _sub_then_value_parts(
    text: str, sub: tuple[int, int] = (0, 1), value: tuple[int, int] = (1, 0)
) -> tuple[Ticked, Ticked]:
    """``… = value`` as two ``MemoLine.of`` parts: the substitution (everything
    before the last ``=``) earning ``sub`` (engine, hand) ticks, then the value
    earning ``value`` (the DBE's "substitution ✓, answer ✓")."""
    cut = _cut(text, " = ", last=True)
    return Ticked(text[:cut], *sub), Ticked(text[cut:], *value)


def _sub_then_value(
    text: str, sub: tuple[int, int] = (0, 1), value: tuple[int, int] = (1, 0)
) -> MemoLine:
    """``… = value``, a tick on the substitution and one on the value: by
    default the substitution by hand, the value by the engine."""
    return MemoLine.of(*_sub_then_value_parts(text, sub, value))


def _length_ticked(text: str) -> MemoLine:
    """A ``length_memo`` line: the substitution (through the first root) by
    hand, the length at the end by the engine."""
    return _ticks_at(text, (_cut(text, "} = ") + 1, 0, 1), (len(text), 1, 0))


def _each_coordinate(text: str) -> MemoLine:
    """A line ending in a point ``(x;y)``: an engine tick after each coordinate
    (the DBE ticks x and y apart)."""
    if not text.endswith(")"):
        raise TermCutError(f"memo line {text!r} doesn't end in a point")
    semi = _cut(text, ";", last=True)
    if semi < _cut(text, "(", last=True):
        raise TermCutError(f"memo line {text!r} doesn't end in a point (x;y)")
    return _ticks_at(text, (semi, 1, 0), (len(text) - 1, 1, 0))


def _ticked(lines_: list[str], *ticks: tuple[int, int]) -> list[str]:
    """``lines_`` with ``(engine, hand)`` ticks on each line in turn; lines past the
    ticks given stay plain."""
    return [
        _ml(line, *ticks[i]) if i < len(ticks) else line
        for i, line in enumerate(lines_)
    ]


def _srt_scene(params: dict) -> str:
    """A schematic (not-to-scale) diagram of ΔSRT with the foot V on ST: axes,
    the three vertices and V labelled by letter only (no coordinates — the value
    of m and the point V are what the question asks for), the triangle SR, RT, TS
    and the perpendicular VR. Points sit at their true positions so the
    configuration (S left of R, T on the y-axis, V between S and T) is faithful."""
    r, t, s_y, m = params["r"], params["t"], params["s_y"], params["m"]
    vx, vy = float(params["answer_Vx"]), float(params["answer_Vy"])
    R, T, S, V = (r, 0.0), (0.0, t), (float(m), float(s_y)), (vx, vy)
    xs = [R[0], T[0], S[0], V[0]]
    ys = [R[1], T[1], S[1], V[1]]
    padx = max((max(xs) - min(xs)) * 0.12, 1.0)
    pady = max((max(ys) - min(ys)) * 0.12, 1.0)
    scene = CartesianScene(
        x_min=min(xs) - padx,
        x_max=max(xs) + padx,
        y_min=min(ys) - pady,
        y_max=max(ys) + pady,
        items=(
            Polyline(points=(S, R, T, S), color=_AG_TRI_COLOR),  # triangle SRT
            Polyline(points=(V, R), color=_AG_PERP_COLOR),  # perpendicular VR
            ScenePoint(*R, label="R"),
            ScenePoint(*T, label="T"),
            ScenePoint(*S, label="S"),
            ScenePoint(*V, label="V"),
        ),
        equal_aspect=True,
    )
    return render_scene(scene, width=440, height=352)


@registers(analytic_geometry_srt)
def template_analytic_geometry_srt(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for P2 Q3. One instance of ΔSRT — R on the
    x-axis, T on the y-axis, S(m; s) left of R, line RT: kx − y + t = 0 — drives
    six sub-parts (R, length RT, m from a ratio, the equation of the ⊥ foot line
    VR, the point V, the reflected-area RVTR′). Auto 2+2+2+(1+1)+0+2 = the
    canonical 10 (V is a "show that": given, not graded); the derivation marks
    and the whole of 3.5 are hand-marked. A schematic diagram
    orients the figure; every part still follows from the line equation and the
    given facts."""
    v = _srt_values(params)
    return ProblemCard(
        instruction=(
            r"In $\triangle SRT$, $R$ lies on the $x$-axis and $S$ lies to the left "
            r"of $R$. $T$ lies on the $y$-axis and $S = "
            rf"(m;{v.s_y})$. The equation of $RT$ is ${v.kc}x - y + {v.t} = 0$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(SRT_PARTS, analytic_geometry_srt, v, detail),
        graph_svg=_srt_scene(params),
    )


@dataclass(frozen=True)
class _SrtValues:
    """The values the SRT stem shares with its parts."""

    kc: str  # RT: kx − y + t = 0, with k printed as a coefficient (blank when 1)
    r: int  # R = (r; 0)
    t: int  # T = (0; t)
    s_y: int  # S = (m; s_y)
    m: int
    p_c: int  # the given ratio q(RT)² = p(SR)²
    q_c: int
    rt2: int  # (RT)²
    sr2: int  # (SR)²
    rt: sympy.Expr  # RT in surd form
    grad_st: sympy.Rational
    vg: sympy.Rational  # VR's gradient
    vc: sympy.Rational  # VR's y-intercept
    vx: sympy.Rational  # V
    vy: sympy.Rational
    area: sympy.Rational  # area of RVTR′
    rr: int  # x of R′, R reflected in x = 0


def _srt_values(params: dict) -> _SrtValues:
    k = params["k"]
    return _SrtValues(
        kc="" if k == 1 else str(k),
        r=params["r"],
        t=params["t"],
        s_y=params["s_y"],
        m=params["m"],
        p_c=params["p_coef"],
        q_c=params["q_coef"],
        rt2=params["rt2"],
        sr2=params["sr2"],
        rt=params["answer_RT"],
        grad_st=params["grad_st"],
        vg=params["answer_VR_gradient"],
        vc=params["answer_VR_intercept"],
        vx=params["answer_Vx"],
        vy=params["answer_Vy"],
        area=params["answer_area"],
        rr=params["r_refl"],
    )


def _srt_r(v: _SrtValues) -> PartText:
    kc, r, t = v.kc, v.r, v.t
    return PartText(
        r"Calculate the coordinates of $R$.",
        [
            _ml(
                rf"y = 0:\ {kc}x + {t} = 0 \Rightarrow x = {r} \Rightarrow R = ({r};0)",
                e=2,
            )
        ],
    )


def _srt_rt(v: _SrtValues) -> PartText:
    r, t = v.r, v.t
    return PartText(
        r"Calculate the length of $RT$. Leave your answer in surd form.",
        [
            _ml(rf"T = (0;{t})", h=1),
            _ml(
                rf"RT = \sqrt{{({r})^2 + ({t})^2}} = \sqrt{{{v.rt2}}} = "
                rf"{sympy.latex(v.rt)}",
                e=2,
            ),
        ],
    )


def _srt_m(v: _SrtValues) -> PartText:
    r, m, s_y, sr2 = v.r, v.m, v.s_y, v.sr2
    # squared lengths are bracketed, (RT)^2 not RT^2 (which reads as R·T²), and a
    # unit coefficient prints as nothing, never "1(RT)^2"
    qc = "" if v.q_c == 1 else str(v.q_c)
    pc = "" if v.p_c == 1 else str(v.p_c)
    q_rt2 = str(v.rt2) if v.q_c == 1 else rf"{v.q_c}({v.rt2})"
    diff = sr2 - s_y**2
    other_m = 2 * r - m
    return PartText(
        rf"If it is also given that ${qc}(RT)^2 = {pc}(SR)^2$, calculate the "
        r"value of $m$.",
        [
            _ml(
                rf"{qc}(RT)^2 = {pc}(SR)^2:\ {q_rt2} = {pc}(SR)^2 "
                rf"\Rightarrow (SR)^2 = {sr2}",
                h=1,
            ),
            _ml(
                rf"(m - ({r}))^2 + {s_y}^2 = {sr2} \Rightarrow (m - ({r}))^2 = {diff}",
                h=1,
            ),
            _ml(
                rf"m = {m} \text{{ or }} m = {other_m};\ "
                rf"S \text{{ left of }} R \Rightarrow m = {m}",
                e=2,
            ),
        ],
    )


def _srt_vr(v: _SrtValues) -> PartText:
    vg_l = sympy.latex(v.vg)
    vr_eq = line_memo(None, v.vg, v.vc)
    return PartText(
        r"$V$ lies on $ST$ such that $VR \perp ST$. Determine the equation of "
        r"$VR$ in the form $y = mx + c$.",
        [
            _sub_then_value(  # the substitution, then m_ST, a tick each by hand
                gradient_memo("ST", (0, v.t), (v.m, v.s_y)), value=(0, 1)
            ),
            _ml(perpendicular_memo("VR", "ST", v.grad_st), e=1),
            MemoLine.of(  # the substitution by hand, the equation by the engine
                Ticked(rf"0 = ({vg_l})({v.r}) + c", hand=1),
                r" \Rightarrow ",
                Ticked(vr_eq, engine=1),
            ),
        ],
    )


def _srt_v(v: _SrtValues) -> PartText:
    st, vr = line_rhs(v.grad_st, v.t), line_rhs(v.vg, v.vc)
    vx_l, vy_l = sympy.latex(v.vx), sympy.latex(v.vy)
    return PartText(
        rf"Hence, show that the coordinates of $V$ are $({vx_l};{vy_l})$.",
        [
            rf"ST:\ y = {st}",
            # equate and solve, by hand: the coordinates are given
            _ml(rf"{st} = {vr} \Rightarrow V = ({vx_l};{vy_l})", h=2),
        ],
    )


def _srt_area(v: _SrtValues) -> PartText:
    return PartText(
        r"If $R'$ is the reflection of $R$ about the line $x = 0$, calculate "
        r"the area of $RVTR'$.",
        [
            _ml(rf"R' = ({v.rr};0)", h=1),
            _ml(
                rf"\text{{area}} = \tfrac12\left|\,x_R(y_V - y_{{R'}}) + \cdots"
                rf"\,\right| = {sympy.latex(v.area)}",
                e=2,
                h=2,
            ),
        ],
    )


SRT_PARTS = (
    PartSpec("R", _srt_r, default_marks=2),
    PartSpec("RT", _srt_rt, default_marks=3),
    PartSpec("m", _srt_m, default_marks=4),
    PartSpec("VR", _srt_vr, default_marks=5),
    PartSpec("V", _srt_v, default_marks=2),
    PartSpec("area", _srt_area, default_marks=5),
)


def _acd_scene(params: dict) -> str:
    """A schematic (not-to-scale) diagram of ΔACD with B on DC and E on AD: axes,
    the five points labelled by letter only (no coordinates — k and A are what the
    parts ask for), the triangle and the parallel BE. Points sit at their true
    positions, so the configuration (B between D and C, A on its stated side of
    the x-axis) is faithful."""
    A = (float(params["answer_Ax"]), float(params["answer_Ay"]))
    C = (float(params["c_x"]), 0.0)
    D = (float(params["d_x"]), float(params["d_y"]))
    B = (float(params["b_x"]), float(params["answer_k"]))
    E = (float(params["e_x"]), float(params["e_y"]))
    xs = [A[0], C[0], D[0], 0.0]  # the origin too, so both axes show
    ys = [A[1], C[1], D[1], 0.0]
    padx = max((max(xs) - min(xs)) * 0.12, 1.0)
    pady = max((max(ys) - min(ys)) * 0.12, 1.0)
    scene = CartesianScene(
        x_min=min(xs) - padx,
        x_max=max(xs) + padx,
        y_min=min(ys) - pady,
        y_max=max(ys) + pady,
        items=(
            Polyline(points=(A, C, D, A), color=_AG_TRI_COLOR),  # triangle ACD
            Polyline(points=(B, E), color=_AG_PERP_COLOR),  # BE ∥ CA
            ScenePoint(*A, label="A"),
            ScenePoint(*C, label="C"),
            ScenePoint(*D, label="D"),
            ScenePoint(*B, label="B"),
            ScenePoint(*E, label="E"),
        ),
        equal_aspect=True,
    )
    return render_scene(scene, width=440, height=352)


@registers(analytic_geometry_acd)
def template_analytic_geometry_acd(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for P2 Q3 in another year's shape. One ΔACD —
    C(c; 0) on the x-axis, D given, B(b; k) on DC — drives seven sub-parts: DC's
    gradient, its equation, k, the length DC, DB/DC, an area ratio cut off by
    BE ∥ CA, and the vertex A from AC's gradient and length. Auto 1+1+1+1+1+1+2 =
    the canonical 8 of 19; the derivations are hand-marked."""
    v = _acd_values(params)
    return ProblemCard(
        instruction=(
            rf"In $\triangle ACD$, $C({v.c};0)$ lies on the $x$-axis, $D$ is the "
            rf"point $({v.d_x};{v.d_y})$ and $B({v.b_x};k)$ lies on $DC$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(ACD_PARTS, analytic_geometry_acd, v, detail),
        graph_svg=_acd_scene(params),
    )


@dataclass(frozen=True)
class _AcdValues:
    """The values the ACD stem shares with its parts."""

    c: int  # C = (c; 0)
    d_x: int  # D
    d_y: int
    b_x: int  # B = (b_x; k), on DC
    k: int
    m_dc: sympy.Rational  # DC: y = m_dc·x + c_dc
    c_dc: sympy.Rational
    dc2: int  # (DC)²
    dc: sympy.Expr  # DC in surd form
    db2: int  # (DB)²
    db: sympy.Expr
    ratio: sympy.Rational  # DB/DC
    area_ask: str  # ΔDBE against ΔDCA ("triangle") or BCAE ("quad")
    area_ratio: sympy.Rational
    m_ac: sympy.Rational  # AC's gradient
    ac2: int  # (AC)²
    side: str  # A lies "above" / "below" the x-axis
    a_x: int
    a_y: int


def _acd_values(params: dict) -> _AcdValues:
    return _AcdValues(
        c=params["c_x"],
        d_x=params["d_x"],
        d_y=params["d_y"],
        b_x=params["b_x"],
        k=int(params["answer_k"]),
        m_dc=params["answer_grad_DC"],
        c_dc=params["answer_c_DC"],
        dc2=params["dc2"],
        dc=params["answer_DC"],
        db2=params["db2"],
        db=sympy.sqrt(params["db2"]),
        ratio=params["answer_DB_DC"],
        area_ask=params["area_ask"],
        area_ratio=params["answer_area_ratio"],
        m_ac=params["grad_ac"],
        ac2=params["ac2"],
        side=params["side"],
        a_x=int(params["answer_Ax"]),
        a_y=int(params["answer_Ay"]),
    )


def _acd_grad_dc(v: _AcdValues) -> PartText:
    return PartText(
        r"Calculate the gradient of $DC$.",
        [_sub_then_value(gradient_memo("DC", (v.d_x, v.d_y), (v.c, 0)))],
    )


def _acd_line_dc(v: _AcdValues) -> PartText:
    return PartText(
        r"Determine the equation of $DC$ in the form $y = mx + c$.",
        [
            _ml(intercept_memo(v.m_dc, (v.c, 0)), h=1),
            _ml(line_memo("DC", v.m_dc, v.c_dc), e=1),
        ],
    )


def _acd_k(v: _AcdValues) -> PartText:
    return PartText(
        r"Calculate the value of $k$.",
        [_ml(on_line_memo("k", v.m_dc, v.c_dc, v.b_x), e=1)],
    )


def _acd_k_show(v: _AcdValues) -> PartText:
    """ "k" with its value printed: putting B into DC's equation earns the mark."""
    return PartText(
        rf"Show that $k = {v.k}$.",
        [
            _ml(rf"k = ({sympy.latex(v.m_dc)})({v.b_x}) {_signed(v.c_dc)}", h=1),
            rf"k = {v.k}",
        ],
    )


def _acd_dc(v: _AcdValues) -> PartText:
    surd = "" if v.dc.is_integer else " Leave your answer in simplest surd form."
    return PartText(
        rf"Calculate the length of $DC$.{surd}",
        [_length_ticked(length_memo("DC", (v.d_x, v.d_y), (v.c, 0)))],
    )


def _acd_db_dc(v: _AcdValues) -> PartText:
    db_l, dc_l = sympy.latex(v.db), sympy.latex(v.dc)
    return PartText(
        r"Calculate the value of $\dfrac{DB}{DC}$.",
        [
            _ml(length_memo("DB", (v.d_x, v.d_y), (v.b_x, v.k)), h=1),
            _ml(
                rf"\frac{{DB}}{{DC}} = \frac{{{db_l}}}{{{dc_l}}} = "
                rf"{sympy.latex(v.ratio)}",
                e=1,
            ),
        ],
    )


def _acd_area_ratio(v: _AcdValues) -> PartText:
    r_l, r2 = sympy.latex(v.ratio), v.ratio**2
    dbe, dca, bcae = (
        r"\text{area of }\triangle DBE",
        r"\text{area of }\triangle DCA",
        r"\text{area of } BCAE",
    )
    quad = v.area_ask == "quad"
    # the ratio's two marks on the area rule, by hand; the answer by the engine,
    # on whichever line ends the working
    memo = [
        _ml(
            rf"\frac{{DE}}{{DA}} = \frac{{DB}}{{DC}} = {r_l}\quad"
            r"(\text{line} \parallel \text{one side of } \triangle)",
            h=1,
        ),
        MemoLine.of(
            Ticked(
                rf"\frac{{{dbe}}}{{{dca}}} = "
                rf"\frac{{\frac12 \cdot DB \cdot DE \sin\hat{{D}}}}"
                rf"{{\frac12 \cdot DC \cdot DA \sin\hat{{D}}}}",
                hand=2,
            ),
            rf" = {r_l} \times {r_l} = ",
            sympy.latex(r2) if quad else Ticked(sympy.latex(r2), engine=1),
        ),
    ]
    if quad:
        memo.append(
            _ml(
                rf"{bcae} = \left(1 - {sympy.latex(r2)}\right) \times {dca} "
                r"\Rightarrow "
                rf"\frac{{{dbe}}}{{{bcae}}} = \frac{{{sympy.latex(r2)}}}"
                rf"{{{sympy.latex(1 - r2)}}} = {sympy.latex(v.area_ratio)}",
                e=1,
            )
        )
    other = dca if v.area_ask == "triangle" else bcae
    return PartText(
        rf"$E$ is the point on $AD$ such that $BE \parallel CA$. Calculate the value "
        rf"of $\dfrac{{{dbe}}}{{{other}}}$.",
        memo,
    )


def _acd_a(v: _AcdValues) -> PartText:
    m_l, c = sympy.latex(v.m_ac), v.c
    shift = rf"\left(x_A {_signed(-c)}\right)"
    step = abs(v.a_x - c)  # |x_A − c|, the same for both candidates
    rise = v.m_ac * step
    return PartText(
        rf"The gradient of $AC$ is ${m_l}$ and $AC = {sympy.latex(sympy.sqrt(v.ac2))}$."
        rf" If $A$ lies {v.side} the $x$-axis, calculate the coordinates of $A$.",
        [
            _ml(rf"y_A = {_coef(v.m_ac)}{shift}", h=1),
            _ml(rf"(AC)^2 = {shift}^2 + y_A^2 = {v.ac2}", h=1),
            _ml(
                rf"\left(1 + {sympy.latex(v.m_ac**2)}\right){shift}^2 = {v.ac2} "
                rf"\Rightarrow {shift}^2 = {step * step}",
                h=1,
            ),
            _ml(
                rf"x_A = {c} \pm {step} \Rightarrow A = ({c + step};{rise}) "
                rf"\text{{ or }} ({c - step};{-rise})",
                h=1,
            ),
            _each_coordinate(
                rf"A \text{{ {v.side} the }} x\text{{-axis}} \Rightarrow "
                rf"A = ({v.a_x};{v.a_y})"
            ),
        ],
    )


ACD_PARTS = (
    PartSpec("grad_DC", _acd_grad_dc, default_marks=2),
    PartSpec("line_DC", _acd_line_dc, default_marks=2),
    PartSpec("k", _acd_k, default_marks=1),
    PartSpec("DC", _acd_dc, default_marks=2),
    PartSpec("DB_DC", _acd_db_dc, default_marks=2),
    PartSpec("area_ratio", _acd_area_ratio, default_marks=4),
    PartSpec("A", _acd_a, default_marks=6),
    PartSpec("k_show", _acd_k_show, default_marks=1, paper_only=True),
)


def _circle_chain_scene(params: dict) -> str:
    """Schematic (not-to-scale) diagram for P2 Q4: the circle centred at M(a;0),
    the point E on it, the tangent EC meeting the x-axis at D and the tangent at
    C, and the radius MT produced to C. Points are labelled by letter only (D, C,
    p, S and the ∠ETM are what the parts ask for), so no answer is given away; S
    is not drawn (it is constructed in 4.5)."""
    a = params["a"]
    ex, ey, cx, p = params["ex"], params["ey"], params["cx"], int(params["answer_p"])
    dxc = float(params["d_x"])
    r = float(params["radius"])
    wx, wy = cx - a, float(p)
    wlen = (wx * wx + wy * wy) ** 0.5
    tx, ty = a + r * wx / wlen, r * wy / wlen  # T = M + r·(C−M)/|C−M|
    xs = [a - r, a + r, ex, dxc, cx, tx]
    ys = [-r, r, ey, 0.0, float(p), ty]
    padx = max((max(xs) - min(xs)) * 0.1, 1.0)
    pady = max((max(ys) - min(ys)) * 0.1, 1.0)
    scene = CartesianScene(
        x_min=min(xs) - padx,
        x_max=max(xs) + padx,
        y_min=min(ys) - pady,
        y_max=max(ys) + pady,
        items=(
            Circle(float(a), 0.0, r, color=_AG_TRI_COLOR),
            Polyline(
                points=((float(ex), float(ey)), (float(cx), float(p))),
                color=_AG_PERP_COLOR,
            ),  # tangent EC
            Polyline(points=((float(a), 0.0), (float(cx), float(p)))),  # MT produced
            ScenePoint(float(a), 0.0, label="M"),
            ScenePoint(float(ex), float(ey), label="E"),
            ScenePoint(dxc, 0.0, label="D"),
            ScenePoint(float(cx), float(p), label="C"),
            ScenePoint(tx, ty, label="T"),
        ),
        equal_aspect=True,
    )
    return render_scene(scene, width=456, height=370)


@registers(circle_tangent_chain)
def template_circle_tangent_chain(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for P2 Q4. One circle centred at M(a;0), a
    lattice point E on it, the tangent at E and a point C on that tangent drive
    seven sub-parts: the tangent-radius angle (90°), the tangent's equation, the
    length DM, the value p, the parallelogram point S, an inside/outside test
    after the radius grows, and the isosceles angle ÊTM. Auto 1+2+2+0+2+2+2 = the
    canonical 11; the derivations and the "show that p" (11+9-mark split) are
    hand-marked."""
    v = _circle_chain_values(params)
    a, r, ex, ey, cx = v.a, v.r, v.ex, v.ey, v.cx
    return ProblemCard(
        instruction=(
            rf"$M$ is the centre of the circle ${_x_shift_sq(a)} + y^2 = {r * r}$. "
            rf"$E({ex};{ey})$ and $T$ are points on the circle. $EC$ is a tangent to "
            r"the circle at $E$ and cuts the $x$-axis at $D$. $MT$ is produced to "
            rf"meet the tangent at $C({cx};p)$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(CIRCLE_CHAIN_PARTS, conv), circle_tangent_chain, v, detail
        ),
        graph_svg=_circle_chain_scene(params),
    )


@dataclass(frozen=True)
class _CircleChainValues:
    """The values the circle-and-tangent stem shares with its parts."""

    a: int  # M = (a; 0), the centre
    r: int  # the radius
    dx: int  # ME = (dx; dy), the radius to E
    dy: int
    ex: int  # E, the point of tangency
    ey: int
    cx: int  # C = (cx; p), on the tangent
    p: int
    m: sympy.Rational  # the tangent EC: y = mx + c
    c: sympy.Rational
    d_x: sympy.Rational  # D, where the tangent cuts the x-axis
    dm: sympy.Rational  # the length DM
    sx: int  # S, the parallelogram point
    sy: int
    delta: int  # the radius grows by delta, to r_new
    r_new: int
    ms2: int  # (MS)²
    ms: sympy.Expr  # MS in surd form
    region: str  # S lies "inside" / "outside" the new circle
    angle_etm: float  # ÊTM, in degrees


def _x_shift_sq(a: int) -> str:
    """(x − a)² as written: '(x - 3)^2', '(x + 2)^2', 'x^2'."""
    return rf"(x {_signed(-a)})^2" if a else "x^2"


def _circle_chain_values(params: dict) -> _CircleChainValues:
    model = circle_chain_model(params)
    g = model.givens
    (a, _), (ex, ey) = g["centre"], g["E"]
    tangent, s, inside = model.ask("tangent"), model.ask("S"), model.ask("S_inside")
    ms = inside.result("answer_MS")
    return _CircleChainValues(
        a=a,
        r=inside.result("r"),
        dx=ex - a,
        dy=ey,
        ex=ex,
        ey=ey,
        cx=g["cx"],
        p=int(g["p_shown"]),
        m=tangent.result("tangent_gradient"),
        c=tangent.result("tangent_c"),
        d_x=model.ask("DM").result("D")[0],
        dm=model.ask("DM").result("answer_DM"),
        sx=int(s.result("answer_Sx")),
        sy=int(s.result("answer_Sy")),
        delta=inside.givens["delta"],
        r_new=inside.result("r_new"),
        ms2=int(ms**2),
        ms=ms,
        region=inside.result("answer_region"),
        angle_etm=model.ask("ETM").result("answer_angle_etm"),
    )


def _circle_chain_cem(v: _CircleChainValues, *, conv: Conventions) -> PartText:
    return PartText(
        r"Write down the size of $\hat{CEM}$.",
        [
            _ml(
                r"EC \text{ tangent},\ ME \text{ radius} \Rightarrow ME \perp EC "
                r"\Rightarrow \hat{CEM} = 90^\circ",
                e=1,
            )
        ],
    )


def _circle_chain_tangent(v: _CircleChainValues, *, conv: Conventions) -> PartText:
    a, ex, ey = v.a, v.ex, v.ey
    m_me = sympy.Rational(v.dy, v.dx)  # gradient of radius ME
    m_l, c_l = sympy.latex(v.m), sympy.latex(v.c)
    return PartText(
        r"Determine the equation of the tangent $EC$ in the form $y = mx + c$.",
        [
            # the radius's gradient by hand, the tangent's by the engine
            MemoLine.of(
                Ticked(
                    rf"m_{{ME}} = \frac{{{ey} - 0}}{{{ex} - {_par(a)}}} = "
                    rf"{sympy.latex(m_me)}",
                    hand=1,
                ),
                Ticked(rf"\Rightarrow m_{{EC}} = {m_l}", engine=1),
            ),
            _ml(rf"{ey} = ({m_l})({ex}) + c \Rightarrow c = {c_l}", h=1),
            _ml(line_memo(None, v.m, v.c), e=1),
        ],
    )


def _circle_chain_dm(v: _CircleChainValues, *, conv: Conventions) -> PartText:
    a = v.a
    dxc_l, dm_l = sympy.latex(v.d_x), sympy.latex(v.dm)
    return PartText(
        r"Calculate the length of $DM$.",
        [
            _ml(rf"y = 0:\ {line_rhs(v.m, v.c)} = 0 \Rightarrow D = ({dxc_l};0)", h=1),
            _ml(rf"DM = \left|{a} - {_par_tex(v.d_x)}\right| = {dm_l}", e=2),
        ],
    )


def _circle_chain_p(v: _CircleChainValues, *, conv: Conventions) -> PartText:
    cx, p = v.cx, v.p
    return PartText(
        rf"$C({cx};p)$ lies on the tangent. Show that $p = {p}$.",
        [_ml(on_line_memo("p", v.m, v.c, cx), h=1)],
    )


def _circle_chain_s(v: _CircleChainValues, *, conv: Conventions) -> PartText:
    a, ex, ey, cx, p, sx, sy = v.a, v.ex, v.ey, v.cx, v.p, v.sx, v.sy
    return PartText(
        r"Calculate the coordinates of $S$ if $SEMC$ is a parallelogram and "
        r"$x_S < 0$.",
        [
            _ml(
                rf"\vec{{S}} = \vec{{E}} - \vec{{M}} + \vec{{C}} "
                rf"= ({ex} - {_par(a)} + {_par(cx)};\ {ey} - 0 + {_par(p)})",
                h=1,
            ),
            _each_coordinate(rf"S = ({sx};{sy})"),
        ],
    )


def _circle_chain_s_inside(v: _CircleChainValues, *, conv: Conventions) -> PartText:
    a, r, delta, r_new, sx, sy = v.a, v.r, v.delta, v.r_new, v.sx, v.sy
    ms2, region = v.ms2, v.region
    ms_l = sympy.latex(v.ms)
    reg_sign = ">" if region == "outside" else "<"
    return PartText(
        rf"If the radius of the circle is increased by {delta} units, determine "
        r"whether $S$ lies inside or outside the new circle. Support your answer "
        r"with the necessary calculations.",
        [
            _ml(rf"r_{{\text{{new}}}} = {r} + {delta} = {r_new}", h=1),
            _ml(
                rf"MS = \sqrt{{({a} - ({sx}))^2 + (0 - ({sy}))^2}} "
                rf"= \sqrt{{{ms2}}} = {ms_l}",
                e=1,
            ),
            _ml(
                rf"{ms_l} {reg_sign} {r_new} \Rightarrow S \text{{ lies }} "
                rf"\textbf{{{region}}} \text{{ the new circle}}",
                e=1,
            ),
        ],
    )


def _circle_chain_etm(v: _CircleChainValues, *, conv: Conventions) -> PartText:
    a, r, cx, p = v.a, v.r, v.cx, v.p
    dot = v.dx * (cx - a) + v.dy * p
    wlen2 = (cx - a) ** 2 + p**2
    ang = v.angle_etm
    return PartText(
        r"If $ET$ is drawn, calculate the size of $\hat{ETM}$.",
        [
            _ml(
                rf"ME = MT = {r}\ (\text{{radii}}) \Rightarrow \triangle EMT "
                r"\text{ isosceles}",
                h=1,
            ),
            _ml(
                rf"\cos\hat{{EMT}} = \frac{{\vec{{ME}}\cdot\vec{{MC}}}}"
                rf"{{|\vec{{ME}}||\vec{{MC}}|}} = "
                rf"\frac{{{dot}}}{{{r}\sqrt{{{wlen2}}}}}",
                h=2,
            ),
            _ml(
                rf"\hat{{ETM}} = \frac{{180^\circ - \hat{{EMT}}}}{{2}} "
                rf"\approx {conv.dp2tex(ang)}^\circ",
                e=2,
            ),
        ],
    )


CIRCLE_CHAIN_PARTS = (
    PartSpec("CEM", _circle_chain_cem, default_marks=1),
    PartSpec("tangent", _circle_chain_tangent, default_marks=4),
    PartSpec("DM", _circle_chain_dm, default_marks=3),
    PartSpec("p", _circle_chain_p, default_marks=1),
    PartSpec("S", _circle_chain_s, default_marks=3),
    PartSpec("S_inside", _circle_chain_s_inside, default_marks=3),
    PartSpec("ETM", _circle_chain_etm, default_marks=5),
)


def _diameter_tangent_scene(params: dict) -> str:
    """Schematic diagram for the circle-and-diameter compound: the circle about
    M, the line through T and V produced to S, the diameter TR, the tangent RS
    and the chord VR. Points by letter only; O is in view so the axes show."""
    a, b, r = params["a"], params["b"], params["r"]
    pts = {
        "M": (a, b),
        "T": (params["T_x"], params["T_y"]),
        "V": (params["V_x"], params["V_y"]),
        "R": (params["R_x"], params["R_y"]),
        "S": (params["S_x"], params["S_y"]),
    }
    pts = {k: (float(x), float(y)) for k, (x, y) in pts.items()}
    xs = [a - r, a + r, 0.0] + [x for x, _ in pts.values()]
    ys = [b - r, b + r, 0.0] + [y for _, y in pts.values()]
    padx = max((max(xs) - min(xs)) * 0.1, 1.0)
    pady = max((max(ys) - min(ys)) * 0.1, 1.0)
    t, v, rr, s = pts["T"], pts["V"], pts["R"], pts["S"]
    scene = CartesianScene(
        x_min=min(xs) - padx,
        x_max=max(xs) + padx,
        y_min=min(ys) - pady,
        y_max=max(ys) + pady,
        items=(
            Circle(float(a), float(b), float(r), color=_AG_TRI_COLOR),
            Polyline(points=(t, v, s) if _between(t, v, s) else (t, s, v)),
            Polyline(points=(t, rr)),  # the diameter TMR
            Polyline(points=(rr, s), color=_AG_PERP_COLOR),  # the tangent SR
            Polyline(points=(v, rr)),
            *(ScenePoint(x, y, label=k) for k, (x, y) in pts.items()),
        ),
        equal_aspect=True,
    )
    return render_scene(scene, width=456, height=370)


def _between(p, q, s) -> bool:
    """Whether q lies between p and s on their line."""
    return min(p[0], s[0]) <= q[0] <= max(p[0], s[0])


@registers(circle_diameter_tangent)
def template_circle_diameter_tangent(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2026 May P2 Q4: one circle, a line cutting
    it at T and V, the diameter TMR and the tangent at R drive the centre, T, V,
    the gradient of TR and the tangent; a second circle on a diameter AC gives
    the common chord; a constant k in the equation, the effect on the circle."""
    v = _diameter_tangent_values(params)
    order = "<" if v.t_left else ">"
    return ProblemCard(
        instruction=(
            rf"$M$ is the centre of the circle ${_shift_sq('x', v.a)} + "
            rf"{_shift_sq('y', v.b)} = {v.r**2}$. $TMR$ is a diameter and $SR$ is "
            r"the tangent to the circle at $R$. The line $ST$, with equation "
            rf"$y = {line_rhs(v.line_m, v.line_c)}$, cuts the circle at $T$ and "
            rf"again at $V$, with $x_T {order} x_V$. $VR$ is drawn."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            DIAMETER_TANGENT_PARTS, circle_diameter_tangent, v, detail
        ),
        graph_svg=_diameter_tangent_scene(params),
    )


@dataclass(frozen=True)
class _DiameterTangentValues:
    """The values the circle-and-diameter stem shares with its parts."""

    a: int  # M = (a; b), the centre
    b: int
    r: int
    line_m: sympy.Integer  # the line ST: y = line_m·x + line_c
    line_c: sympy.Integer
    t_left: bool  # x_T < x_V
    t: tuple[int, int]
    v: tuple[int, int]
    grad_tr: sympy.Rational
    rr: tuple[int, int]  # R, the far end of the diameter
    tangent_m: sympy.Rational
    tangent_c: sympy.Rational
    A: tuple[int, int]  # the second circle's diameter AC
    C: tuple[int, int]
    chord_m: sympy.Rational
    chord_c: sympy.Rational
    k_sign: int  # +k (smaller) or −k (larger) on the left


def _shift_sq(var: str, a: int) -> str:
    """(x − a)² as written: '(x - 3)^2', '(y + 2)^2', 'x^2'."""
    return rf"({var} {_signed(-a)})^2" if a else rf"{var}^2"


def _diameter_tangent_values(params: dict) -> _DiameterTangentValues:
    model = diameter_tangent_model(params)
    g = model.givens
    centre, t, v = model.ask("centre"), model.ask("T"), model.ask("V")
    tangent, chord = model.ask("tangent"), model.ask("chord")
    return _DiameterTangentValues(
        a=centre.result("M_x"),
        b=centre.result("M_y"),
        r=int(sympy.sqrt(centre.result("radius_sq"))),
        line_m=g["line_m"],
        line_c=g["line_c"],
        t_left=g["t_side"] == "left",
        t=(t.result("T_x"), t.result("T_y")),
        v=(v.result("V_x"), v.result("V_y")),
        grad_tr=model.ask("grad_TR").result("grad_TR"),
        rr=(tangent.result("R_x"), tangent.result("R_y")),
        tangent_m=tangent.result("tangent_m"),
        tangent_c=tangent.result("tangent_c"),
        A=g["A"],
        C=g["C"],
        chord_m=chord.result("chord_m"),
        chord_c=chord.result("chord_c"),
        k_sign=g["k_sign"],
    )


def _dt_centre(v: _DiameterTangentValues) -> PartText:
    return PartText(
        r"Write down the coordinates of $M$, the centre of the circle.",
        [_each_coordinate(rf"M({v.a};{v.b})")],
    )


def _poly_tex(coeffs) -> str:
    """A polynomial in x from its coefficients, highest power first."""
    deg = len(coeffs) - 1
    terms = []
    for i, k in enumerate(coeffs):
        power = deg - i
        if k == 0:
            continue
        body = {0: sympy.latex(abs(k)), 1: f"{_coef(abs(k))}x"}.get(
            power, f"{_coef(abs(k))}x^{power}"
        )
        if not terms:
            terms.append(f"-{body}" if k < 0 else body)
        else:
            terms.append(f"{'-' if k < 0 else '+'} {body}")
    return " ".join(terms) or "0"


def _dt_t(v: _DiameterTangentValues) -> PartText:
    a, b, r, m, c = v.a, v.b, v.r, v.line_m, v.line_c
    x = sympy.Symbol("x")
    quad = sympy.Poly(sympy.expand((x - a) ** 2 + (m * x + c - b) ** 2 - r**2), x)
    lead = quad.all_coeffs()[0]
    monic = [k / lead for k in quad.all_coeffs()]
    (tx, ty), vx = v.t, v.v[0]
    steps = [
        _ml(rf"{_shift_sq('x', a)} + ({line_rhs(m, c - b)})^2 = {r**2}", h=1),
        _ml(rf"{_poly_tex(quad.all_coeffs())} = 0", h=1),  # standard form
    ]
    if lead != 1:
        steps.append(rf"{_poly_tex(monic)} = 0")
    steps += [
        rf"(x {_signed(-tx)})(x {_signed(-vx)}) = 0",
        _ml(
            rf"x = {tx} \text{{ or }} x = {vx};\quad "
            rf"x_T {'<' if v.t_left else '>'} x_V \Rightarrow x_T = {tx}",
            e=1,
        ),
        _ml(on_line_memo("y_T", m, c, tx) + rf" \Rightarrow T({tx};{ty})", e=1),
    ]
    return PartText(r"Determine the coordinates of $T$.", steps)


def _dt_t_show(v: _DiameterTangentValues) -> PartText:
    """ "T" with its coordinates printed: the substitution, the standard form, the
    factors and y_T earn the marks, by hand."""
    substituted, standard, *monic, factors, choose_x, y_t = _dt_t(v).memo_steps
    return PartText(
        rf"Show that $T$ is the point $({v.t[0]}; {v.t[1]})$.",
        [
            substituted,
            standard,
            *monic,
            _ml(factors, h=1),
            str(choose_x),
            _ml(str(y_t), h=1),
        ],
    )


def _dt_v(v: _DiameterTangentValues) -> PartText:
    (vx, vy), m, c = v.v, v.line_m, v.line_c
    return PartText(
        r"Write down the coordinates of $V$.",
        [
            rf"x_V = {vx}:\ " + on_line_memo("y_V", m, c, vx),
            _each_coordinate(rf"V({vx};{vy})"),
        ],
    )


def _dt_grad_tr(v: _DiameterTangentValues) -> PartText:
    return PartText(
        r"Calculate the gradient of $TR$.",
        [
            _ml(
                rf"m_{{TR}} = m_{{TM}} = \frac{{{v.t[1]} - {_par(v.b)}}}"
                rf"{{{v.t[0]} - {_par(v.a)}}}",
                h=1,
            ),
            _ml(rf"m_{{TR}} = {sympy.latex(v.grad_tr)}", e=1),
        ],
    )


def _dt_tangent(v: _DiameterTangentValues) -> PartText:
    (tx, ty), (rx, ry) = v.t, v.rr
    return PartText(
        r"Determine the equation of $SR$, the tangent to the circle at $R$, in the "
        r"form $y = mx + c$.",
        [
            _each_coordinate(
                rf"M \text{{ is the midpoint of }} TR:\ R = (2({v.a}) - {_par(tx)};\ "
                rf"2({v.b}) - {_par(ty)}) = ({rx};{ry})"
            ),
            MemoLine.of(  # the gradient by the engine, the reason by hand
                Ticked(
                    rf"m_{{SR}} = -\frac{{1}}{{m_{{TR}}}} = {sympy.latex(v.tangent_m)}",
                    engine=1,
                ),
                Ticked(r"\quad (\text{tangent} \perp \text{radius})", hand=1),
            ),
            intercept_memo(v.tangent_m, v.rr),
            _ml(line_memo("SR", v.tangent_m, v.tangent_c), e=1),
        ],
    )


def _expanded(D, E, F) -> str:
    """x² + Dx + y² + Ey + F as written."""
    out = "x^2"
    if D:
        out += rf" {'-' if D < 0 else '+'} {_coef(abs(D))}x"
    out += " + y^2"
    if E:
        out += rf" {'-' if E < 0 else '+'} {_coef(abs(E))}y"
    if F:
        out += rf" {_signed(F)}"
    return out


def _linear_xy(p, q, g) -> str:
    """px + qy + g as written, zero terms dropped."""
    terms = [(p, "x"), (q, "y"), (g, "")]
    out = ""
    for k, var in terms:
        if k == 0:
            continue
        body = f"{_coef(abs(k))}{var}" if var else f"{abs(k)}"
        sign = "-" if k < 0 else "+"
        out += f"{sign} {body} " if out else f"{'-' if k < 0 else ''}{body} "
    return out.strip()


def _dt_chord(v: _DiameterTangentValues) -> PartText:
    a, b, r, A, C = v.a, v.b, v.r, v.A, v.C
    D, E, F = -2 * a, -2 * b, a * a + b * b - r * r
    P, Q, G = -(A[0] + C[0]), -(A[1] + C[1]), A[0] * C[0] + A[1] * C[1]
    first, second = _expanded(D, E, F), _expanded(P, Q, G)
    nx, ny = sympy.Rational(A[0] + C[0], 2), sympy.Rational(A[1] + C[1], 2)
    rho_sq = sympy.Rational((A[0] - C[0]) ** 2 + (A[1] - C[1]) ** 2, 4)
    return PartText(
        rf"A second circle passes through $A({A[0]};{A[1]})$, $B(x;y)$ and "
        rf"$C({C[0]};{C[1]})$, with $AC$ a diameter of it. It cuts the circle "
        rf"${first} = 0$ at two points. Determine the equation of the line through "
        r"these two points, in the form $y = mx + c$.",
        [
            _ml(midpoint_memo("N", A, C), h=1),
            _ml(length_memo("AC", A, C), h=1),
            _ml(
                rf"{_shift_sq('x', nx)} + {_shift_sq('y', ny)} = "
                rf"\left(\frac{{AC}}{{2}}\right)^2 = {sympy.latex(rho_sq)}",
                h=1,
            ),
            rf"{second} = 0",
            _ml(rf"{second} = {first}", h=1),  # the two circles equated
            rf"{_linear_xy(P - D, Q - E, G - F)} = 0",
            _ml(line_memo(None, v.chord_m, v.chord_c), e=2),
        ],
    )


def _dt_k_effect(v: _DiameterTangentValues) -> PartText:
    r_sq, a, b = v.r**2, v.a, v.b
    lhs = rf"{_shift_sq('x', a)} + {_shift_sq('y', b)}"
    if v.k_sign > 0:
        q = rf"${lhs} + k = {r_sq}$ with $0 < k < {r_sq}$"
        steps = [
            rf"{lhs} = {r_sq} - k,\quad 0 < {r_sq} - k < {r_sq}",
            _ml(r"\text{the radius gets }\textbf{smaller}", e=1),
        ]
    else:
        q = rf"${lhs} - k = {r_sq}$ with $k > 0$"
        steps = [
            rf"{lhs} = {r_sq} + k > {r_sq}",
            _ml(r"\text{the radius gets }\textbf{larger}", e=1),
        ]
    return PartText(
        rf"When the circle's equation becomes {q}, does the circle get larger or "
        r"smaller?",
        steps,
    )


DIAMETER_TANGENT_PARTS = (
    PartSpec("centre", _dt_centre, default_marks=2),
    PartSpec("T", _dt_t, default_marks=4),
    PartSpec("V", _dt_v, default_marks=2),
    PartSpec("grad_TR", _dt_grad_tr, default_marks=2),
    PartSpec("tangent", _dt_tangent, default_marks=5),
    PartSpec("chord", _dt_chord, default_marks=6),
    PartSpec("k_effect", _dt_k_effect, default_marks=1),
    PartSpec("T_show", _dt_t_show, default_marks=4, paper_only=True),
)


def _pt(p) -> str:
    """(x;y) as LaTeX, fractions and all."""
    return rf"({sympy.latex(p[0])};{sympy.latex(p[1])})"


def _parallel_scene(params: dict) -> str:
    """Schematic diagram for the parallel-lines compound: AS produced past S, LF
    from L (past G) to F, AE and SF. Points by letter only; O is in view so the
    axes show."""
    A, (bx, by), S = params["A"], params["B"], params["S"]
    c, f, g, t = params["c"], params["f"], params["G_x"], params["T_x"]
    E = (params["E_x"], params["E_y"])
    L = (g + (g - E[0]) / 2, params["lf_m"] * (g + (g - E[0]) / 2) + f)
    s_far = (S[0] + (S[0] - A[0]) / 8, S[1] + (S[1] - A[1]) / 8)
    pts = {
        "A": A,
        "B": (bx, by),
        "C": (0, c),
        "S": S,
        "L": L,
        "G": (g, 0),
        "T": (t, 0),
        "E": E,
        "F": (0, f),
    }
    pts = {k: (float(x), float(y)) for k, (x, y) in pts.items()}
    far = (float(s_far[0]), float(s_far[1]))
    xs = [0.0, far[0]] + [x for x, _ in pts.values()]
    ys = [0.0, far[1]] + [y for _, y in pts.values()]
    padx = max((max(xs) - min(xs)) * 0.1, 1.0)
    pady = max((max(ys) - min(ys)) * 0.1, 1.0)
    scene = CartesianScene(
        x_min=min(xs) - padx,
        x_max=max(xs) + padx,
        y_min=min(ys) - pady,
        y_max=max(ys) + pady,
        items=(
            Polyline(points=(pts["A"], far), color=_AG_TRI_COLOR),  # AS
            Polyline(points=(pts["L"], pts["F"]), color=_AG_TRI_COLOR),  # LF
            Polyline(points=(pts["A"], pts["E"])),
            Polyline(points=(pts["S"], pts["F"]), color=_AG_PERP_COLOR),
            *(ScenePoint(x, y, label=k) for k, (x, y) in pts.items()),
        ),
        equal_aspect=True,
    )
    return render_scene(scene, width=456, height=370)


@registers(parallel_lines_circle)
def template_parallel_lines_circle(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2026 May P2 Q3: AS through C with B the
    midpoint of AC, LF parallel to it through F, AE meeting LF at E, the circle
    through C, S and F, and the angle AEG."""
    v = _parallel_values(params)
    return ProblemCard(
        instruction=(
            rf"$AS$ meets the $y$-axis at $C(0;{v.c})$, and $B{_pt(v.B)}$ is the "
            rf"midpoint of $AC$. $F$ is the point $(0;{v.f})$. $LF$ is parallel to "
            r"$AS$ and meets the $x$-axis at $G$. $E$ lies on $LF$, and the equation "
            rf"of $AE$ is $y = {line_rhs(v.ae_m, v.ae_c)}$. $AE$ meets the $x$-axis "
            r"at $T$. $SF$ is drawn."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(PARALLEL_PARTS, conv), parallel_lines_circle, v, detail
        ),
        graph_svg=_parallel_scene(params),
    )


@dataclass(frozen=True)
class _ParallelValues:
    """The values the parallel-lines stem shares with its parts."""

    c: int  # C = (0; c)
    f: int  # F = (0; f)
    B: tuple[int, int]
    A: tuple[int, int]
    m: sympy.Rational  # AS and LF
    ae_m: sympy.Rational  # AE: y = ae_m·x + ae_c
    ae_c: sympy.Rational
    E: tuple[int, int]
    S: tuple[sympy.Rational, sympy.Rational]
    m_fs: sympy.Rational
    circle_k: sympy.Rational  # the centre (0; k)
    r_sq: sympy.Rational
    angle: float  # ∠AEG


def _parallel_values(params: dict) -> _ParallelValues:
    return _ParallelValues(
        c=params["c"],
        f=params["f"],
        B=tuple(params["B"]),
        A=tuple(params["A"]),
        m=params["m_AS"],
        ae_m=params["ae_m"],
        ae_c=params["ae_c"],
        E=(params["E_x"], params["E_y"]),
        S=tuple(params["S"]),
        m_fs=params["m_FS"],
        circle_k=params["circle_k"],
        r_sq=params["r_sq"],
        angle=params["angle_AEG"],
    )


def _pl_a(v: _ParallelValues) -> PartText:
    (bx, by), (ax, ay) = v.B, v.A
    return PartText(
        r"Calculate the coordinates of $A$.",
        [
            # the midpoint formula by hand, each coordinate by the engine
            MemoLine.of(
                Ticked(rf"\frac{{x_A + 0}}{{2}} = {bx}", hand=1),
                Ticked(rf" \Rightarrow x_A = {ax}", engine=1),
            ),
            _ml(rf"\frac{{y_A + {_par(v.c)}}}{{2}} = {by} \Rightarrow y_A = {ay}", e=1),
            rf"A({ax};{ay})",
        ],
    )


def _pl_lf(v: _ParallelValues) -> PartText:
    return PartText(
        r"Determine the equation of $LF$.",
        [
            _ml(gradient_memo("AS", v.B, (0, v.c)), h=1),
            _ml(
                rf"m_{{LF}} = m_{{AS}} = {sympy.latex(v.m)}\quad (LF \parallel AS)", e=1
            ),
            _ml(
                rf"c = {v.f}\ (F \text{{ on the }} y\text{{-axis}}):\ "
                + line_memo("LF", v.m, v.f),
                e=1,
            ),
        ],
    )


def _pl_e(v: _ParallelValues) -> PartText:
    ex, ey = v.E
    return PartText(
        r"Calculate the coordinates of $E$.",
        [
            _ml(rf"{line_rhs(v.ae_m, v.ae_c)} = {line_rhs(v.m, v.f)}", h=1),
            _ml(
                rf"{_coef(v.ae_m - v.m)}x = {sympy.latex(v.f - v.ae_c)} "
                rf"\Rightarrow x_E = {ex}",
                e=1,
            ),
            _ml(on_line_memo("y_E", v.m, v.f, ex) + rf" \Rightarrow E({ex};{ey})", e=1),
        ],
    )


def _pl_circle(v: _ParallelValues) -> PartText:
    C, F = (0, v.c), (0, v.f)
    r = sympy.sqrt(v.r_sq)
    return PartText(
        rf"Given that $S{_pt(v.S)}$, determine the equation of the circle that "
        r"passes through $C$, $S$ and $F$.",
        [
            _ml(
                rf"m_{{FS}} = \frac{{{sympy.latex(v.S[1])} - {_par(v.f)}}}"
                rf"{{{sympy.latex(v.S[0])} - 0}} = {sympy.latex(v.m_fs)}",
                h=1,
            ),
            _ml(
                rf"m_{{AS}} \times m_{{FS}} = ({sympy.latex(v.m)})"
                rf"({sympy.latex(v.m_fs)}) = -1 \Rightarrow \hat{{CSF}} = 90^\circ",
                h=1,
            ),
            _ml(
                r"CF \text{ is a diameter}\quad (\text{converse } \angle \text{ in "
                r"semicircle})",
                h=1,
            ),
            _ml(
                midpoint_memo(r"\text{centre}", C, F)
                + rf",\quad r = \frac{{CF}}{{2}} = {sympy.latex(r)}",
                e=1,
            ),
            _ml(rf"x^2 + {_shift_sq('y', v.circle_k)} = {sympy.latex(v.r_sq)}", e=1),
        ],
    )


def _pl_angle(v: _ParallelValues, *, conv: Conventions) -> PartText:
    deg = conv.dp2_trim
    t_ae = round(lines.inclination(v.ae_m), 2)
    t_lf = round(lines.inclination(v.m), 2)
    hi, lo = (
        (r"\theta_{LF}", r"\theta_{AE}")
        if t_lf > t_ae
        else (
            r"\theta_{AE}",
            r"\theta_{LF}",
        )
    )
    return PartText(
        r"Calculate the size of $\hat{AEG}$.",
        [
            *_ticked(
                inclination_memo(v.ae_m, "m_{AE}", r"\theta_{AE}", conv=conv),
                (0, 1),
                (1, 0),
            ),
            *_ticked(
                inclination_memo(v.m, "m_{LF}", r"\theta_{LF}", conv=conv),
                (0, 0),
                (1, 0),
            ),
            _ml(
                rf"\hat{{AEG}} = {hi} - {lo} = {deg(max(t_ae, t_lf))}^\circ - "
                rf"{deg(min(t_ae, t_lf))}^\circ = {deg(v.angle)}^\circ",
                e=1,
            ),
        ],
    )


PARALLEL_PARTS = (
    PartSpec("A", _pl_a, default_marks=3),
    PartSpec("LF", _pl_lf, default_marks=3),
    PartSpec("E", _pl_e, default_marks=3),
    PartSpec("circle", _pl_circle, default_marks=5),
    PartSpec("angle", _pl_angle, default_marks=4),
)


# ── analytic geometry (ladder 7) ──────────────────────────────────────────────
@registers(analytic_geometry_triangle)
def template_analytic_geometry_triangle(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    x1, y1 = params["x1"], params["y1"]
    x2, y2 = params["x2"], params["y2"]
    x3, y3 = params["x3"], params["y3"]
    mx, my = sympy.latex(params["midpoint_x"]), sympy.latex(params["midpoint_y"])
    grad = sympy.latex(params["gradient_ac"])
    dist = sympy.latex(params["distance_bc"])
    dist_sq = (x3 - x2) ** 2 + (y3 - y2) ** 2
    area = sympy.latex(params["area"])
    area2 = x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2)
    full = [
        rf"M_{{BC}} = \left(\frac{{{x2} + {_par(x3)}}}{{2}};\ "
        rf"\frac{{{y2} + {_par(y3)}}}{{2}}\right) = ({mx};\ {my})",
        rf"m_{{AC}} = \frac{{{y3} - {_par(y1)}}}{{{x3} - {_par(x1)}}} = {grad}",
        rf"BC = \sqrt{{({x3} - {_par(x2)})^2 + ({y3} - {_par(y2)})^2}} "
        rf"= \sqrt{{{dist_sq}}}"
        + ("" if dist == rf"\sqrt{{{dist_sq}}}" else f" = {dist}"),
        rf"\text{{area}} = \tfrac12\left|{x1}({y2} - {_par(y3)}) "
        rf"{_signed(x2)}({y3} - {_par(y1)}) {_signed(x3)}({y1} - {_par(y2)})\right| "
        rf"= \tfrac12\left|{area2}\right| = {area}",
    ]
    return ProblemCard(
        instruction=(
            r"For $\triangle ABC$ with the vertices shown, find the midpoint of "
            r"$BC$, the gradient of $AC$, the length of $BC$, and the area of the "
            r"triangle."
        ),
        display_math=(rf"A({x1};\ {y1}),\quad B({x2};\ {y2}),\quad C({x3};\ {y3})"),
        worked_steps=full if detail == "full" else full[1:],
    )


@registers(line_equation)
def template_line_equation(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    relation = params["relation"]
    mL = sympy.latex(params["given_gradient"])
    req = sympy.latex(params["required_gradient"])
    c = sympy.latex(params["c"])
    px, py = params["px"], params["py"]
    if relation == "parallel":
        grad_step = rf"m = m_L = {mL}\quad(\text{{parallel}})"
    else:
        grad_step = rf"m = -\frac{{1}}{{m_L}} = {req}\quad(\text{{perpendicular}})"
    full = [
        rf"m_L = {mL}",
        grad_step,
        rf"c = {py} - ({req})({px}) = {c}",
        params["equation_latex"],
    ]
    return ProblemCard(
        instruction=(
            rf"Find the equation of the line through $P{params['point_latex']}$ that "
            rf"is {relation} to the line $L$ through the two points shown."
        ),
        display_math=rf"L:\ {params['given_line_latex']}",
        worked_steps=full if detail == "full" else full[1:],
    )


@registers(circle_equation)
def template_circle_equation(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = circle_equation_model(params)
    equation = m.givens["equation"]
    x, y = sympy.symbols("x y")
    poly = sympy.Poly(equation, x, y)
    D, E, F = (poly.coeff_monomial(t) for t in (x, y, 1))
    ask = m.ask("centre_radius")
    h, k = ask.result("centre_x"), ask.result("centre_y")
    r = sympy.latex(ask.result("radius"))
    rsq = ask.result("radius_sq")
    hh = sympy.Rational(D, 2)
    ee = sympy.Rational(E, 2)
    full = [
        rf"(x^2 {_signed(D)}x) + (y^2 {_signed(E)}y) = {-F}",
        rf"\left(x {_signed(hh)}\right)^2 + "
        rf"\left(y {_signed(ee)}\right)^2 = {rsq}",
        rf"\text{{centre}} = \left(-\tfrac{{{D}}}{{2}};\ -\tfrac{{{E}}}{{2}}\right) "
        rf"= ({h};\ {k})",
        rf"r = \sqrt{{{rsq}}} = {r}",
    ]
    return ProblemCard(
        instruction=(
            r"Find the coordinates of the centre and the length of the radius of "
            r"the circle by completing the square."
        ),
        display_math=rf"{sympy.latex(equation)} = 0",
        worked_steps=full if detail == "full" else full[2:],
    )


@registers(circle_tangent)
def template_circle_tangent(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m = circle_tangent_model(params)
    (h, k), (px, py) = m.givens["centre"], m.givens["point"]
    ask = m.ask("tangent")
    m_tan = ask.result("tangent_gradient")
    rg = sympy.latex(ask.result("radius_gradient"))
    tg = sympy.latex(m_tan)
    c = sympy.latex(ask.result("c"))
    centre_tex, point_tex = rf"C({h};\ {k})", rf"P({px};\ {py})"
    full = [
        rf"m_{{CP}} = \frac{{{py} - {_par(k)}}}{{{px} - {_par(h)}}} = {rg}",
        rf"m_{{\text{{tan}}}} = -\frac{{1}}{{m_{{CP}}}} = {tg}",
        rf"c = {py} - {_par_tex(m_tan)}({px}) = {c}",
        rf"y = {sympy.latex(ask.result('tangent_rhs'))}",
    ]
    return ProblemCard(
        instruction=(
            rf"${point_tex}$ lies on the circle with centre "
            rf"${centre_tex}$. Find the equation of the tangent to the "
            rf"circle at $P$."
        ),
        display_math=(rf"{centre_tex},\quad {point_tex}"),
        worked_steps=full if detail == "full" else full[1:],
    )


@registers(angle_between_lines)
def template_angle_between_lines(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    m1, m2 = sympy.latex(params["m1"]), sympy.latex(params["m2"])
    t1, t2 = params["theta1"], params["theta2"]
    ab = params["angle_between"]
    deg = conv.dp2_trim
    full = [
        rf"m_{{AB}} = {m1},\quad m_{{CD}} = {m2}",
        rf"\theta_1 = \tan^{{-1}} m_{{AB}} = {deg(t1)}^\circ,\quad "
        rf"\theta_2 = \tan^{{-1}} m_{{CD}} = {deg(t2)}^\circ",
        rf"\theta = |\theta_1 - \theta_2| \to {deg(ab)}^\circ\ (\text{{acute}})",
    ]
    return ProblemCard(
        instruction=(
            r"Find the acute angle between lines $AB$ and $CD$, working through "
            r"their inclinations."
        ),
        display_math=(
            rf"AB:\ {params['line_ab_latex']} \\ CD:\ {params['line_cd_latex']}"
        ),
        worked_steps=full if detail == "full" else full[1:],
    )


@registers(inclination_angle)
def template_inclination_angle(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    x1, y1 = params["x1"], params["y1"]
    x2, y2 = params["x2"], params["y2"]
    m_tex = params["gradient_latex"]
    grad_step = rf"m = \frac{{{y2} - ({y1})}}{{{x2} - ({x1})}} = {m_tex}"
    full = [grad_step, *inclination_memo(params["gradient"], conv=conv)]
    return ProblemCard(
        instruction=(
            r"Find the gradient of line $AB$ and its angle of inclination $\theta$ "
            r"(the angle $AB$ makes with the positive $x$-axis, "
            rf"$0^\circ {conv.le} \theta < 180^\circ$). Round the angle to two "
            r"decimals."
        ),
        display_math=params["points_latex"],
        worked_steps=full if detail == "full" else full[1:],
    )


@registers(perpendicular_foot)
def template_perpendicular_foot(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    A, B = params["A"], params["B"]
    px, py = params["px"], params["py"]
    fx, fy = params["foot_x"], params["foot_y"]
    m_l = params["gradient"]
    m_perp = sympy.Rational(B, A)
    full = [
        rf"L:\ {params['line_latex']}\ \Rightarrow\ "
        rf"m_L = -\frac{{{A}}}{{{B}}} = {sympy.latex(m_l)}",
        rf"m_\perp = -\frac{{1}}{{m_L}} = {sympy.latex(m_perp)}",
        rf"\text{{perpendicular through }} P:\ y - ({py}) = "
        rf"{sympy.latex(m_perp)}\,(x - ({px}))",
        rf"\text{{solve with }} L\ \Rightarrow\ F = ({fx};\ {fy})",
    ]
    return ProblemCard(
        instruction=(
            rf"The point ${params['point_latex']}$ and the line $L$ are given. Find "
            rf"the coordinates of the foot of the perpendicular from $P$ to $L$ (the "
            rf"point on $L$ closest to $P$)."
        ),
        display_math=rf"L:\ {params['line_latex']},\quad {params['point_latex']}",
        worked_steps=full if detail == "full" else full[1:],
    )


@registers(circumcentre)
def template_circumcentre(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    ax, ay = params["ax"], params["ay"]
    bx, by = params["bx"], params["by"]
    cx, cy = params["cx"], params["cy"]
    h, k = params["centre_x"], params["centre_y"]
    a1, b1 = 2 * (bx - ax), 2 * (by - ay)
    c1 = (bx**2 + by**2) - (ax**2 + ay**2)
    a2, b2 = 2 * (cx - bx), 2 * (cy - by)
    c2 = (cx**2 + cy**2) - (bx**2 + by**2)
    full = [
        r"\text{let } P(x;\ y),\ \text{ then } |PA|^2 = |PB|^2 = |PC|^2",
        rf"|PA|^2 = |PB|^2:\quad {a1}x {_signed(b1)}y = {c1}\quad(1)",
        rf"|PB|^2 = |PC|^2:\quad {a2}x {_signed(b2)}y = {c2}\quad(2)",
        rf"\text{{solve (1) and (2)}}\ \Rightarrow\ P = ({h};\ {k})",
    ]
    return ProblemCard(
        instruction=(
            r"Find the coordinates of the point $P$ that is equidistant from the "
            r"three points $A$, $B$ and $C$ (the circumcentre of $\triangle ABC$)."
        ),
        display_math=params["points_latex"],
        worked_steps=full if detail == "full" else full[1:],
    )


def _general_form_tex(expr) -> str:
    """x² + y² + Dx + Ey + F as the paper writes it: 'x^2 + y^2 - 2x - 6y - 30'."""
    x, y = sympy.symbols("x y")
    poly = sympy.Poly(expr, x, y)
    out = "x^2 + y^2"
    for coeff, var in ((poly.coeff_monomial(x), "x"), (poly.coeff_monomial(y), "y")):
        if coeff:
            out += f" {'-' if coeff < 0 else '+'} {_coef(abs(coeff))}{var}"
    f0 = poly.coeff_monomial(1)
    return out + (f" {_signed(f0)}" if f0 else "")


@dataclass(frozen=True)
class _PerpTangentsValues:
    """The values the circle-with-perpendicular-tangents stem shares with its
    parts, read from the model."""

    m: tuple  # the centre M
    p: tuple  # P, the point of tangency of ST
    end: tuple  # L, the far end of the diameter through P
    r: tuple  # R(d; y_R), printed
    t: tuple  # T, where the tangents at P and R meet
    circle: sympy.Expr  # the printed general form's "= 0" side
    radius_sq: int
    d_positive: bool
    model: ProblemModel


def _perp_tangents_values(params: dict) -> _PerpTangentsValues:
    model = perp_tangents_model(params)
    g = model.givens
    m, p = g["centre"], g["P"]
    end = model.ask("diameter_end")
    r = (g["d_shown"], g["R_y"])
    return _PerpTangentsValues(
        m=m,
        p=p,
        end=(end.result("L_x"), end.result("L_y")),
        r=r,
        t=(p[0] + r[0] - m[0], p[1] + r[1] - m[1]),  # MPTR is a square
        circle=g["circle_shown"],
        radius_sq=model.ask("equation").result("radius_sq"),
        d_positive=g["d_shown"] > 0,
        model=model,
    )


def _perp_tangents_scene(v: _PerpTangentsValues) -> str:
    """Schematic diagram: the circle about M, the diameter PL and the chord LR
    each drawn down to the x-axis (at Q and V), the tangent ST at P and the
    tangent TR. Points by letter only."""
    el = v.end
    s = (2 * v.p[0] - v.t[0], 2 * v.p[1] - v.t[1])  # past P, away from T

    def axis(q):
        grad = lines.gradient(q, el)
        return (lines.x_intercept(grad, lines.intercept(grad, el)), 0)

    pts = {"M": v.m, "P": v.p, "L": el, "R": v.r, "T": v.t, "S": s}
    pts |= {"Q": axis(v.p), "V": axis(v.r)}
    pts = {k: (float(x), float(y)) for k, (x, y) in pts.items()}
    r = float(sympy.sqrt(v.radius_sq))
    mx, my = pts["M"]
    xs = [mx - r, mx + r, 0.0] + [x for x, _ in pts.values()]
    ys = [my - r, my + r, 0.0] + [y for _, y in pts.values()]
    padx = max((max(xs) - min(xs)) * 0.1, 1.0)
    pady = max((max(ys) - min(ys)) * 0.1, 1.0)

    def along(*names):  # collinear points, in order along their line
        return tuple(sorted((pts[n] for n in names), key=lambda q: q[0]))

    scene = CartesianScene(
        x_min=min(xs) - padx,
        x_max=max(xs) + padx,
        y_min=min(ys) - pady,
        y_max=max(ys) + pady,
        items=(
            Circle(mx, my, r, color=_AG_TRI_COLOR),
            Polyline(points=along("P", "L", "Q")),  # the diameter, to the axis
            Polyline(points=along("R", "L", "V")),
            Polyline(points=along("S", "P", "T"), color=_AG_PERP_COLOR),
            Polyline(points=(pts["T"], pts["R"]), color=_AG_PERP_COLOR),
            *(ScenePoint(x, y, label=k) for k, (x, y) in pts.items()),
        ),
        equal_aspect=True,
    )
    return render_scene(scene, width=456, height=370)


@registers(circle_perpendicular_tangents)
def template_circle_perpendicular_tangents(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2024 November P2 Q4: a circle with a general
    centre, P on it and the tangent ST there, the diameter PL, and R a quarter turn
    from P, where the tangent TR meets ST. Six parts: L, the tangent, the
    equation (shown), d (shown), L̂ by inclinations, and PT ⊥ RT. Auto
    2+3+1+0+5+2 = 13 of 20; the derivations and both show-thats are hand-marked."""
    v = _perp_tangents_values(params)
    (a, b), (px, py), (_, ry) = v.m, v.p, v.r
    sign = ">" if v.d_positive else "<"
    return ProblemCard(
        instruction=(
            rf"$M({a};{b})$ is the centre of a circle through $P({px};{py})$. "
            r"$ST$ is the tangent to the circle at $P$. $L$ and "
            rf"$R(d;{ry})$, with $d {sign} 0$, also lie on the circle, and $PL$ is a "
            r"diameter. $PL$ and $RL$ cut the $x$-axis at $Q$ and $V$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(PERP_TANGENTS_PARTS, conv),
            circle_perpendicular_tangents,
            v,
            detail,
        ),
        graph_svg=_perp_tangents_scene(v),
    )


def _perp_tangents_diameter_end(v: _PerpTangentsValues) -> PartText:
    (a, b), (px, py), (lx, ly) = v.m, v.p, v.end
    return PartText(
        r"Write down the coordinates of $L$.",
        [
            _each_coordinate(
                rf"M \text{{ is the midpoint of }} PL:\ L = "
                rf"(2({a}) - {_par(px)};\ 2({b}) - {_par(py)}) = ({lx};{ly})"
            ),
        ],
    )


def _perp_tangents_tangent(v: _PerpTangentsValues) -> PartText:
    ask = v.model.ask("tangent")
    m_mp, m, c = (ask.result(k) for k in ("m_MP", "tangent_m", "tangent_c"))
    return PartText(
        r"Determine the equation of the tangent $ST$ in the form $y = mx + c$.",
        [
            _ml(gradient_memo("MP", v.p, v.m), e=1),
            _ml(
                perpendicular_memo("ST", "MP", m_mp)
                + r"\quad (\text{tangent} \perp \text{radius})",
                e=1,
            ),
            _ml(intercept_memo(m, v.p), h=1),
            _ml(line_memo("ST", m, c), e=1),
        ],
    )


def _perp_tangents_equation(v: _PerpTangentsValues) -> PartText:
    (a, b), (px, py) = v.m, v.p

    def opened(var: str, h: int) -> str:  # (var − h)² multiplied out, term by term
        return rf"{var}^2 {_signed(-2 * h)}{var} + {h * h}" if h else rf"{var}^2"

    shown = _general_form_tex(v.circle)
    return PartText(
        rf"Show that the equation of the circle is ${shown} = 0$.",
        [
            _ml(
                rf"r^2 = MP^2 = ({px} - {_par(a)})^2 + ({py} - {_par(b)})^2 "
                rf"= {v.radius_sq}",
                e=1,
            ),
            _ml(rf"{_shift_sq('x', a)} + {_shift_sq('y', b)} = {v.radius_sq}", h=1),
            _ml(rf"{opened('x', a)} + {opened('y', b)} = {v.radius_sq}", h=1),
            _ml(rf"{shown} = 0", h=1),
        ],
    )


def _perp_tangents_d(v: _PerpTangentsValues) -> PartText:
    x, y = sympy.symbols("x y")
    d, ry = v.r
    quad = sympy.expand(v.circle.subs(y, ry))
    other = next(iter(v.model.ask("d").result("xs_R") - {d}))
    sign = ">" if v.d_positive else "<"
    return PartText(
        rf"Show that $d = {d}$.",
        [
            _ml(
                rf"y = {ry}:\ {sympy.latex(quad, order='lex').replace('x', 'd')} = 0",
                h=1,
            ),
            rf"(d {_signed(-d)})(d {_signed(-other)}) = 0",
            _ml(
                rf"d = {d} \text{{ or }} d = {other};\ d {sign} 0 \Rightarrow d = {d}",
                h=1,
            ),
        ],
    )


def _perp_tangents_angle_l(v: _PerpTangentsValues, *, conv: Conventions) -> PartText:
    ask = v.model.ask("angle_l")
    m_pl, m_rl = ask.result("m_PL"), ask.result("m_RL")
    t_pl, t_rl = ask.result("incl_PL"), ask.result("incl_RL")
    return PartText(
        r"Calculate the size of $\hat{L}$.",
        [
            _ml(gradient_memo("PL", v.p, v.end), e=1),
            *_ticked(
                inclination_memo(m_pl, "m_{PL}", r"\alpha", conv=conv), (0, 0), (1, 0)
            ),
            _ml(gradient_memo("RL", v.r, v.end), e=1),
            *_ticked(
                inclination_memo(m_rl, "m_{RL}", r"\beta", conv=conv), (0, 0), (1, 0)
            ),
            _ml(
                acute_between_memo(
                    r"\hat{L}", (r"\alpha", t_pl), (r"\beta", t_rl), conv=conv
                )
                + r"\quad (\text{ext } \angle \text{ of } \triangle)",
                e=1,
            ),
        ],
    )


def _perp_tangents_perp(v: _PerpTangentsValues) -> PartText:
    ask = v.model.ask("perp")
    m_rm, m_rt = ask.result("m_RM"), ask.result("m_RT")
    m_pt = v.model.ask("tangent").result("tangent_m")
    return PartText(
        r"$TR$ is the tangent to the circle at $R$. Prove that $PT \perp RT$.",
        [
            _ml(gradient_memo("RM", v.r, v.m), e=1),
            _ml(
                perpendicular_memo("RT", "RM", m_rm)
                + r"\quad (\text{tangent} \perp \text{radius})",
                e=1,
            ),
            _ml(
                rf"m_{{PT}} \times m_{{RT}} = "
                rf"({sympy.latex(m_pt)})({sympy.latex(m_rt)}) "
                r"= -1 \Rightarrow PT \perp RT",
                h=1,
            ),
        ],
    )


PERP_TANGENTS_PARTS = (
    PartSpec("diameter_end", _perp_tangents_diameter_end, default_marks=2),
    PartSpec("tangent", _perp_tangents_tangent, default_marks=4),
    PartSpec("equation", _perp_tangents_equation, default_marks=4),
    PartSpec("d", _perp_tangents_d, default_marks=2),
    PartSpec("angle_l", _perp_tangents_angle_l, default_marks=5),
    PartSpec("perp", _perp_tangents_perp, default_marks=3),
)


_ORDINALS = {1: "first", 2: "second", 3: "third", 4: "fourth"}


@dataclass(frozen=True)
class _CommonTangentValues:
    """The values the two-circles stem shares with its parts, read from the
    model."""

    small_r_sq: int
    d: tuple  # D(p; y_D), where the tangent touches the small circle
    e: tuple  # E, the midpoint of DF
    f: tuple  # F, where it touches the large circle
    g: tuple  # G(t; 0), the large circle's centre
    large_r_sq: int
    quadrant: int
    model: ProblemModel


def _common_tangent_values(params: dict) -> _CommonTangentValues:
    model = common_tangent_model(params)
    g = model.givens
    f = model.ask("f")
    big = model.ask("large_circle").result("large_r_sq")
    return _CommonTangentValues(
        small_r_sq=g["small_r_sq"],
        d=g["D"],
        e=g["E"],
        f=(f.result("F_x"), f.result("F_y")),
        g=model.ask("t").result("G"),
        large_r_sq=big,
        quadrant=g["quadrant"],
        model=model,
    )


def _common_tangent_scene(v: _CommonTangentValues) -> str:
    """Schematic diagram: the small circle about O, the large one about G, and
    the common tangent through D, E and F, drawn a little past both points of
    contact. Points by letter only."""
    pts = {"O": (0, 0), "D": v.d, "E": v.e, "F": v.f, "G": v.g}
    pts = {k: (float(x), float(y)) for k, (x, y) in pts.items()}
    (dx, dy), (fx, fy) = pts["D"], pts["F"]
    ux, uy = (fx - dx) * 0.3, (fy - dy) * 0.3
    ends = ((dx - ux, dy - uy), (fx + ux, fy + uy))
    r, big = (float(sympy.sqrt(n)) for n in (v.small_r_sq, v.large_r_sq))
    gx = pts["G"][0]
    xs = [-r, r, gx - big, gx + big, ends[0][0], ends[1][0]]
    ys = [-r, r, -big, big, ends[0][1], ends[1][1]]
    padx = (max(xs) - min(xs)) * 0.05
    pady = (max(ys) - min(ys)) * 0.05
    scene = CartesianScene(
        x_min=min(xs) - padx,
        x_max=max(xs) + padx,
        y_min=min(ys) - pady,
        y_max=max(ys) + pady,
        items=(
            Circle(0.0, 0.0, r, color=_AG_TRI_COLOR),
            Circle(gx, 0.0, big, color=_AG_TRI_COLOR),
            Polyline(points=ends, color=_AG_PERP_COLOR),
            *(ScenePoint(x, y, label=k) for k, (x, y) in pts.items()),
        ),
        equal_aspect=True,
    )
    return render_scene(scene, width=456, height=370)


@registers(circle_common_tangent)
def template_circle_common_tangent(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2023 November P2 Q4: a small circle about
    the origin, a larger one about G(t; 0) on the x-axis, and a tangent common to
    both, touching them at D and F. Six parts: p (shown), F from the midpoint E,
    the tangent, t, the large circle, and the translation to internal tangency.
    Auto 0+2+2+2+2+2 = 10 of 20; the show-that and the working are
    hand-marked."""
    v = _common_tangent_values(params)
    (ex, ey), dy = v.e, v.d[1]
    return ProblemCard(
        instruction=(
            rf"$O$ is the centre of the circle $x^2 + y^2 = {v.small_r_sq}$, and "
            r"$G(t;0)$ is the centre of a larger circle. The line $DF$ touches the "
            rf"smaller circle at $D(p;{dy})$, in the {_ORDINALS[v.quadrant]} "
            r"quadrant, and the larger circle at $F$. "
            rf"$E({ex};{ey})$ is the midpoint of $DF$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            CIRCLE_COMMON_TANGENT_PARTS, circle_common_tangent, v, detail
        ),
        graph_svg=_common_tangent_scene(v),
    )


def _circle_common_tangent_p(v: _CommonTangentValues) -> PartText:
    p, dy = v.d
    return PartText(
        rf"$D$ lies on the smaller circle. Show that $p = {p}$.",
        [
            _ml(
                rf"p^2 + {_par(dy)}^2 = {v.small_r_sq} \Rightarrow "
                rf"p^2 = {v.small_r_sq - dy * dy} \Rightarrow p = \pm {abs(p)}",
                h=1,
            ),
            _ml(
                rf"D \text{{ in the {_ORDINALS[v.quadrant]} quadrant}} "
                rf"\Rightarrow p = {p}",
                h=1,
            ),
        ],
    )


def _circle_common_tangent_f(v: _CommonTangentValues) -> PartText:
    (dx, dy), (ex, ey), (fx, fy) = v.d, v.e, v.f
    return PartText(
        r"Find the coordinates of $F$.",
        [
            _ml(
                rf"\frac{{{dx} + x_F}}{{2}} = {ex} \Rightarrow x_F = {fx};\quad "
                rf"\frac{{{dy} + y_F}}{{2}} = {ey} \Rightarrow y_F = {fy}",
                h=1,
            ),
            _each_coordinate(rf"F({fx};{fy})"),
        ],
    )


def _circle_common_tangent_tangent(v: _CommonTangentValues) -> PartText:
    ask = v.model.ask("tangent")
    m, c = ask.result("tangent_m"), ask.result("tangent_c")
    return PartText(
        r"Determine the equation of $DF$ in the form $y = mx + c$.",
        [
            MemoLine.of(  # the substitution by hand, the gradient by the engine
                *_sub_then_value_parts(gradient_memo("DE", v.d, v.e)),
                r"\quad (E \text{ lies on } DF)",
            ),
            _ml(intercept_memo(m, v.d), h=1),
            _ml(line_memo("DF", m, c), e=1),
        ],
    )


def _circle_common_tangent_t(v: _CommonTangentValues) -> PartText:
    ask = v.model.ask("t")
    m_gf, t = ask.result("m_GF"), ask.result("t")
    fx, fy = v.f
    return PartText(
        r"Calculate $t$.",
        [
            _ml(
                perpendicular_memo(
                    "GF", "DF", v.model.ask("tangent").result("tangent_m")
                )
                + r"\quad (\text{tangent} \perp \text{radius})",
                e=1,
            ),
            MemoLine.of(
                Ticked(
                    rf"\frac{{0 - {_par(fy)}}}{{t - {_par(fx)}}} = {sympy.latex(m_gf)}",
                    hand=1,
                ),
                Ticked(rf" \Rightarrow t = {t}", engine=1),
            ),
        ],
    )


def _circle_common_tangent_large_circle(v: _CommonTangentValues) -> PartText:
    (fx, fy), t = v.f, v.g[0]
    circle = sympy.expand(v.model.ask("large_circle").result("large_circle"))
    return PartText(
        r"Determine the equation of the larger circle in general form.",
        [
            _sub_then_value(
                rf"R^2 = GF^2 = ({fx} - {_par(t)})^2 + ({fy} - 0)^2 = {v.large_r_sq}"
            ),
            _ml(rf"{_shift_sq('x', t)} + y^2 = {v.large_r_sq}", h=1),
            _ml(rf"{_general_form_tex(circle)} = 0", e=1),
        ],
    )


def _circle_common_tangent_translate(v: _CommonTangentValues) -> PartText:
    ask = v.model.ask("translate")
    r, big = ask.result("r_small"), ask.result("r_large")
    lo, hi = ask.result("k_left"), ask.result("k_right")
    t = v.g[0]
    gap = sympy.simplify(big - r)

    def root(n, value) -> str:  # √n, then its simplest form when that differs
        shown, simplest = rf"\sqrt{{{n}}}", sympy.latex(value)
        return shown if simplest == shown else rf"{shown} = {simplest}"

    if gap.is_integer:
        ks = rf"k = {t} - {gap} = {lo} \text{{ or }} k = {t} + {gap} = {hi}"
    else:
        g = sympy.latex(gap)
        ks = rf"k = {t} - {g} \text{{ or }} k = {t} + {g}"
    return PartText(
        r"The smaller circle is moved $k$ units along the $x$-axis until it "
        r"touches the larger circle from the inside. Find the possible values of "
        r"$k$.",
        [
            _ml(
                rf"r = {root(v.small_r_sq, r)};\quad R = {root(v.large_r_sq, big)}", h=1
            ),
            _ml(
                r"\text{the centre moves to } (k;0)\text{; touching inside: } "
                rf"|k {_signed(-t)}| = R - r = {sympy.latex(gap)}",
                h=1,
            ),
            _ticks_at(ks, (_cut(ks, r" \text{ or }"), 1, 0), (len(ks), 1, 0)),
        ],
    )


CIRCLE_COMMON_TANGENT_PARTS = (
    PartSpec("p", _circle_common_tangent_p, default_marks=2),
    PartSpec("f", _circle_common_tangent_f, default_marks=3),
    PartSpec("tangent", _circle_common_tangent_tangent, default_marks=4),
    PartSpec("t", _circle_common_tangent_t, default_marks=3),
    PartSpec("large_circle", _circle_common_tangent_large_circle, default_marks=4),
    PartSpec("translate", _circle_common_tangent_translate, default_marks=4),
)


def _right_triangle_scene(params: dict) -> str:
    """The triangle LSN at its true vertices, labelled by letter only (the parts
    work from the printed coordinates); O is in view so the axes show. P is not
    drawn: 3.7 finds it."""
    pts = {k: (float(params[k][0]), float(params[k][1])) for k in ("L", "S", "N")}
    xs = [0.0] + [x for x, _ in pts.values()]
    ys = [0.0] + [y for _, y in pts.values()]
    padx = max((max(xs) - min(xs)) * 0.12, 1.0)
    pady = max((max(ys) - min(ys)) * 0.12, 1.0)
    scene = CartesianScene(
        x_min=min(xs) - padx,
        x_max=max(xs) + padx,
        y_min=min(ys) - pady,
        y_max=max(ys) + pady,
        items=(
            Polyline(
                points=(pts["L"], pts["S"], pts["N"], pts["L"]), color=_AG_TRI_COLOR
            ),
            *(ScenePoint(x, y, label=k) for k, (x, y) in pts.items()),
        ),
        equal_aspect=True,
    )
    return render_scene(scene, width=440, height=352)


@registers(right_triangle_circumcentre)
def template_right_triangle_circumcentre(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2023 Nov P2 3. The triangle LSN, right-angled
    at L, by its vertices; θ the inclination of SN. Eight parts: SL, m_SN, θ, LN̂S,
    the parallel through L, the area, the circumcentre P and LP̂S."""
    L, S, N = (_pt(params[k]) for k in ("L", "S", "N"))
    return ProblemCard(
        instruction=(
            rf"The triangle $LSN$ has vertices $L{L}$, $S{S}$ and $N{N}$, and "
            r"$S\hat{L}N = 90^\circ$. $\theta$ is the angle of inclination of $SN$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(RIGHT_TRIANGLE_CIRCUMCENTRE_PARTS, conv),
            right_triangle_circumcentre,
            params,
            detail,
        ),
        graph_svg=_right_triangle_scene(params),
    )


def _rt_length(name: str, p, q) -> list[str]:
    """The substitution, then the surd: √d² simplified only when a square comes
    out. ``length_memo``'s rule, set out over two lines."""
    (x1, y1), (x2, y2) = p, q
    d2 = lines.distance_sq(p, q)
    result = rf"{name} = \sqrt{{{d2}}}"
    if lines.length(p, q) != sympy.sqrt(d2, evaluate=False):
        result += rf" = {sympy.latex(lines.length(p, q))}"
    return [rf"{name} = \sqrt{{({x1} - {_par(x2)})^2 + ({y1} - {_par(y2)})^2}}", result]


def _rt_side(p: dict) -> PartText:
    return PartText(
        r"Calculate the length of $SL$. Leave your answer in surd form.",
        _ticked(_rt_length("SL", p["S"], p["L"]), (0, 1), (1, 0)),
    )


def _rt_gradient(p: dict) -> PartText:
    return PartText(
        r"Calculate the gradient of $SN$.",
        [
            r"m_{SN} = \frac{y_S - y_N}{x_S - x_N}",
            # the substitution by hand, the gradient by the engine
            _sub_then_value(gradient_memo("SN", p["S"], p["N"])),
        ],
    )


def _rt_inclination(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        r"Calculate the size of $\theta$.",
        _ticked(
            inclination_memo(p["m_SN"], "m_{SN}", r"\theta", conv=conv), (0, 1), (1, 0)
        ),
    )


def _rt_angle_n(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        r"Calculate the size of $L\hat{N}S$.",
        [
            _ml(gradient_memo("LN", p["L"], p["N"]), e=1),
            *_ticked(
                inclination_memo(p["m_LN"], "m_{LN}", r"\alpha", conv=conv),
                (0, 0),
                (0, 1),
            ),
            *_rt_between(p["incl_LN"], p["theta"], p["angle_N"], conv=conv),
        ],
    )


def _rt_between(
    alpha: float, theta: float, angle: float, *, conv: Conventions
) -> list[str]:
    """LN̂S from the inclinations of LN (α) and SN (θ): their difference is the
    angle between the lines; when that is obtuse, LN̂S is its supplement."""
    (s1, t1), (s2, t2) = sorted(
        ((r"\alpha", alpha), (r"\theta", theta)), key=lambda st: -st[1]
    )
    deg = conv.dp2_trim
    diff = round(t1 - t2, 2)
    first = rf"{s1} - {s2} = {deg(t1)}^\circ - {deg(t2)}^\circ = {deg(diff)}^\circ"
    if diff <= 90:
        return [_ml(rf"L\hat{{N}}S = {first}", e=1)]
    return [
        first,
        _ml(
            rf"L\hat{{N}}S = 180^\circ - {deg(diff)}^\circ = {deg(angle)}^\circ"
            r"\quad(\angle\text{s on a straight line})",
            e=1,
        ),
    ]


def _rt_parallel(p: dict) -> PartText:
    m = p["m_SN"]
    return PartText(
        r"Determine the equation of the line through $L$ parallel to $SN$, in the "
        r"form $y = mx + c$.",
        [
            _ml(rf"m = m_{{SN}} = {sympy.latex(m)}\quad(\text{{parallel lines}})", h=1),
            _ml(intercept_memo(m, p["L"]), h=1),
            _ml(line_memo(None, m, p["c_par"]), e=1),
        ],
    )


def _rt_area(p: dict) -> PartText:
    sl, ln = sympy.latex(p["SL"]), sympy.latex(p["LN"])
    return PartText(
        r"Calculate the area of $\triangle LSN$.",
        [
            r"S\hat{L}N = 90^\circ \Rightarrow SL \perp LN",
            *_ticked(_rt_length("LN", p["L"], p["N"]), (0, 0), (1, 0)),
            # the substitution by hand, the area by the engine
            _sub_then_value(
                rf"\text{{area}} = \tfrac12 \cdot SL \cdot LN = \tfrac12({sl})({ln}) = "
                rf"{sympy.latex(p['area'])}"
            ),
        ],
    )


def _rt_centre(p: dict) -> PartText:
    return PartText(
        r"$P$ is the point equidistant from $L$, $S$ and $N$. Calculate the "
        r"coordinates of $P$.",
        [
            _ml(
                r"S\hat{L}N = 90^\circ \Rightarrow SN \text{ is a diameter}"
                r"\quad(\text{converse } \angle \text{ in semicircle})",
                h=1,
            ),
            _each_coordinate(midpoint_memo("P", p["S"], p["N"])),
        ],
    )


def _rt_angle_p(p: dict, *, conv: Conventions) -> PartText:
    deg = conv.dp2_trim
    return PartText(
        r"Calculate the size of $L\hat{P}S$.",
        [
            _ml(
                r"PL = PS = PN\ (\text{radii}):\ L\hat{P}S \text{ is the angle at the "
                r"centre on arc } LS",
                h=1,
            ),
            _ml(
                rf"L\hat{{P}}S = 2L\hat{{N}}S = 2({deg(p['angle_N'])}^\circ) = "
                rf"{deg(p['angle_P'])}^\circ"
                r"\quad(\angle \text{ at centre} = "
                r"2\times\angle\text{ at circumference})",
                e=1,
            ),
        ],
    )


RIGHT_TRIANGLE_CIRCUMCENTRE_PARTS = (
    PartSpec("side", _rt_side, default_marks=2),
    PartSpec("gradient", _rt_gradient, default_marks=2),
    PartSpec("inclination", _rt_inclination, default_marks=2),
    PartSpec("angle_n", _rt_angle_n, default_marks=3),
    PartSpec("parallel", _rt_parallel, default_marks=3),
    PartSpec("area", _rt_area, default_marks=3),
    PartSpec("centre", _rt_centre, default_marks=3),
    PartSpec("angle_p", _rt_angle_p, default_marks=2),
)


@registers(parallelogram_foot_area)
def template_parallelogram_foot_area(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2025 Nov P2 3. The triangle PQR by its
    vertices; θ the inclination of QR. Seven parts: QR, m_QR, θ, QR's equation, S
    making PQRS a parallelogram, the foot T of the perpendicular from P, and
    PQRS's area."""
    P, Q, R = (_pt(params[k]) for k in ("P", "Q", "R"))
    return ProblemCard(
        instruction=(
            rf"The triangle $PQR$ has vertices $P{P}$, $Q{Q}$ and $R{R}$. "
            r"$\theta$ is the angle of inclination of $QR$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(PARALLELOGRAM_FOOT_AREA_PARTS, conv),
            parallelogram_foot_area,
            params,
            detail,
        ),
        graph_svg=_labelled_triangle_scene(params, ("P", "Q", "R")),
    )


def _labelled_triangle_scene(params: dict, keys: tuple[str, str, str]) -> str:
    """A triangle at its true vertices, labelled by letter only (the parts work
    from the printed coordinates); O is in view so the axes show."""
    pts = {k: (float(params[k][0]), float(params[k][1])) for k in keys}
    xs = [0.0] + [x for x, _ in pts.values()]
    ys = [0.0] + [y for _, y in pts.values()]
    padx = max((max(xs) - min(xs)) * 0.12, 1.0)
    pady = max((max(ys) - min(ys)) * 0.12, 1.0)
    a, b, c = (pts[k] for k in keys)
    scene = CartesianScene(
        x_min=min(xs) - padx,
        x_max=max(xs) + padx,
        y_min=min(ys) - pady,
        y_max=max(ys) + pady,
        items=(
            Polyline(points=(a, b, c, a), color=_AG_TRI_COLOR),
            *(ScenePoint(x, y, label=k) for k, (x, y) in pts.items()),
        ),
        equal_aspect=True,
    )
    return render_scene(scene, width=440, height=352)


def _pfa_side(p: dict) -> PartText:
    return PartText(
        r"Calculate the length of $QR$. Leave your answer in simplified surd form.",
        _ticked(_rt_length("QR", p["Q"], p["R"]), (0, 1), (1, 0)),
    )


def _pfa_gradient(p: dict) -> PartText:
    return PartText(
        r"Calculate the gradient of $QR$.",
        [
            r"m_{QR} = \frac{y_Q - y_R}{x_Q - x_R}",
            # the substitution by hand, the gradient by the engine
            _sub_then_value(gradient_memo("QR", p["Q"], p["R"])),
        ],
    )


def _pfa_inclination(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        r"Calculate the size of $\theta$.",
        _ticked(
            inclination_memo(p["m_QR"], "m_{QR}", r"\theta", conv=conv), (0, 1), (1, 0)
        ),
    )


def _pfa_line(p: dict) -> PartText:
    return PartText(
        r"Determine the equation of $QR$ in the form $y = mx + c$.",
        [
            rf"y = {sympy.latex(p['m_QR'])}x + c\ \text{{through }} Q{_pt(p['Q'])}",
            _ml(intercept_memo(p["m_QR"], p["Q"]), h=1),
            _ml(line_memo("QR", p["m_QR"], p["c_QR"]), e=1),
        ],
    )


def _pfa_fourth(p: dict) -> PartText:
    (qx, qy), (rx, ry), (px, py) = p["Q"], p["R"], p["P"]
    dx, dy = rx - qx, ry - qy
    return PartText(
        r"$S$ is the point that makes $PQRS$ (in that order) a parallelogram. "
        r"Write down the coordinates of $S$.",
        [
            r"PS \parallel QR \text{ and } PS = QR\text{: } P \to S \text{ is the "
            r"same shift as } Q \to R",
            rf"Q \to R:\ (x;y) \to (x {_signed(dx)};\ y {_signed(dy)})",
            _each_coordinate(
                rf"S = ({px} {_signed(dx)};\ {py} {_signed(dy)}) = "
                rf"({p['S_x']};\ {p['S_y']})"
            ),
        ],
    )


def _pfa_foot(p: dict) -> PartText:
    m, c, mp, cp = p["m_QR"], p["c_QR"], p["m_PT"], p["c_PT"]
    return PartText(
        r"$T$ is the point on $QR$ such that $PT \perp QR$. Calculate the "
        r"coordinates of $T$.",
        [
            _ml(perpendicular_memo("PT", "QR", m), e=1),
            intercept_memo(mp, p["P"]),
            _ml(line_memo("PT", mp, cp), e=1),
            _ml(
                rf"{line_rhs(mp, cp)} = {line_rhs(m, c)}"
                r"\quad(\text{equate } PT \text{ and } QR)",
                h=1,
            ),
            _ml(rf"x = {sympy.latex(p['T_x'])}", e=1),
            _ml(on_line_memo("y", m, c, p["T_x"]), e=1),
            rf"T({sympy.latex(p['T_x'])};\ {sympy.latex(p['T_y'])})",
        ],
    )


def _pfa_area(p: dict) -> PartText:
    qr, pt = sympy.latex(p["QR"]), sympy.latex(p["PT"])
    return PartText(
        r"Calculate the area of parallelogram $PQRS$.",
        [
            r"PT \perp QR\text{: } PT \text{ is the height on the base } QR",
            *_ticked(_rt_length("PT", p["P"], p["T"]), (0, 0), (1, 0)),
            # the substitution by hand, the area by the engine
            _sub_then_value(
                rf"\text{{area}} = QR \cdot PT = ({qr})({pt}) = "
                rf"{sympy.latex(p['area'])}\text{{ units}}^2"
            ),
        ],
    )


PARALLELOGRAM_FOOT_AREA_PARTS = (
    PartSpec("side", _pfa_side, default_marks=2),
    PartSpec("gradient", _pfa_gradient, default_marks=2),
    PartSpec("inclination", _pfa_inclination, default_marks=2),
    PartSpec("line", _pfa_line, default_marks=2),
    PartSpec("fourth", _pfa_fourth, default_marks=2),
    PartSpec("foot", _pfa_foot, default_marks=5),
    PartSpec("area", _pfa_area, default_marks=3),
)


@registers(circle_tangents_apex)
def template_circle_tangents_apex(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2025 Nov P2 4. A circle about M(p; q) cuts
    the x-axis at A and B; the vertical through M cuts the axis at D, the circle at
    E (printed) and meets the tangents at A and B at C. AD = (q − k). Eight parts:
    p, q (shown), the equation, a translated gap, A and B, the tangent at B, C and
    AĈB. Auto 1+0+1+1+2+3+2+1 = 11 of 21."""
    return ProblemCard(
        instruction=(
            r"$M(p;q)$ is the centre of a circle that cuts the $x$-axis at $A$ and "
            r"$B$, with $A$ to the left of $B$. The line through $M$ parallel to "
            r"the $y$-axis cuts the $x$-axis at $D$ and the circle at "
            rf"$E{_pt(params['E'])}$, below $D$. The tangents to the circle at $A$ "
            rf"and $B$ meet at $C$ on this line. ${_cta_ad(params['k'])}$ units."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(CIRCLE_TANGENTS_APEX_PARTS, conv),
            circle_tangents_apex,
            params,
            detail,
        ),
        graph_svg=_circle_tangents_apex_scene(params),
    )


def _cta_ad(k) -> str:
    """AD = (q − k) as printed: 'AD = (q - 1)', 'AD = (q + 2)', 'AD = q'."""
    return rf"AD = (q {_signed(-k)})" if k else "AD = q"


def _circle_tangents_apex_scene(params: dict) -> str:
    """Schematic diagram: the circle about M, the radii MA and MB, the vertical
    MC through D and E, and the tangents CA and CB. Points by letter only; O is
    in view so the axes show."""
    p = params
    pts = {
        "M": p["M"],
        "A": p["A"],
        "B": p["B"],
        "D": (p["p"], 0),
        "E": p["E"],
        "C": p["C"],
    }
    pts = {k: (float(x), float(y)) for k, (x, y) in pts.items()}
    r = float(p["radius"])
    mx, my = pts["M"]
    xs = [mx - r, mx + r, 0.0] + [x for x, _ in pts.values()]
    ys = [my - r, my + r, 0.0] + [y for _, y in pts.values()]
    padx = max((max(xs) - min(xs)) * 0.1, 1.0)
    pady = max((max(ys) - min(ys)) * 0.1, 1.0)
    scene = CartesianScene(
        x_min=min(xs) - padx,
        x_max=max(xs) + padx,
        y_min=min(ys) - pady,
        y_max=max(ys) + pady,
        items=(
            Circle(mx, my, r, color=_AG_TRI_COLOR),
            Polyline(points=(pts["A"], pts["M"], pts["B"])),
            Polyline(points=(pts["M"], pts["C"])),
            Polyline(points=(pts["A"], pts["C"], pts["B"]), color=_AG_PERP_COLOR),
            *(ScenePoint(x, y, label=k) for k, (x, y) in pts.items()),
        ),
        equal_aspect=True,
    )
    return render_scene(scene, width=440, height=380)


def _cta_p(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        r"Write down the value of $p$.",
        [_ml(rf"MC \parallel y\text{{-axis through }} E:\ p = x_E = {p['p']}", e=1)],
    )


def _cta_q(p: dict, *, conv: Conventions) -> PartText:
    e, k, q = p["E"][1], p["k"], p["q"]
    qs = sympy.Symbol("q")
    poly = sympy.expand((qs - e) ** 2 - (qs - k) ** 2 - qs**2)
    roots = sorted(sympy.solve(poly, qs))
    other = next(r for r in roots if r != q)
    if other <= 0:
        why = r"q > 0\ (M \text{ is above the } x\text{-axis})"
    elif other - k <= 0:
        why = rf"AD = {other} {_signed(-k)} {conv.le} 0\text{{ when }} q = {other}"
    else:
        why = rf"ME = {other} {_signed(-e)} {conv.le} 0\text{{ when }} q = {other}"
    return PartText(
        rf"Show that $q = {q}$.",
        [
            r"M\hat{D}A = 90^\circ\quad(MC \parallel y\text{-axis})",
            # AM and MD a mark each, the substitution, then the standard form
            MemoLine.of(
                Ticked(rf"AM = ME = q {_signed(-e)}\quad(\text{{radii}})", hand=1),
                r";\quad ",
                Ticked("MD = q", hand=1),
                rf";\quad {_cta_ad(k)}",
            ),
            _ml(
                rf"(q {_signed(-e)})^2 = (q {_signed(-k)})^2 + q^2"
                r"\quad(\text{Pythagoras})"
                if k
                else rf"(q {_signed(-e)})^2 = q^2 + q^2\quad(\text{{Pythagoras}})",
                h=1,
            ),
            _ml(rf"{sympy.latex(-poly)} = 0", h=1),
            rf"{sympy.latex(sympy.factor(-poly))} = 0",
            rf"q = {roots[0]} \text{{ or }} q = {roots[1]};\quad {why}",
            rf"\therefore q = {q}",
        ],
    )


def _cta_circle(p: dict, *, conv: Conventions) -> PartText:
    e, q, pp = p["E"][1], p["q"], p["p"]
    return PartText(
        r"Determine the equation of the circle in the form "
        r"$(x - a)^2 + (y - b)^2 = r^2$.",
        [
            _ml(rf"r = ME = {q} - {_par(e)} = {sympy.latex(p['radius'])}", h=1),
            _ml(rf"(x {_signed(-pp)})^2 + (y {_signed(-q)})^2 = {p['radius_sq']}", e=1),
        ],
    )


def _cta_translate(p: dict, *, conv: Conventions) -> PartText:
    shift, pp = p["shift"], p["p"]
    side = "left" if shift < 0 else "right"
    moved = pp + shift
    r = sympy.latex(p["radius"])
    return PartText(
        rf"The circle is translated {abs(shift)} units to the {side}. Determine the "
        r"minimum distance between the translated circle and the $y$-axis.",
        [
            rf"\text{{centre}} \to ({moved};\ {p['q']}),\ r = {r}",
            _ml(rf"\text{{distance}} = |{moved}| - {r} = {p['gap']}", e=1),
        ],
    )


def _cta_intercepts(p: dict, *, conv: Conventions) -> PartText:
    pp, q, a = p["p"], p["q"], p["AD"]
    return PartText(
        r"Calculate the coordinates of $A$ and $B$.",
        [
            _ml(
                rf"y = 0:\ (x {_signed(-pp)})^2 + (0 {_signed(-q)})^2 = "
                rf"{p['radius_sq']}",
                h=1,
            ),
            rf"(x {_signed(-pp)})^2 = {a * a}\ \Rightarrow\ x {_signed(-pp)} = "
            rf"\pm {a}",
            rf"x = {p['A_x']} \text{{ or }} x = {p['B_x']}",
            MemoLine.of(  # a tick per point
                Ticked(rf"A({p['A_x']};\ 0)", engine=1),
                r",\quad ",
                Ticked(rf"B({p['B_x']};\ 0)", engine=1),
            ),
        ],
    )


def _cta_tangent(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        r"Determine the equation of the tangent $BC$.",
        [
            _ml(gradient_memo("MB", p["M"], p["B"]), e=1),
            _ml(
                perpendicular_memo("BC", "MB", p["m_MB"])
                + r"\quad(\text{tangent} \perp \text{radius})",
                e=1,
            ),
            _ml(intercept_memo(p["m_BC"], p["B"]), h=1),
            _ml(line_memo("BC", p["m_BC"], p["c_BC"]), e=1),
        ],
    )


def _cta_apex(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        r"Determine the coordinates of $C$.",
        [
            _ml(rf"C \text{{ is on }} MD:\ x_C = {p['C_x']}", e=1),
            _ml(on_line_memo("y_C", p["m_BC"], p["c_BC"], p["C_x"]), e=1),
            rf"C({p['C_x']};\ {sympy.latex(p['C_y'])})",
        ],
    )


def _cta_angle(p: dict, *, conv: Conventions) -> PartText:
    deg = conv.dp2_trim
    return PartText(
        r"Calculate the size of $A\hat{C}B$.",
        [
            r"\alpha, \beta: \text{the inclinations of } BC \text{ and } AC",
            *_ticked(
                inclination_memo(p["m_BC"], "m_{BC}", r"\alpha", conv=conv),
                (0, 0),
                (0, 1),
            ),
            gradient_memo("AC", p["A"], p["C"]),
            *_ticked(
                inclination_memo(p["m_AC"], "m_{AC}", r"\beta", conv=conv),
                (0, 1),
                (0, 1),
            ),
            _ml(
                rf"A\hat{{C}}B = \beta - \alpha = {deg(p['beta'])}^\circ - "
                rf"{deg(p['alpha'])}^\circ = {deg(p['angle_C'])}^\circ"
                r"\quad(\text{ext. } \angle \text{ of } \triangle)",
                e=1,
            ),
        ],
    )


CIRCLE_TANGENTS_APEX_PARTS = (
    PartSpec("p", _cta_p, default_marks=1),
    PartSpec("q", _cta_q, default_marks=4),
    PartSpec("circle", _cta_circle, default_marks=2),
    PartSpec("translate", _cta_translate, default_marks=1),
    PartSpec("intercepts", _cta_intercepts, default_marks=3),
    PartSpec("tangent", _cta_tangent, default_marks=4),
    PartSpec("apex", _cta_apex, default_marks=2),
    PartSpec("angle", _cta_angle, default_marks=4),
)


@registers(segment_length_perpendicular)
def template_segment_length_perpendicular(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for Cambridge 0580 2025 specimen P4 16: two
    points; (a) the length of AB, (b) the line perpendicular to AB through a third
    point (see ``content/problems/segment_length_perpendicular.py``)."""
    p = params
    return ProblemCard(
        instruction=(
            f"$A$ is the point ${_comma_pt(p['A'])}$ and "
            f"$B$ is the point ${_comma_pt(p['B'])}$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            bind_conv(SEGMENT_LENGTH_PERPENDICULAR_PARTS, conv),
            segment_length_perpendicular,
            params,
            detail,
        ),
    )


def _comma_pt(point) -> str:
    """A point as Cambridge prints it: (7, 2)."""
    x, y = point
    return f"({x}, {y})"


def _sf3(x) -> str:
    """A positive number to 3 significant figures, trailing zeros kept: 13.4,
    5.10."""
    v = float(x)
    dp = max(0, 2 - math.floor(math.log10(v)))
    return f"{v:.{dp}f}"


def _segment_length_perpendicular_length(p: dict, *, conv: Conventions) -> PartText:
    # M2 for the root, A1 for its value: on one line when the length is whole
    whole = p["length"].is_Integer
    steps = [MemoLine(length_memo("AB", p["A"], p["B"]), engine=3 if whole else 2)]
    if not whole:
        steps.append(
            MemoLine(rf"= {_sf3(p['length'])} \quad \text{{(3 sf)}}", engine=1)
        )
    return PartText("Calculate the length of $AB$.", steps)


def _segment_length_perpendicular_line(p: dict, *, conv: Conventions) -> PartText:
    return PartText(
        "Find the equation of the line that is perpendicular to $AB$ and passes "
        f"through the point ${_comma_pt(p['P'])}$. Give your answer in the form "
        "$y = mx + c$.",
        [
            MemoLine(gradient_memo("AB", p["A"], p["B"]), engine=1),
            MemoLine(perpendicular_memo(r"\perp", "AB", p["m_ab"]), engine=1),
            MemoLine(intercept_memo(p["m_perp"], p["P"]), engine=1),
            MemoLine(line_memo(None, p["m_perp"], p["c"]), engine=1),
        ],
    )


SEGMENT_LENGTH_PERPENDICULAR_PARTS = (
    PartSpec("length", _segment_length_perpendicular_length, default_marks=3),
    PartSpec("line", _segment_length_perpendicular_line, default_marks=4),
)


@registers(triangle_vectors_collinear)
def template_triangle_vectors_collinear(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for Cambridge 0580 2025 Specimen P4 22: triangle
    OAB, M on OB and N on AB in given ratios; (a)(i) AN, (a)(ii) MN, (b) Q on OA
    extended (see ``content/problems/triangle_vectors_collinear.py``)."""
    p = params
    return ProblemCard(
        instruction=(
            rf"In triangle $OAB$, ${_arrow('OA')} = \mathbf{{a}}$ and "
            rf"${_arrow('OB')} = \mathbf{{b}}$. $M$ is on $OB$ with "
            f"$OM : MB = {p['om']} : {p['mb']}$, and $N$ is on $AB$ with "
            f"$BN : NA = {p['bn']} : {p['na']}$."
        ),
        display_math="",
        worked_steps=[],
        graph_svg=triangle_vectors_svg(p),
        subparts=compose_parts(
            bind_conv(TRIANGLE_VECTORS_COLLINEAR_PARTS, conv),
            triangle_vectors_collinear,
            params,
            detail,
        ),
    )


def _arrow(name: str) -> str:
    return rf"\overrightarrow{{{name}}}"


def _frac(q: sympy.Rational) -> str:
    """A coefficient as the memo writes it: 2, 3/4 as a small fraction."""
    q = sympy.Rational(q)
    return str(q) if q.q == 1 else rf"\tfrac{{{q.p}}}{{{q.q}}}"


def vec_tex(expr: sympy.Expr) -> str:
    """A combination of a and b in bold, a's term first: 2/3 a − 1/3 b."""
    out = ""
    for sym in (AV, BV):
        c = sympy.Rational(sympy.expand(expr).coeff(sym))
        if c == 0:
            continue
        mag = "" if abs(c) == 1 else _frac(abs(c))
        term = rf"{mag}\mathbf{{{sym}}}"
        if not out:
            out = term if c > 0 else f"-{term}"
        else:
            out += f" + {term}" if c > 0 else f" - {term}"
    return out


def _share(x: int, y: int) -> str:
    """x's share of a line cut x : y, as a coefficient."""
    return _frac(sympy.Rational(x, x + y))


def _in_terms() -> str:
    return r"in terms of $\mathbf{a}$ and $\mathbf{b}$, in its simplest form."


def _triangle_vectors_collinear_side(p: dict, *, conv: Conventions) -> PartText:
    an = _share(p["na"], p["bn"])
    return PartText(
        f"Find ${_arrow('AN')}$ " + _in_terms(),
        [
            MemoLine(rf"{_arrow('AB')} = \mathbf{{b}} - \mathbf{{a}}", engine=1),
            MemoLine(
                rf"{_arrow('AN')} = {an}(\mathbf{{b}} - \mathbf{{a}})"
                rf" = {vec_tex(p['side'])}",
                engine=1,
            ),
        ],
    )


def _triangle_vectors_collinear_route(p: dict, *, conv: Conventions) -> PartText:
    mb = _share(p["mb"], p["om"])
    bn = _share(p["bn"], p["na"])
    mb_term = r"\mathbf{b}" if mb == "1" else rf"{mb}\mathbf{{b}}"
    return PartText(
        f"Find ${_arrow('MN')}$ " + _in_terms(),
        [
            MemoLine(
                rf"{_arrow('MN')} = {_arrow('MB')} + {_arrow('BN')}"
                rf" = {mb_term} + {bn}(\mathbf{{a}} - \mathbf{{b}})",
                engine=1,
            ),
            MemoLine(rf"= {vec_tex(p['route'])}", engine=1),
        ],
    )


def _triangle_vectors_collinear_show(p: dict, *, conv: Conventions) -> PartText:
    om = _share(p["om"], p["mb"])
    om_term = rf"{om}\mathbf{{b}}"
    return PartText(
        rf"$MN$ is extended to the point $Q$, where ${_arrow('MQ')} = "
        f"{vec_tex(p['mq'])}$. Show that $Q$ lies on $OA$ extended.",
        [
            MemoLine(
                rf"{_arrow('OQ')} = {_arrow('OM')} + {_arrow('MQ')}"
                rf" = {om_term} + {vec_tex(p['mq'])}",
                hand=1,
            ),
            MemoLine(
                rf"{_arrow('OQ')} = {vec_tex(p['oq'])}, \text{{ a multiple of }}"
                rf" {_arrow('OA')}, \text{{ so }} Q \text{{ is on }} OA"
                r"\text{ extended}",
                hand=1,
            ),
        ],
    )


TRIANGLE_VECTORS_COLLINEAR_PARTS = (
    PartSpec(
        "side", _triangle_vectors_collinear_side, default_marks=2, suffix="(a)(i)"
    ),
    PartSpec(
        "route", _triangle_vectors_collinear_route, default_marks=2, suffix="(a)(ii)"
    ),
    PartSpec("show", _triangle_vectors_collinear_show, default_marks=2, suffix="(b)"),
)


def triangle_vectors_svg(p: dict) -> str:
    """Triangle OAB on a fixed shape, O bottom left, A bottom right and B above:
    M and N placed at their ratios, MN drawn, OA and OB arrowed and labelled."""
    ox, oy, ax, ay, bx, by = 0.0, 0.0, 10.0, 0.0, 3.5, 7.0
    k = p["om"] / (p["om"] + p["mb"])
    t = p["bn"] / (p["bn"] + p["na"])
    mx, my = ox + k * (bx - ox), oy + k * (by - oy)
    nx, ny = bx + t * (ax - bx), by + t * (ay - by)
    return render_figure(
        GeometryFigure(
            points=[
                FigPoint("O", ox, oy),
                FigPoint("A", ax, ay),
                FigPoint("B", bx, by),
                FigPoint("M", mx, my, label_dir=(-1.0, 0.3)),
                FigPoint("N", nx, ny, label_dir=(1.0, 0.3)),
                FigPoint(
                    "la",
                    ax / 2,
                    0.0,
                    dot=False,
                    label="a",
                    bold=True,
                    label_dir=(0.0, -1.0),
                ),
                FigPoint(
                    "lb",
                    bx * 0.5,
                    by * 0.5,
                    dot=False,
                    label="b",
                    bold=True,
                    label_dir=(-1.0, 0.2),
                ),
            ],  # fmt: skip
            segments=[
                Segment("O", "A", arrows=1, mark_pos=0.3),
                Segment("O", "B", arrows=1, mark_pos=0.3),
                Segment("A", "B"),
                Segment("M", "N"),
            ],
            width=320,
            height=240,
        )
    )
