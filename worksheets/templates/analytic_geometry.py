"""
Analytical geometry templates: lines, circles, tangents, inclination, the
perpendicular foot and circumcentre, and the triangle-SRT, triangle-ACD and
circle-and-tangent compounds with their schematic diagrams.
"""

from __future__ import annotations

from dataclasses import dataclass

import sympy

from content.examples.analytic_geometry_acd import problem as analytic_geometry_acd
from content.examples.analytic_geometry_srt import problem as analytic_geometry_srt
from content.examples.circle_tangent_chain import problem as circle_tangent_chain
from render.cartesian import (
    CartesianScene,
    Circle,
    Polyline,
    render_scene,
)
from render.cartesian import Point as ScenePoint
from worksheets.cards import ProblemCard
from worksheets.templates._compound import PartSpec, PartText, compose_parts
from worksheets.templates._format import (
    _par,
    _par_tex,
    _signed,
)

_AG_TRI_COLOR = "#2563EB"  # triangle edges (blue)
_AG_PERP_COLOR = "#DC2626"  # the perpendicular VR (red)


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


def template_analytic_geometry_srt(params: dict, detail: str = "full") -> ProblemCard:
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
        [rf"y = 0:\ {kc}x + {t} = 0 \Rightarrow x = {r} \Rightarrow R = ({r};0)"],
    )


def _srt_rt(v: _SrtValues) -> PartText:
    r, t = v.r, v.t
    return PartText(
        r"Calculate the length of $RT$. Leave your answer in surd form.",
        [
            rf"T = (0;{t})",
            rf"RT = \sqrt{{({r})^2 + ({t})^2}} = \sqrt{{{v.rt2}}} = "
            rf"{sympy.latex(v.rt)}",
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
            rf"{qc}(RT)^2 = {pc}(SR)^2:\ {q_rt2} = {pc}(SR)^2 "
            rf"\Rightarrow (SR)^2 = {sr2}",
            rf"(m - ({r}))^2 + {s_y}^2 = {sr2} \Rightarrow (m - ({r}))^2 = {diff}",
            rf"m = {m} \text{{ or }} m = {other_m};\ "
            rf"S \text{{ left of }} R \Rightarrow m = {m}",
        ],
    )


def _srt_vr(v: _SrtValues) -> PartText:
    gst, vg_l, vc = sympy.latex(v.grad_st), sympy.latex(v.vg), v.vc
    vr_eq = rf"y = {vg_l}x {'+' if vc >= 0 else '-'} {sympy.latex(abs(vc))}"
    return PartText(
        r"$V$ lies on $ST$ such that $VR \perp ST$. Determine the equation of "
        r"$VR$ in the form $y = mx + c$.",
        [
            rf"m_{{ST}} = \frac{{{v.t} - {v.s_y}}}{{0 - ({v.m})}} = {gst}",
            rf"m_{{VR}} = -\frac{{1}}{{m_{{ST}}}} = {vg_l}",
            rf"0 = ({vg_l})({v.r}) + c \Rightarrow {vr_eq}",
        ],
    )


def _srt_v(v: _SrtValues) -> PartText:
    gst, vg_l, vc, t = sympy.latex(v.grad_st), sympy.latex(v.vg), v.vc, v.t
    vx_l, vy_l = sympy.latex(v.vx), sympy.latex(v.vy)
    return PartText(
        rf"Hence, show that the coordinates of $V$ are $({vx_l};{vy_l})$.",
        [
            rf"ST:\ y = {gst}x + {t}",
            rf"{gst}x + {t} = {vg_l}x {'+' if vc >= 0 else '-'} "
            rf"{sympy.latex(abs(vc))} \Rightarrow V = ({vx_l};{vy_l})",
        ],
    )


