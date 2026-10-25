"""
Euclidean geometry templates: parallelogram and triangle angle chases, and the
three circle-theorem compounds, each with its diagram builder.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from content.problems.circle_geometry_angle_chase import (
    problem as circle_geometry_angle_chase,
)
from content.problems.cyclic_quad_equal_chords import cyclic_quad_equal_chords
from content.problems.cyclic_quad_opposite_angles import (
    problem as cyclic_quad_opposite_angles,
)
from content.problems.parallelogram_angles import (
    parallelogram_alternate,
    parallelogram_cointerior,
    parallelogram_opposite,
)
from content.problems.tangent_chord_angle_chase import (
    problem as tangent_chord_angle_chase,
)
from content.problems.triangle_angles import (
    triangle_angle_sum,
    triangle_exterior,
    triangle_isosceles,
)
from render.geometry import (
    Angle,
    GeometryFigure,
    Point,
    Pose,
    Segment,
    circle_point,
    render_figure,
    tangent_point,
)
from render.geometry import Circle as EuclidCircle
from worksheets.cards import ProblemCard
from worksheets.registration import registers
from worksheets.templates._compound import PartSpec, PartText, compose_parts


def _parallelogram_pts(
    angle_a_deg: float, base: float, side: float, labels: dict
) -> dict:
    """Parallelogram with roles A→B→C→D (A bottom-left, anticlockwise) and the
    interior angle at role A equal to angle_a_deg. Layout coords, y-up. Pose
    (rotation, scale, reflection) is applied later by the renderer. Point *names*
    stay the role keys (referenced by Angle/Segment); `labels` is the letter each
    role shows the student, so the naming can vary without touching the geometry."""
    th = math.radians(angle_a_deg)
    dx, dy = side * math.cos(th), side * math.sin(th)
    return {
        "A": Point("A", 0.0, 0.0, label=labels["A"]),
        "B": Point("B", base, 0.0, label=labels["B"]),
        "C": Point("C", base + dx, dy, label=labels["C"]),
        "D": Point("D", dx, dy, label=labels["D"]),
    }


def _pgram_geometry(params: dict) -> dict:
    """Shared figure inputs from params: posed points + sides + Pose."""
    pts = _parallelogram_pts(
        params["angle_a_deg"], params["base"], params["side"], params["labels"]
    )
    return {
        "pts": pts,
        "sides": _parallelogram_sides(),
        "pose": Pose(**params["pose"]),
    }


def _parallelogram_sides() -> list[Segment]:
    # single chevron: AB ∥ DC ; double chevron: AD ∥ BC
    return [
        Segment("A", "B", arrows=1),
        Segment("D", "C", arrows=1),
        Segment("A", "D", arrows=2),
        Segment("B", "C", arrows=2),
    ]


@registers(parallelogram_cointerior)
def template_parallelogram_cointerior(params: dict, **_) -> ProblemCard:
    given = params["given_deg"]
    ans = int(params["answer"])
    lab = params["labels"]
    a, b, c, d = lab["A"], lab["B"], lab["C"], lab["D"]
    g = _pgram_geometry(params)
    fig = GeometryFigure(
        points=list(g["pts"].values()),
        segments=g["sides"],
        angles=[
            Angle("A", "B", "D", label=f"{given}°"),
            Angle("B", "A", "C", label="x"),
        ],
        pose=g["pose"],
    )
    return ProblemCard(
        instruction=(
            rf"${a}{b}{c}{d}$ is a parallelogram. Determine the size of "
            rf"$\hat{{{b}}}$, giving a reason."
        ),
        display_math=rf"\hat{{{a}}} = {given}^\circ",
        worked_steps=[
            (
                rf"\hat{{{a}}} + \hat{{{b}}} = 180^\circ \quad "
                rf"(\text{{co-interior }} \angle\text{{s}};\ {a}{d} \parallel {b}{c})"
            ),
            rf"\hat{{{b}}} = 180^\circ - {given}^\circ = {ans}^\circ",
        ],
        graph_svg=render_figure(fig),
    )


@registers(parallelogram_opposite)
def template_parallelogram_opposite(params: dict, **_) -> ProblemCard:
    given = params["given_deg"]
    ans = int(params["answer"])
    lab = params["labels"]
    a, b, c, d = lab["A"], lab["B"], lab["C"], lab["D"]
    g = _pgram_geometry(params)
    fig = GeometryFigure(
        points=list(g["pts"].values()),
        segments=g["sides"],
        angles=[
            Angle("A", "B", "D", label=f"{given}°"),
            Angle("C", "B", "D", label="x"),
        ],
        pose=g["pose"],
    )
    return ProblemCard(
        instruction=(
            rf"${a}{b}{c}{d}$ is a parallelogram. Determine the size of "
            rf"$\hat{{{c}}}$, giving a reason."
        ),
        display_math=rf"\hat{{{a}}} = {given}^\circ",
        worked_steps=[
            (
                rf"\hat{{{c}}} = \hat{{{a}}} \quad "
                rf"(\text{{opposite }} \angle\text{{s of a }} \parallel^{{\text{{m}}}})"
            ),
            rf"\hat{{{c}}} = {ans}^\circ",
        ],
        graph_svg=render_figure(fig),
    )


@registers(parallelogram_alternate)
def template_parallelogram_alternate(params: dict, **_) -> ProblemCard:
    given = params["given_deg"]
    ans = int(params["answer"])
    lab = params["labels"]
    a, b, c, d = lab["A"], lab["B"], lab["C"], lab["D"]
    g = _pgram_geometry(params)
    fig = GeometryFigure(
        points=list(g["pts"].values()),
        segments=g["sides"] + [Segment("A", "C")],
        angles=[
            Angle("C", "D", "A", label=f"{given}°"),
            Angle("A", "B", "C", label="x"),
        ],
        pose=g["pose"],
    )
    return ProblemCard(
        instruction=(
            rf"${a}{b}{c}{d}$ is a parallelogram with diagonal ${a}{c}$. "
            rf"Determine ${b}\hat{{{a}}}{c}$, giving a reason."
        ),
        display_math=rf"{d}\hat{{{c}}}{a} = {given}^\circ",
        worked_steps=[
            (
                rf"{b}\hat{{{a}}}{c} = {d}\hat{{{c}}}{a} \quad "
                rf"(\text{{alternate }} \angle\text{{s}};\ {a}{b} \parallel {d}{c})"
            ),
            rf"{b}\hat{{{a}}}{c} = {ans}^\circ",
        ],
        graph_svg=render_figure(fig),
    )


def _triangle_pts(angle_a_deg: float, angle_b_deg: float, base: float) -> dict:
    """Triangle ABC with A at the origin and B at (base, 0), interior angle
    angle_a_deg at A and angle_b_deg at B. C is placed by the sine rule so the
    figure is to-scale (a similarity Pose then keeps every drawn angle faithful)."""
    a = math.radians(angle_a_deg)
    ac = (
        base
        * math.sin(math.radians(angle_b_deg))
        / math.sin(math.radians(angle_a_deg + angle_b_deg))
    )
    return {
        "A": Point("A", 0.0, 0.0),
        "B": Point("B", base, 0.0),
        "C": Point("C", ac * math.cos(a), ac * math.sin(a)),
    }


def _triangle_sides() -> list[Segment]:
    return [Segment("A", "B"), Segment("B", "C"), Segment("C", "A")]


@registers(triangle_angle_sum)
def template_triangle_angle_sum(params: dict, **_) -> ProblemCard:
    alpha, beta = params["alpha_deg"], params["beta_deg"]
    ans = int(params["answer"])
    pts = _triangle_pts(alpha, beta, params["base"])
    fig = GeometryFigure(
        points=list(pts.values()),
        segments=_triangle_sides(),
        angles=[
            Angle("A", "B", "C", label=f"{alpha}°"),
            Angle("B", "C", "A", label=f"{beta}°"),
            Angle("C", "A", "B", label="x"),
        ],
        pose=Pose(**params["pose"]),
    )
    return ProblemCard(
        instruction=(
            r"In $\triangle ABC$, determine the size of $\hat{C}$, "
            r"giving a reason."
        ),
        display_math=rf"\hat{{A}} = {alpha}^\circ,\quad \hat{{B}} = {beta}^\circ",
        worked_steps=[
            (
                r"\hat{A} + \hat{B} + \hat{C} = 180^\circ \quad "
                r"(\angle\text{s of a } \triangle)"
            ),
            rf"\hat{{C}} = 180^\circ - {alpha}^\circ - {beta}^\circ = {ans}^\circ",
        ],
        graph_svg=render_figure(fig),
    )


@registers(triangle_isosceles)
def template_triangle_isosceles(params: dict, **_) -> ProblemCard:
    base_angle = params["base_angle_deg"]
    ans = int(params["answer"])
    pts = _triangle_pts(params["apex_deg"], base_angle, params["base"])
    fig = GeometryFigure(
        points=list(pts.values()),
        # AB = AC, marked with single ticks; the apex is at A.
        segments=[
            Segment("A", "B", ticks=1),
            Segment("C", "A", ticks=1),
            Segment("B", "C"),
        ],
        angles=[
            Angle("B", "C", "A", label=f"{base_angle}°"),
            Angle("A", "B", "C", label="x"),
        ],
        pose=Pose(**params["pose"]),
    )
    return ProblemCard(
        instruction=(
            r"In $\triangle ABC$, $AB = AC$. Determine the size of $\hat{A}$, "
            r"giving reasons."
        ),
        display_math=rf"\hat{{B}} = {base_angle}^\circ",
        worked_steps=[
            (
                rf"\hat{{C}} = \hat{{B}} = {base_angle}^\circ \quad "
                rf"(\angle\text{{s opp equal sides}};\ AB = AC)"
            ),
            (
                rf"\hat{{A}} = 180^\circ - 2({base_angle}^\circ) = {ans}^\circ "
                rf"\quad (\angle\text{{s of a }} \triangle)"
            ),
        ],
        graph_svg=render_figure(fig),
    )


@registers(triangle_exterior)
def template_triangle_exterior(params: dict, **_) -> ProblemCard:
    alpha, gamma = params["alpha_deg"], params["gamma_deg"]
    ans = int(params["answer"])
    base = params["base"]
    pts = _triangle_pts(alpha, params["interior_b_deg"], base)
    pts["P"] = Point("P", base * 1.45, 0.0)  # AB extended past B
    fig = GeometryFigure(
        points=list(pts.values()),
        segments=_triangle_sides() + [Segment("B", "P")],
        angles=[
            Angle("A", "B", "C", label=f"{alpha}°"),
            Angle("C", "A", "B", label=f"{gamma}°"),
            Angle("B", "C", "P", label="x"),
        ],
        pose=Pose(**params["pose"]),
    )
    return ProblemCard(
        instruction=(
            r"$AB$ is extended to $P$. Determine the size of $C\hat{B}P$, "
            r"giving a reason."
        ),
        display_math=rf"\hat{{A}} = {alpha}^\circ,\quad \hat{{C}} = {gamma}^\circ",
        worked_steps=[
            (
                r"C\hat{B}P = \hat{A} + \hat{C} \quad "
                r"(\text{ext } \angle \text{ of } \triangle)"
            ),
            rf"C\hat{{B}}P = {alpha}^\circ + {gamma}^\circ = {ans}^\circ",
        ],
        graph_svg=render_figure(fig),
    )


def _circle_angle_chase_scene(params: dict) -> str:
    """Euclidean circle figure for the angle-chase: centre O, points A/B/C/D on the
    circle placed at their TRUE angular positions (so the drawn angles are faithful,
    not merely schematic), the given inscribed angle at C, and the two sought marks
    (x at D, y at O). Display-only — every answer is baked by the generator."""
    lab, pos = params["labels"], params["pos"]
    c = params["c"]
    p = params["pose"]
    r = 1.0

    def _cp(role: str) -> Point:
        a = math.radians(pos[role])
        return circle_point(
            role,
            0.0,
            0.0,
            r,
            pos[role],
            label=lab[role],
            label_dir=(math.cos(a), math.sin(a)),  # push the label radially outward
        )

    fig = GeometryFigure(
        points=[
            # AÔB always opens downward (A, B straddle 270°), so push the O label to
            # the opposite hemisphere (up, toward the major arc) to vacate that wedge
            # for the y mark. Figure-relative, so it stays opposite the wedge per pose.
            Point("O", 0.0, 0.0, label=lab["O"], label_dir=(0.0, 1.0)),
            _cp("A"),
            _cp("B"),
            _cp("C"),
            _cp("D"),
        ],
        circles=[EuclidCircle("O", r)],
        segments=[
            Segment("A", "B"),  # the subtended chord
            Segment("C", "A"),
            Segment("C", "B"),  # given inscribed angle at C
            Segment("D", "A"),
            Segment("D", "B"),  # same-segment angle x at D
            Segment("O", "A"),
            Segment("O", "B"),  # radii — the central angle y at O
        ],
        angles=[
            Angle("C", "A", "B", label=f"{c}°", radius=15),  # given
            Angle("D", "A", "B", label="x", radius=15),  # 9.1
            Angle("O", "A", "B", label="y", radius=20),  # 9.2 (central)
        ],
        pose=Pose(rotate_deg=p["rotate_deg"], scale=p["scale"], reflect=p["reflect"]),
        width=340,
        height=300,
        pad=36,
    )
    return render_figure(fig)


@registers(circle_geometry_angle_chase)
def template_circle_geometry_angle_chase(
    params: dict, detail: str = "full"
) -> ProblemCard:
    v = _same_segment_values(params)
    a, b, cc, dd, o = v.a, v.b, v.cc, v.dd, v.o
    return ProblemCard(
        instruction=(
            rf"$O$ is the centre of the circle through ${a}$, ${b}$, ${cc}$ and "
            rf"${dd}$. ${a}\hat{{{cc}}}{b} = {v.c}^\circ$. In the figure "
            rf"${a}\hat{{{dd}}}{b} = x$ and ${a}\hat{{{o}}}{b} = y$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            SAME_SEGMENT_PARTS, circle_geometry_angle_chase, v, detail
        ),
        graph_svg=_circle_angle_chase_scene(params),
    )


@dataclass(frozen=True)
class _SameSegmentValues:
    """The labels and angles the same-segment stem shares with its parts."""

    o: str
    a: str
    b: str
    cc: str
    dd: str
    c: int  # the given inscribed angle, degrees
    central: int  # the angle at the centre, 2c


def _same_segment_values(params: dict) -> _SameSegmentValues:
    lab = params["labels"]
    return _SameSegmentValues(
        o=lab["O"],
        a=lab["A"],
        b=lab["B"],
        cc=lab["C"],
        dd=lab["D"],
        c=params["c"],
        central=params["central_deg"],
    )


def _same_segment_x(v: _SameSegmentValues) -> PartText:
    a, b, cc, dd = v.a, v.b, v.cc, v.dd
    return PartText(
        rf"Calculate, giving a reason, the size of $x = {a}\hat{{{dd}}}{b}$.",
        [
            rf"x = {a}\hat{{{dd}}}{b} = {a}\hat{{{cc}}}{b} = {v.c}^\circ"
            rf"\quad(\angle\text{{s in the same segment}})",
        ],
    )


def _same_segment_central(v: _SameSegmentValues) -> PartText:
    a, b, cc, o = v.a, v.b, v.cc, v.o
    return PartText(
        rf"Calculate, giving a reason, the size of $y = {a}\hat{{{o}}}{b}$.",
        [
            rf"y = {a}\hat{{{o}}}{b} = 2 \times {a}\hat{{{cc}}}{b} "
            rf"= 2 \times {v.c}^\circ = {v.central}^\circ"
            rf"\quad(\angle\text{{ centre}} = 2 \angle\text{{ circ.}})",
        ],
    )


SAME_SEGMENT_PARTS = (
    PartSpec("same_segment", _same_segment_x, default_marks=2),
    PartSpec("central", _same_segment_central, default_marks=2),
)


def _tangent_chord_scene(params: dict) -> str:
    """Faithful tangent-chord figure: circle centre O; A, B, C on it; a tangent at A
    (⟂ radius OA). Shows the given tan-chord angle at A, the sought inscribed angle x
    at C (alternate segment) and the central angle y at O. A sits at the bottom so the
    tangent is horizontal; B is 2t further round, so chord AB rises exactly t above the
    tangent — the drawn tan-chord angle, AĈB and AÔB are all faithful, not schematic.
    Display-only — every answer is baked by the generator."""
    lab, pos = params["labels"], params["pos"]
    t = params["t"]
    p = params["pose"]
    r = 1.0
    touch = params["contact_deg"]
    tan_len = 1.15

    def _cp(role: str) -> Point:
        a = math.radians(pos[role])
        return circle_point(
            role,
            0.0,
            0.0,
            r,
            pos[role],
            label=lab[role],
            label_dir=(math.cos(a), math.sin(a)),  # push the label radially outward
        )

    fig = GeometryFigure(
        points=[
            # AÔB opens toward A/B (downward), so push the O label up, off the wedge.
            Point("O", 0.0, 0.0, label=lab["O"], label_dir=(0.0, 1.0)),
            _cp("A"),
            _cp("B"),
            _cp("C"),
            # tangent through A: a labelled end M (the marked ray) and an unlabelled
            # construction end on the far side; the segment M-Mf is the tangent line.
            tangent_point("M", 0.0, 0.0, r, touch, tan_len, label=lab["M"]),
            tangent_point("Mf", 0.0, 0.0, r, touch, -tan_len, dot=False, label=""),
        ],
        circles=[EuclidCircle("O", r)],
        segments=[
            Segment("M", "Mf"),  # the tangent line through A
            Segment("A", "B"),  # the chord
            Segment("C", "A"),
            Segment("C", "B"),  # inscribed angle x at C (alternate segment)
            Segment("O", "A"),
            Segment("O", "B"),  # radii — the central angle y at O
        ],
        angles=[
            # radius 40 so the arc *length* (r·θ) matches the central y (r=20, angle
            # 2t): the tan-chord angle is half, so double the radius.
            Angle("A", "M", "B", label=f"{t}°", radius=40),  # given tan-chord angle
            Angle("C", "A", "B", label="x", radius=15),  # 10.1
            Angle("O", "A", "B", label="y", radius=20),  # 10.2 (central)
        ],
        pose=Pose(rotate_deg=p["rotate_deg"], scale=p["scale"], reflect=p["reflect"]),
        width=360,
        height=320,
        pad=36,
    )
    return render_figure(fig)


@registers(tangent_chord_angle_chase)
def template_tangent_chord_angle_chase(
    params: dict, detail: str = "full"
) -> ProblemCard:
    v = _tangent_chord_values(params)
    a, b, cc, m, o = v.a, v.b, v.cc, v.m, v.o
    return ProblemCard(
        instruction=(
            rf"${a}$, ${b}$ and ${cc}$ are points on the circle with centre ${o}$. "
            rf"${m}{a}$ is a tangent to the circle at ${a}$, and "
            rf"${m}\hat{{{a}}}{b} = {v.t}^\circ$. In the figure "
            rf"${a}\hat{{{cc}}}{b} = x$ and ${a}\hat{{{o}}}{b} = y$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            TANGENT_CHORD_PARTS, tangent_chord_angle_chase, v, detail
        ),
        graph_svg=_tangent_chord_scene(params),
    )


@dataclass(frozen=True)
class _TangentChordValues:
    """The labels and angles the tangent-chord stem shares with its parts."""

    o: str
    a: str
    b: str
    cc: str
    m: str  # the far end of the tangent at A
    t: int  # the given tangent-chord angle, degrees
    central: int  # the angle at the centre, 2t


def _tangent_chord_values(params: dict) -> _TangentChordValues:
    lab = params["labels"]
    return _TangentChordValues(
        o=lab["O"],
        a=lab["A"],
        b=lab["B"],
        cc=lab["C"],
        m=lab["M"],
        t=params["t"],
        central=params["central_deg"],
    )


def _tangent_chord_x(v: _TangentChordValues) -> PartText:
    a, b, cc, m = v.a, v.b, v.cc, v.m
    return PartText(
        rf"Calculate, giving a reason, the size of $x = {a}\hat{{{cc}}}{b}$.",
        [
            rf"x = {a}\hat{{{cc}}}{b} = {m}\hat{{{a}}}{b} = {v.t}^\circ"
            rf"\quad(\text{{tan-chord angle}})",
        ],
    )


def _tangent_chord_central(v: _TangentChordValues) -> PartText:
    a, b, cc, o = v.a, v.b, v.cc, v.o
    return PartText(
        rf"Calculate, giving a reason, the size of $y = {a}\hat{{{o}}}{b}$.",
        [
            rf"y = {a}\hat{{{o}}}{b} = 2 \times {a}\hat{{{cc}}}{b} "
            rf"= 2 \times {v.t}^\circ = {v.central}^\circ"
            rf"\quad(\angle\text{{ centre}} = 2 \angle\text{{ circ.}})",
        ],
    )


TANGENT_CHORD_PARTS = (
    PartSpec("tan_chord", _tangent_chord_x, default_marks=2),
    PartSpec("central", _tangent_chord_central, default_marks=2),
)


def _cyclic_quad_scene(params: dict) -> str:
    """Faithful cyclic-quadrilateral figure: A, B, C, D on a circle in order, with
    side BC produced to E. Marks the given interior angle at A, the sought opposite
    interior angle x = BĈD at C, and the sought exterior angle y = DĈE beyond C. The
    four vertices sit at true angular positions (∠A subtends arc BCD = 2a) and E is
    exactly collinear on BC produced, so all three drawn angles equal their baked
    values — not schematic. Display-only; every answer is baked by the generator."""
    lab, pos = params["labels"], params["pos"]
    a = params["given_deg"]
    r = 1.0

    def _cp(role: str) -> Point:
        ang = math.radians(pos[role])
        return circle_point(
            role,
            0.0,
            0.0,
            r,
            pos[role],
            label=lab[role],
            label_dir=(math.cos(ang), math.sin(ang)),  # push the label radially out
        )

    b_pt, c_pt = _cp("B"), _cp("C")
    # E on BC produced: step beyond C along B→C by a fixed layout offset, so B, C, E
    # are collinear and DĈE is the true supplement of BĈD.
    ux, uy = c_pt.x - b_pt.x, c_pt.y - b_pt.y
    norm = math.hypot(ux, uy) or 1.0
    ext = 0.55
    e_pt = Point(
        "E",
        c_pt.x + ux / norm * ext,
        c_pt.y + uy / norm * ext,
        label=lab["E"],
        label_dir=(ux / norm, uy / norm),  # label beyond E, off the line
    )

    fig = GeometryFigure(
        points=[
            # centre anchors the ring but is not part of this theorem — draw it unseen
            Point("O", 0.0, 0.0, dot=False, label=""),
            _cp("A"),
            b_pt,
            c_pt,
            _cp("D"),
            e_pt,
        ],
        circles=[EuclidCircle("O", r)],
        segments=[
            Segment("A", "B"),
            Segment("B", "C"),  # BC, continued by CE below as one straight line
            Segment("C", "D"),
            Segment("D", "A"),  # the cyclic quadrilateral ABCD
            Segment("C", "E"),  # BC produced to E
        ],
        angles=[
            # Angle(vertex, ray1, ray2): the vertex is where the arc sits. x (∠BCD)
            # and y (∠DCE) share vertex C and ray CD, so give them distinct radii —
            # otherwise their arcs meet at CD and read as one continuous sweep.
            Angle("A", "D", "B", label=f"{a}°", radius=18),  # given interior ∠DAB
            Angle("C", "B", "D", label="x", radius=18),  # 11.1 opposite interior ∠BCD
            Angle("C", "D", "E", label="y", radius=27),  # 11.2 exterior ∠DCE
        ],
        pose=Pose(
            rotate_deg=params["pose"]["rotate_deg"],
            scale=params["pose"]["scale"],
            reflect=params["pose"]["reflect"],
        ),
        width=360,
        height=320,
        pad=36,
    )
    return render_figure(fig)


@registers(cyclic_quad_opposite_angles)
def template_cyclic_quad_opposite_angles(
    params: dict, detail: str = "full"
) -> ProblemCard:
    v = _cyclic_quad_values(params)
    aa, bb, cc, dd, ee = v.aa, v.bb, v.cc, v.dd, v.ee
    return ProblemCard(
        instruction=(
            rf"${aa}$, ${bb}$, ${cc}$ and ${dd}$ are points on a circle. "
            rf"${bb}{cc}$ is produced to ${ee}$, and ${dd}\hat{{{aa}}}{bb} "
            rf"= {v.a}^\circ$. In the figure ${bb}\hat{{{cc}}}{dd} = x$ and "
            rf"${dd}\hat{{{cc}}}{ee} = y$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            CYCLIC_QUAD_PARTS, cyclic_quad_opposite_angles, v, detail
        ),
        graph_svg=_cyclic_quad_scene(params),
    )


@dataclass(frozen=True)
class _CyclicQuadValues:
    """The labels and angles the cyclic-quad stem shares with its parts."""

    aa: str
    bb: str
    cc: str
    dd: str
    ee: str  # BC produced
    a: int  # the given angle at A, degrees
    opp: int  # the opposite angle at C, 180 − a


def _cyclic_quad_values(params: dict) -> _CyclicQuadValues:
    lab = params["labels"]
    a = params["given_deg"]
    return _CyclicQuadValues(
        aa=lab["A"],
        bb=lab["B"],
        cc=lab["C"],
        dd=lab["D"],
        ee=lab["E"],
        a=a,
        opp=180 - a,
    )


def _cyclic_quad_opposite(v: _CyclicQuadValues) -> PartText:
    aa, bb, cc, dd = v.aa, v.bb, v.cc, v.dd
    return PartText(
        rf"Calculate, giving a reason, the size of $x = {bb}\hat{{{cc}}}{dd}$.",
        [
            rf"x = {bb}\hat{{{cc}}}{dd} = 180^\circ - {dd}\hat{{{aa}}}{bb} "
            rf"= 180^\circ - {v.a}^\circ = {v.opp}^\circ"
            rf"\quad(\text{{opp }}\angle\text{{s of cyclic quad}})",
        ],
    )


def _cyclic_quad_exterior(v: _CyclicQuadValues) -> PartText:
    aa, bb, cc, dd, ee = v.aa, v.bb, v.cc, v.dd, v.ee
    return PartText(
        rf"Calculate, giving a reason, the size of $y = {dd}\hat{{{cc}}}{ee}$.",
        [
            rf"y = {dd}\hat{{{cc}}}{ee} = {dd}\hat{{{aa}}}{bb} = {v.a}^\circ"
            rf"\quad(\text{{ext }}\angle\text{{ of cyclic quad}})",
        ],
    )


CYCLIC_QUAD_PARTS = (
    PartSpec("opposite", _cyclic_quad_opposite, default_marks=2),
    PartSpec("exterior", _cyclic_quad_exterior, default_marks=2),
)


# Each numbered angle on the five-point figure: (vertex role, number, its two rays).
_EQUAL_CHORDS_NUMBERS = (
    ("A", "1", "B", "E"),
    ("A", "2", "E", "F"),
    ("B", "1", "A", "E"),
    ("B", "2", "E", "D"),
    ("B", "3", "D", "C"),
    ("D", "1", "B", "E"),
    ("D", "2", "B", "C"),
    ("E", "1", "A", "B"),
    ("E", "2", "B", "D"),
)


def _number_radius(pts: dict, vertex: str, r1: str, r2: str) -> float:
    """An arc-less numeral's radius: far enough out along the bisector that a thin
    wedge still has room for the digit between its rays."""
    v, p, q = pts[vertex], pts[r1], pts[r2]
    t1 = math.atan2(p.y - v.y, p.x - v.x)
    t2 = math.atan2(q.y - v.y, q.x - v.x)
    half = abs(math.atan2(math.sin(t2 - t1), math.cos(t2 - t1))) / 2
    return min(30.0, max(8.0, 6.5 / math.sin(half) - 8.0))


def _cyclic_quad_equal_chords_scene(params: dict) -> str:
    """The five-point figure: A, B, C, D, E at their drawn positions on the circle
    (the arcs make every numbered angle the printed one), F on BA produced, and the
    chords AE, ED, DC, CB, BE, BD. The angles are numbered at each vertex as the
    source numbers them; the two givens carry their values."""
    lab, pos = params["labels"], params["pos"]
    r = 1.0
    pts = {
        role: circle_point(
            role,
            0.0,
            0.0,
            r,
            pos[role],
            label=lab[role],
            label_dir=(
                math.cos(math.radians(pos[role])),
                math.sin(math.radians(pos[role])),
            ),
        )
        for role in "ABCDE"
    }
    a_pt, b_pt = pts["A"], pts["B"]
    ux, uy = a_pt.x - b_pt.x, a_pt.y - b_pt.y
    norm = math.hypot(ux, uy)
    pts["F"] = Point(
        "F",
        a_pt.x + ux / norm * 0.5,
        a_pt.y + uy / norm * 0.5,
        label=lab["F"],
        label_dir=(ux / norm, uy / norm),
    )
    angles = []
    for vertex, number, r1, r2 in _EQUAL_CHORDS_NUMBERS:
        rad = _number_radius(pts, vertex, r1, r2)
        angles.append(Angle(vertex, r1, r2, label=number, arcs=0, radius=rad))
        if (vertex, number) == ("B", "2"):  # the given sits beyond its numeral
            angles.append(
                Angle(vertex, r1, r2, label=f"{params['b']}°", arcs=0, radius=rad + 24)
            )
    angles.append(Angle("C", "B", "D", label=f"{params['c']}°", radius=20))
    fig = GeometryFigure(
        points=[Point("O", 0.0, 0.0, dot=False, label=""), *pts.values()],
        circles=[EuclidCircle("O", r)],
        segments=[
            Segment("B", "A"),
            Segment("A", "F"),  # BA produced to F
            Segment("A", "E"),
            Segment("E", "D"),
            Segment("D", "C"),
            Segment("C", "B"),
            Segment("B", "E"),
            Segment("B", "D"),
        ],
        angles=angles,
        pose=Pose(**params["pose"]),
        width=380,
        height=340,
        pad=36,
    )
    return render_figure(fig)


@dataclass(frozen=True)
class _EqualChordsValues:
    """The letters and angles the five-point stem shares with its parts."""

    aa: str
    bb: str
    cc: str
    dd: str
    ee: str
    ff: str  # on BA produced
    b: int  # B̂₂, given
    c: int  # Ĉ, given
    e2: int  # 180 − c
    d1: int  # c − b, and Â₂


def _equal_chords_values(params: dict) -> _EqualChordsValues:
    lab = params["labels"]
    return _EqualChordsValues(
        aa=lab["A"],
        bb=lab["B"],
        cc=lab["C"],
        dd=lab["D"],
        ee=lab["E"],
        ff=lab["F"],
        b=params["b"],
        c=params["c"],
        e2=params["e2"],
        d1=params["d1"],
    )


@registers(cyclic_quad_equal_chords)
def template_cyclic_quad_equal_chords(
    params: dict, detail: str = "full"
) -> ProblemCard:
    """Compound (shared-stem) card for 2026 May/June P2 9.2: the five points, BA
    produced, the two givens; three parts off the one figure."""
    v = _equal_chords_values(params)
    aa, bb, cc, dd, ee, ff = v.aa, v.bb, v.cc, v.dd, v.ee, v.ff
    return ProblemCard(
        instruction=(
            rf"${aa}$, ${bb}$, ${cc}$, ${dd}$ and ${ee}$ are points on the circle, "
            rf"and ${bb}{aa}$ is produced to ${ff}$. The chords ${aa}{ee}$, "
            rf"${ee}{dd}$, ${dd}{cc}$, ${bb}{cc}$, ${bb}{ee}$ and ${bb}{dd}$ are "
            rf"drawn, with $\hat{{{bb}}}_2 = {v.b}^\circ$ and "
            rf"$\hat{{{cc}}} = {v.c}^\circ$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            CYCLIC_QUAD_EQUAL_CHORDS_PARTS, cyclic_quad_equal_chords, v, detail
        ),
        graph_svg=_cyclic_quad_equal_chords_scene(params),
    )


def _equal_chords_opposite(v: _EqualChordsValues) -> PartText:
    quad = f"{v.bb}{v.cc}{v.dd}{v.ee}"
    return PartText(
        rf"Calculate, giving a reason, the size of $\hat{{{v.ee}}}_2$.",
        [
            rf"\hat{{{v.ee}}}_2 = 180^\circ - \hat{{{v.cc}}} = 180^\circ - {v.c}^\circ"
            rf" = {v.e2}^\circ\quad(\text{{opp }}\angle\text{{s of cyclic quad }}"
            rf"{quad})",
        ],
    )


def _equal_chords_equal_chords(v: _EqualChordsValues) -> PartText:
    return PartText(
        rf"Given that ${v.ee}{v.dd} = {v.dd}{v.cc}$, write down, with a reason, the "
        rf"size of $\hat{{{v.bb}}}_3$.",
        [
            rf"\hat{{{v.bb}}}_3 = \hat{{{v.bb}}}_2 = {v.b}^\circ"
            r"\quad(\text{equal chords; equal }\angle\text{s})",
        ],
    )


def _equal_chords_exterior(v: _EqualChordsValues) -> PartText:
    tri = f"{v.bb}{v.dd}{v.ee}"
    quad = f"{v.aa}{v.bb}{v.dd}{v.ee}"
    steps = [
        rf"\hat{{{v.dd}}}_1 = 180^\circ - (\hat{{{v.ee}}}_2 + \hat{{{v.bb}}}_2)"
        rf" = 180^\circ - ({v.e2}^\circ + {v.b}^\circ) = {v.d1}^\circ"
        rf"\quad(\angle\text{{s of }}\triangle {tri})",
        rf"\hat{{{v.aa}}}_2 = \hat{{{v.dd}}}_1 = {v.d1}^\circ"
        rf"\quad(\text{{ext }}\angle\text{{ of cyclic quad }}{quad})",
    ]
    # a well-posed coincidence the student may doubt: c = 2b or 2c = 180 + b
    same = [
        rf"\hat{{{name}}}_2"
        for name, value in ((v.bb, v.b), (v.ee, v.e2))
        if value == v.d1
    ]
    if same:
        steps.append(
            rf"\text{{(here }}\hat{{{v.aa}}}_2\text{{ happens to equal }}"
            rf"{same[0]}\text{{)}}"
        )
    return PartText(
        rf"Calculate, giving reasons, the size of $\hat{{{v.aa}}}_2$.", steps
    )


CYCLIC_QUAD_EQUAL_CHORDS_PARTS = (
    PartSpec("opposite", _equal_chords_opposite, default_marks=2),
    PartSpec("equal_chords", _equal_chords_equal_chords, default_marks=2),
    PartSpec("exterior", _equal_chords_exterior, default_marks=3),
)