def _srt_area(v: _SrtValues) -> PartText:
    return PartText(
        r"If $R'$ is the reflection of $R$ about the line $x = 0$, calculate "
        r"the area of $RVTR'$.",
        [
            rf"R' = ({v.rr};0)",
            rf"\text{{area}} = \tfrac12\left|\,x_R(y_V - y_{{R'}}) + \cdots"
            rf"\,\right| = {sympy.latex(v.area)}",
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


def template_analytic_geometry_acd(params: dict, detail: str = "full") -> ProblemCard:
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


def _coef(m) -> str:
    """A coefficient as LaTeX, a unit one printed bare: '', '-', '\\frac{3}{4}'."""
    return {1: "", -1: "-"}.get(m, sympy.latex(m))


def _acd_grad_dc(v: _AcdValues) -> PartText:
    return PartText(
        r"Calculate the gradient of $DC$.",
        [
            rf"m_{{DC}} = \frac{{{v.d_y} - 0}}{{{v.d_x} - {_par(v.c)}}} = "
            rf"{sympy.latex(v.m_dc)}"
        ],
    )


def _acd_line_dc(v: _AcdValues) -> PartText:
    m_l = sympy.latex(v.m_dc)
    return PartText(
        r"Determine the equation of $DC$ in the form $y = mx + c$.",
        [
            rf"0 = ({m_l})({v.c}) + c \Rightarrow c = {sympy.latex(v.c_dc)}",
            rf"DC:\ y = {_coef(v.m_dc)}x {_signed(v.c_dc)}",
        ],
    )


def _acd_k(v: _AcdValues) -> PartText:
    return PartText(
        r"Calculate the value of $k$.",
        [rf"k = ({sympy.latex(v.m_dc)})({v.b_x}) {_signed(v.c_dc)} = {v.k}"],
    )


def _acd_dc(v: _AcdValues) -> PartText:
    surd = "" if v.dc.is_integer else " Leave your answer in simplest surd form."
    return PartText(
        rf"Calculate the length of $DC$.{surd}",
        [
            rf"DC = \sqrt{{({v.d_x} - {_par(v.c)})^2 + ({v.d_y} - 0)^2}} = "
            rf"\sqrt{{{v.dc2}}} = {sympy.latex(v.dc)}"
        ],
    )


def _acd_db_dc(v: _AcdValues) -> PartText:
    db_l, dc_l = sympy.latex(v.db), sympy.latex(v.dc)
    return PartText(
        r"Calculate the value of $\dfrac{DB}{DC}$.",
        [
            rf"DB = \sqrt{{({v.d_x} - {_par(v.b_x)})^2 + ({v.d_y} - {_par(v.k)})^2}}"
            rf" = \sqrt{{{v.db2}}} = {db_l}",
            rf"\frac{{DB}}{{DC}} = \frac{{{db_l}}}{{{dc_l}}} = {sympy.latex(v.ratio)}",
        ],
    )


def _acd_area_ratio(v: _AcdValues) -> PartText:
    r_l, r2 = sympy.latex(v.ratio), v.ratio**2
    dbe, dca, bcae = (
        r"\text{area of }\triangle DBE",
        r"\text{area of }\triangle DCA",
        r"\text{area of } BCAE",
    )
    memo = [
        rf"\frac{{DE}}{{DA}} = \frac{{DB}}{{DC}} = {r_l}\quad"
        r"(\text{line} \parallel \text{one side of } \triangle)",
        rf"\frac{{{dbe}}}{{{dca}}} = \frac{{\frac12 \cdot DB \cdot DE \sin\hat{{D}}}}"
        rf"{{\frac12 \cdot DC \cdot DA \sin\hat{{D}}}} = {r_l} \times {r_l} = "
        rf"{sympy.latex(r2)}",
    ]
    if v.area_ask == "quad":
        memo.append(
            rf"{bcae} = \left(1 - {sympy.latex(r2)}\right) \times {dca} \Rightarrow "
            rf"\frac{{{dbe}}}{{{bcae}}} = \frac{{{sympy.latex(r2)}}}"
            rf"{{{sympy.latex(1 - r2)}}} = {sympy.latex(v.area_ratio)}"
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
            rf"y_A = {_coef(v.m_ac)}{shift}",
            rf"(AC)^2 = {shift}^2 + y_A^2 = {v.ac2}",
            rf"\left(1 + {sympy.latex(v.m_ac**2)}\right){shift}^2 = {v.ac2} "
            rf"\Rightarrow {shift}^2 = {step * step}",
            rf"x_A = {c} \pm {step} \Rightarrow A = ({c + step};{rise}) "
            rf"\text{{ or }} ({c - step};{-rise})",
            rf"A \text{{ {v.side} the }} x\text{{-axis}} \Rightarrow "
            rf"A = ({v.a_x};{v.a_y})",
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


def template_circle_tangent_chain(params: dict, detail: str = "full") -> ProblemCard:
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
            rf"$M$ is the centre of the circle $(x - {a})^2 + y^2 = {r * r}$. "
            rf"$E({ex};{ey})$ and $T$ are points on the circle. $EC$ is a tangent to "
            r"the circle at $E$ and cuts the $x$-axis at $D$. $MT$ is produced to "
            rf"meet the tangent at $C({cx};p)$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(CIRCLE_CHAIN_PARTS, circle_tangent_chain, v, detail),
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


def _circle_chain_values(params: dict) -> _CircleChainValues:
    return _CircleChainValues(
        a=params["a"],
        r=params["radius"],
        dx=params["dx"],
        dy=params["dy"],
        ex=params["ex"],
        ey=params["ey"],
        cx=params["cx"],
        p=int(params["answer_p"]),
        m=params["tangent_gradient"],
        c=params["tangent_c"],
        d_x=params["d_x"],
        dm=params["answer_DM"],
        sx=int(params["answer_Sx"]),
        sy=int(params["answer_Sy"]),
        delta=params["delta"],
        r_new=params["r_new"],
        ms2=params["ms2"],
        ms=params["answer_MS"],
        region=params["answer_region"],
        angle_etm=params["answer_angle_etm"],
    )


def _circle_chain_cem(v: _CircleChainValues) -> PartText:
    return PartText(
        r"Write down the size of $\hat{CEM}$.",
        [
            r"EC \text{ tangent},\ ME \text{ radius} \Rightarrow ME \perp EC "
            r"\Rightarrow \hat{CEM} = 90^\circ"
        ],
    )


def _circle_chain_tangent(v: _CircleChainValues) -> PartText:
    a, ex, ey = v.a, v.ex, v.ey
    m_me = sympy.Rational(v.dy, v.dx)  # gradient of radius ME
    m_l, c_l = sympy.latex(v.m), sympy.latex(v.c)
    return PartText(
        r"Determine the equation of the tangent $EC$ in the form $y = mx + c$.",
        [
            rf"m_{{ME}} = \frac{{{ey} - 0}}{{{ex} - {a}}} = {sympy.latex(m_me)}"
            rf"\Rightarrow m_{{EC}} = {m_l}",
            rf"{ey} = ({m_l})({ex}) + c \Rightarrow c = {c_l}",
            rf"y = {m_l}x + {c_l}",
        ],
    )


def _circle_chain_dm(v: _CircleChainValues) -> PartText:
    a = v.a
    m_l, c_l = sympy.latex(v.m), sympy.latex(v.c)
    dxc_l, dm_l = sympy.latex(v.d_x), sympy.latex(v.dm)
    return PartText(
        r"Calculate the length of $DM$.",
        [
            rf"y = 0:\ {m_l}x + {c_l} = 0 \Rightarrow D = ({dxc_l};0)",
            rf"DM = \left|{a} - ({dxc_l})\right| = {dm_l}",
        ],
    )


def _circle_chain_p(v: _CircleChainValues) -> PartText:
    cx, p = v.cx, v.p
    m_l, c_l = sympy.latex(v.m), sympy.latex(v.c)
    return PartText(
        rf"$C({cx};p)$ lies on the tangent. Show that $p = {p}$.",
        [rf"p = ({m_l})({cx}) + {c_l} = {p}"],
    )


def _circle_chain_s(v: _CircleChainValues) -> PartText:
    a, ex, ey, cx, p, sx, sy = v.a, v.ex, v.ey, v.cx, v.p, v.sx, v.sy
    return PartText(
        r"Calculate the coordinates of $S$ if $SEMC$ is a parallelogram and "
        r"$x_S < 0$.",
        [
            rf"\vec{{S}} = \vec{{E}} - \vec{{M}} + \vec{{C}} "
            rf"= ({ex} - {a} + {_par(cx)};\ {ey} + {_par(p)})",
            rf"S = ({sx};{sy})",
        ],
    )


def _circle_chain_s_inside(v: _CircleChainValues) -> PartText:
    a, r, delta, r_new, sx, sy = v.a, v.r, v.delta, v.r_new, v.sx, v.sy
    ms2, region = v.ms2, v.region
    ms_l = sympy.latex(v.ms)
    reg_sign = ">" if region == "outside" else "<"
    return PartText(
        rf"If the radius of the circle is increased by {delta} units, determine "
        r"whether $S$ lies inside or outside the new circle. Support your answer "
        r"with the necessary calculations.",
        [
            rf"r_{{\text{{new}}}} = {r} + {delta} = {r_new}",
            rf"MS = \sqrt{{({a} - ({sx}))^2 + (0 - ({sy}))^2}} "
            rf"= \sqrt{{{ms2}}} = {ms_l}",
            rf"{ms_l} {reg_sign} {r_new} \Rightarrow S \text{{ lies }} "
            rf"\textbf{{{region}}} \text{{ the new circle}}",
        ],
    )


def _circle_chain_etm(v: _CircleChainValues) -> PartText:
    a, r, cx, p = v.a, v.r, v.cx, v.p
    dot = v.dx * (cx - a) + v.dy * p
    wlen2 = (cx - a) ** 2 + p**2
    ang = v.angle_etm
    return PartText(
        r"If $ET$ is drawn, calculate the size of $\hat{ETM}$.",
        [
            rf"ME = MT = {r}\ (\text{{radii}}) \Rightarrow \triangle EMT "
            r"\text{ isosceles}",
            rf"\cos\hat{{EMT}} = \frac{{\vec{{ME}}\cdot\vec{{MC}}}}"
            rf"{{|\vec{{ME}}||\vec{{MC}}|}} = "
            rf"\frac{{{dot}}}{{{r}\sqrt{{{wlen2}}}}}",
            rf"\hat{{ETM}} = \frac{{180^\circ - \hat{{EMT}}}}{{2}} "
            rf"\approx {ang}^\circ",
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


# ── analytic geometry (ladder 7) ──────────────────────────────────────────────
def template_analytic_geometry_triangle(
    params: dict, detail: str = "full"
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


def template_line_equation(params: dict, detail: str = "full") -> ProblemCard:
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


def template_circle_equation(params: dict, detail: str = "full") -> ProblemCard:
    D, E, F = params["D"], params["E"], params["F"]
    h, k = params["centre_x"], params["centre_y"]
    r = sympy.latex(params["radius"])
    rsq = params["radius_sq"]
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
        display_math=params["equation_latex"],
        worked_steps=full if detail == "full" else full[2:],
    )


def template_circle_tangent(params: dict, detail: str = "full") -> ProblemCard:
    h, k = params["h"], params["k"]
    px, py = params["px"], params["py"]
    rg = sympy.latex(params["radius_gradient"])
    tg = sympy.latex(params["tangent_gradient"])
    c = sympy.latex(params["c"])
    full = [
        rf"m_{{CP}} = \frac{{{py} - {_par(k)}}}{{{px} - {_par(h)}}} = {rg}",
        rf"m_{{\text{{tan}}}} = -\frac{{1}}{{m_{{CP}}}} = {tg}",
        rf"c = {py} - {_par_tex(params['tangent_gradient'])}({px}) = {c}",
        params["tangent_latex"],
    ]
    return ProblemCard(
        instruction=(
            rf"${params['point_latex']}$ lies on the circle with centre "
            rf"${params['centre_latex']}$. Find the equation of the tangent to the "
            rf"circle at $P$."
        ),
        display_math=(rf"{params['centre_latex']},\quad {params['point_latex']}"),
        worked_steps=full if detail == "full" else full[1:],
    )


def template_angle_between_lines(params: dict, detail: str = "full") -> ProblemCard:
    m1, m2 = sympy.latex(params["m1"]), sympy.latex(params["m2"])
    t1, t2 = params["theta1"], params["theta2"]
    ab = params["angle_between"]
    full = [
        rf"m_{{AB}} = {m1},\quad m_{{CD}} = {m2}",
        rf"\theta_1 = \tan^{{-1}} m_{{AB}} = {t1}^\circ,\quad "
        rf"\theta_2 = \tan^{{-1}} m_{{CD}} = {t2}^\circ",
        rf"\theta = |\theta_1 - \theta_2| \to {ab}^\circ\ (\text{{acute}})",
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


def template_inclination_angle(params: dict, detail: str = "full") -> ProblemCard:
    x1, y1 = params["x1"], params["y1"]
    x2, y2 = params["x2"], params["y2"]
    m = params["gradient"]
    m_tex = params["gradient_latex"]
    theta = params["inclination"]
    grad_step = rf"m = \frac{{{y2} - ({y1})}}{{{x2} - ({x1})}} = {m_tex}"
    if m >= 0:
        angle_steps = [
            rf"\tan\theta = m = {m_tex}",
            rf"\theta = \tan^{{-1}}({m_tex}) = {theta}^\circ",
        ]
    else:
        raw = round(theta - 180, 2)
        angle_steps = [
            rf"\tan\theta = m = {m_tex}\quad(m<0 \Rightarrow \theta\text{{ obtuse}})",
            rf"\theta = 180^\circ + \tan^{{-1}}({m_tex}) = "
            rf"180^\circ {_signed(raw)}^\circ = {theta}^\circ",
        ]
    full = [grad_step, *angle_steps]
    return ProblemCard(
        instruction=(
            r"Find the gradient of line $AB$ and its angle of inclination $\theta$ "
            r"(the angle $AB$ makes with the positive $x$-axis, "
            r"$0^\circ \le \theta < 180^\circ$). Round the angle to two decimals."
        ),
        display_math=params["points_latex"],
        worked_steps=full if detail == "full" else full[1:],
    )


def template_perpendicular_foot(params: dict, detail: str = "full") -> ProblemCard:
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


def template_circumcentre(params: dict, detail: str = "full") -> ProblemCard:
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
