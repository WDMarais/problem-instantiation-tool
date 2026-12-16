"""
Euclidean geometry templates: parallelogram and triangle angle chases, and the
three circle-theorem compounds, each with its diagram builder.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction

from content.problems.centre_cyclic_quad_in_x import centre_cyclic_quad_in_x
from content.problems.chord_through_small_circle import chord_through_small_circle
from content.problems.circle_geometry_angle_chase import (
    problem as circle_geometry_angle_chase,
)
from content.problems.cyclic_quad_equal_chords import cyclic_quad_equal_chords
from content.problems.cyclic_quad_half_angle import cyclic_quad_half_angle
from content.problems.cyclic_quad_opposite_angles import (
    problem as cyclic_quad_opposite_angles,
)
from content.problems.cyclic_quad_perpendicular_chord import (
    NUMBERED as PERPENDICULAR_CHORD_NUMBERED,
)
from content.problems.cyclic_quad_perpendicular_chord import (
    cyclic_quad_perpendicular_chord,
)
from content.problems.cyclic_quad_tangent_proportion import (
    NUMBERED as TANGENT_PROPORTION_NUMBERED,
)
from content.problems.cyclic_quad_tangent_proportion import (
    ROLES as TANGENT_PROPORTION_ROLES,
)
from content.problems.cyclic_quad_tangent_proportion import (
    cyclic_quad_tangent_proportion,
)
from content.problems.diameter_chord_proportion import diameter_chord_proportion
from content.problems.diameter_tangent_angles import diameter_tangent_angles
from content.problems.isosceles_cyclic_two_tangents import (
    NUMBERED as ISOSCELES_TANGENTS_NUMBERED,
)
from content.problems.isosceles_cyclic_two_tangents import (
    ROLES as ISOSCELES_TANGENTS_ROLES,
)
from content.problems.isosceles_cyclic_two_tangents import isosceles_cyclic_two_tangents
from content.problems.parallel_lines_ratio_area import parallel_lines_ratio_area
from content.problems.parallelogram_angles import (
    parallelogram_alternate,
    parallelogram_cointerior,
    parallelogram_opposite,
)
from content.problems.parallelogram_produced_side import parallelogram_produced_side
from content.problems.semicircle_perp_chord import semicircle_perp_chord
from content.problems.tangent_chord_angle_chase import (
    problem as tangent_chord_angle_chase,
)
from content.problems.touching_circles_similar import (
    NUMBERED as TOUCHING_CIRCLES_NUMBERED,
)
from content.problems.touching_circles_similar import (
    layout as touching_circles_layout,
)
from content.problems.touching_circles_similar import touching_circles_similar
from content.problems.touching_circles_tangent import (
    NUMBERED as TANGENT_CIRCLES_NUMBERED,
)
from content.problems.touching_circles_tangent import (
    layout as tangent_circles_layout,
)
from content.problems.touching_circles_tangent import touching_circles_tangent
from content.problems.triangle_angles import (
    triangle_angle_sum,
    triangle_exterior,
    triangle_isosceles,
)
from content.problems.triangle_construct_sss import (
    apex,
    extent,
    triangle_construct_sss,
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
from worksheets.cards import MemoLine, ProblemCard, Ticked
from worksheets.conventions import NSC, Conventions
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
def template_parallelogram_cointerior(
    params: dict, *, conv: Conventions = NSC, **_
) -> ProblemCard:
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
def template_parallelogram_opposite(
    params: dict, *, conv: Conventions = NSC, **_
) -> ProblemCard:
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
def template_parallelogram_alternate(
    params: dict, *, conv: Conventions = NSC, **_
) -> ProblemCard:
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
def template_triangle_angle_sum(
    params: dict, *, conv: Conventions = NSC, **_
) -> ProblemCard:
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
def template_triangle_isosceles(
    params: dict, *, conv: Conventions = NSC, **_
) -> ProblemCard:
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
def template_triangle_exterior(
    params: dict, *, conv: Conventions = NSC, **_
) -> ProblemCard:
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
    params: dict, detail: str = "full", *, conv: Conventions = NSC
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
            MemoLine.of(  # S then R, a tick each
                Ticked(
                    rf"x = {a}\hat{{{dd}}}{b} = {a}\hat{{{cc}}}{b} = {v.c}^\circ",
                    engine=1,
                ),
                Ticked(r"\quad(\angle\text{s in the same segment})", engine=1),
            ),
        ],
    )


def _same_segment_central(v: _SameSegmentValues) -> PartText:
    a, b, cc, o = v.a, v.b, v.cc, v.o
    return PartText(
        rf"Calculate, giving a reason, the size of $y = {a}\hat{{{o}}}{b}$.",
        [
            MemoLine.of(  # S then R, a tick each
                Ticked(
                    rf"y = {a}\hat{{{o}}}{b} = 2 \times {a}\hat{{{cc}}}{b} "
                    rf"= 2 \times {v.c}^\circ = {v.central}^\circ",
                    engine=1,
                ),
                Ticked(
                    r"\quad(\angle\text{ centre} = 2 \angle\text{ circ.})", engine=1
                ),
            ),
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
    params: dict, detail: str = "full", *, conv: Conventions = NSC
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
            MemoLine.of(  # S then R, a tick each
                Ticked(
                    rf"x = {a}\hat{{{cc}}}{b} = {m}\hat{{{a}}}{b} = {v.t}^\circ",
                    engine=1,
                ),
                Ticked(r"\quad(\text{tan-chord angle})", engine=1),
            ),
        ],
    )


def _tangent_chord_central(v: _TangentChordValues) -> PartText:
    a, b, cc, o = v.a, v.b, v.cc, v.o
    return PartText(
        rf"Calculate, giving a reason, the size of $y = {a}\hat{{{o}}}{b}$.",
        [
            MemoLine.of(  # S then R, a tick each
                Ticked(
                    rf"y = {a}\hat{{{o}}}{b} = 2 \times {a}\hat{{{cc}}}{b} "
                    rf"= 2 \times {v.t}^\circ = {v.central}^\circ",
                    engine=1,
                ),
                Ticked(
                    r"\quad(\angle\text{ centre} = 2 \angle\text{ circ.})", engine=1
                ),
            ),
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
    params: dict, detail: str = "full", *, conv: Conventions = NSC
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
            MemoLine.of(  # S then R, a tick each
                Ticked(
                    rf"x = {bb}\hat{{{cc}}}{dd} = 180^\circ - {dd}\hat{{{aa}}}{bb} "
                    rf"= 180^\circ - {v.a}^\circ = {v.opp}^\circ",
                    engine=1,
                ),
                Ticked(r"\quad(\text{opp }\angle\text{s of cyclic quad})", engine=1),
            ),
        ],
    )


def _cyclic_quad_exterior(v: _CyclicQuadValues) -> PartText:
    aa, bb, cc, dd, ee = v.aa, v.bb, v.cc, v.dd, v.ee
    return PartText(
        rf"Calculate, giving a reason, the size of $y = {dd}\hat{{{cc}}}{ee}$.",
        [
            MemoLine.of(  # S then R, a tick each
                Ticked(
                    rf"y = {dd}\hat{{{cc}}}{ee} = {dd}\hat{{{aa}}}{bb} = {v.a}^\circ",
                    engine=1,
                ),
                Ticked(r"\quad(\text{ext }\angle\text{ of cyclic quad})", engine=1),
            ),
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
    params: dict, detail: str = "full", *, conv: Conventions = NSC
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
            MemoLine.of(  # S then R, a tick each (one 2-mark verifier step)
                Ticked(
                    rf"\hat{{{v.ee}}}_2 = 180^\circ - \hat{{{v.cc}}} = "
                    rf"180^\circ - {v.c}^\circ = {v.e2}^\circ",
                    engine=1,
                ),
                Ticked(
                    rf"\quad(\text{{opp }}\angle\text{{s of cyclic quad }}{quad})",
                    engine=1,
                ),
            ),
        ],
    )


def _equal_chords_equal_chords(v: _EqualChordsValues) -> PartText:
    return PartText(
        rf"Given that ${v.ee}{v.dd} = {v.dd}{v.cc}$, write down, with a reason, the "
        rf"size of $\hat{{{v.bb}}}_3$.",
        [
            MemoLine.of(
                Ticked(rf"\hat{{{v.bb}}}_3 = \hat{{{v.bb}}}_2 = {v.b}^\circ", engine=1),
                Ticked(r"\quad(\text{equal chords; equal }\angle\text{s})", engine=1),
            ),
        ],
    )


def _equal_chords_exterior(v: _EqualChordsValues) -> PartText:
    tri = f"{v.bb}{v.dd}{v.ee}"
    quad = f"{v.aa}{v.bb}{v.dd}{v.ee}"
    steps = [
        MemoLine(
            rf"\hat{{{v.dd}}}_1 = 180^\circ - (\hat{{{v.ee}}}_2 + \hat{{{v.bb}}}_2)"
            rf" = 180^\circ - ({v.e2}^\circ + {v.b}^\circ) = {v.d1}^\circ"
            rf"\quad(\angle\text{{s of }}\triangle {tri})",
            hand=1,
        ),
        MemoLine.of(
            Ticked(rf"\hat{{{v.aa}}}_2 = \hat{{{v.dd}}}_1 = {v.d1}^\circ", engine=1),
            Ticked(
                rf"\quad(\text{{ext }}\angle\text{{ of cyclic quad }}{quad})",
                engine=1,
            ),
        ),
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


# Each numbered angle on the diameter-and-chord figure: (vertex role, number, its
# two rays), as the source numbers them.
_PERP_CHORD_NUMBERS = (
    ("A", "1", "B", "S"),
    ("A", "2", "S", "D"),
    ("B", "1", "A", "D"),
    ("B", "2", "D", "S"),
    ("K", "1", "A", "D"),
    ("K", "2", "A", "O"),
    ("K", "3", "O", "S"),
    ("O", "1", "B", "R"),
    ("O", "2", "R", "S"),
    ("O", "3", "K", "S"),
    ("S", "1", "K", "O"),
    ("S", "2", "O", "B"),
    ("R", "1", "B", "O"),
    ("R", "2", "O", "S"),
)


def _semicircle_perp_chord_scene(params: dict) -> str:
    """The diameter-and-chord figure: B and D at the ends of a diameter through O,
    A and S mirrored across it (the drawn B̂₁ is β, so each is 2β from D), K where
    AS crosses BD, and R the midpoint of BS. The angles are numbered at each vertex
    as the source numbers them, and the given carries its letter."""
    lab, pos = params["labels"], params["pos"]
    pts = {
        role: circle_point(
            role,
            0.0,
            0.0,
            1.0,
            pos[role],
            label=lab[role],
            label_dir=(
                math.cos(math.radians(pos[role])),
                math.sin(math.radians(pos[role])),
            ),
        )
        for role in "ABDS"
    }
    a, b, s = pts["A"], pts["B"], pts["S"]
    # O's label sits above the diameter, on A's side, where no angle is numbered;
    # K's in the unnumbered DK̂S; R's across BS from O.
    pts["O"] = Point("O", 0.0, 0.0, label=lab["O"], label_dir=(0.0, 1.0))
    pts["K"] = Point("K", a.x, 0.0, label=lab["K"], label_dir=(0.7, -0.7))
    rx, ry = (b.x + s.x) / 2, (b.y + s.y) / 2
    pts["R"] = Point("R", rx, ry, label=lab["R"], label_dir=(rx, ry))
    angles = []
    for vertex, number, r1, r2 in _PERP_CHORD_NUMBERS:
        rad = _number_radius(pts, vertex, r1, r2)
        angles.append(Angle(vertex, r1, r2, label=number, arcs=0, radius=rad))
        if params["mode"] == "b1" and (vertex, number) == ("B", "1"):
            angles.append(
                Angle(vertex, r1, r2, label=params["letter"], arcs=0, radius=rad + 16)
            )
    if params["mode"] == "d":
        angles.append(Angle("D", "A", "B", label=params["letter"], radius=18))
    fig = GeometryFigure(
        points=list(pts.values()),
        circles=[EuclidCircle("O", 1.0)],
        segments=[
            Segment("B", "D"),  # the diameter, through O and K
            Segment("A", "S"),  # the chord
            Segment("A", "B"),
            Segment("A", "D"),
            Segment("O", "S"),
            Segment("B", "S"),
            Segment("O", "R"),
        ],
        angles=angles,
        pose=Pose(**params["pose"]),
        width=380,
        height=340,
        pad=36,
    )
    return render_figure(fig)


# The theorem statements 10.1 may ask to complete: (the statement up to the gap,
# the completion).
_PERP_CHORD_THEOREMS = {
    "same_segment": (
        "Angles subtended at the circumference by the same chord, on the same side "
        "of it, are …",
        r"\text{equal.}",
    ),
    "semicircle": (
        "An angle at the circumference subtended by a diameter is …",
        r"\text{a right angle } (90^\circ)\text{.}",
    ),
    "centre_double": (
        "The angle a chord subtends at the centre of a circle is … the angle it "
        "subtends at the circumference, on the same side of the chord.",
        r"\text{twice (double)}",
    ),
    "midpoint_perpendicular": (
        "The line from the centre of a circle to the midpoint of a chord is …",
        r"\text{perpendicular to the chord.}",
    ),
    "perpendicular_bisects": (
        "The line from the centre of a circle perpendicular to a chord …",
        r"\text{bisects the chord.}",
    ),
    "cyclic_opposite": (
        "The opposite angles of a cyclic quadrilateral are …",
        r"\text{supplementary (they add up to } 180^\circ\text{).}",
    ),
}


@dataclass(frozen=True)
class _PerpChordValues:
    """The letters, the mode and the angle letter the stem shares with its parts."""

    a: str
    b: str
    d: str
    k: str
    o: str
    r: str
    s: str
    x: str  # the given angle's letter
    mode: str  # "b1": B̂₁ = x given; "d": D̂ = x given
    theorem: str


def _perp_chord_values(params: dict) -> _PerpChordValues:
    lab = params["labels"]
    return _PerpChordValues(
        a=lab["A"],
        b=lab["B"],
        d=lab["D"],
        k=lab["K"],
        o=lab["O"],
        r=lab["R"],
        s=lab["S"],
        x=params["letter"],
        mode=params["mode"],
        theorem=params["theorem"],
    )


def _hat(letter: str, number: str = "") -> str:
    return rf"\hat{{{letter}}}_{number}" if number else rf"\hat{{{letter}}}"


@registers(semicircle_perp_chord)
def template_semicircle_perp_chord(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2026 May/June P2 10: the diameter, the chord
    perpendicular to it, one angle given as a letter; a theorem to complete, three
    angles in terms of the letter, and a cyclic-quad proof."""
    v = _perp_chord_values(params)
    given = _hat(v.b, "1") if v.mode == "b1" else _hat(v.d)
    return ProblemCard(
        instruction=(
            rf"${v.o}$ is the centre of the circle and ${v.b}{v.o}{v.d}$ is a "
            rf"diameter. The chord ${v.a}{v.s}$ is perpendicular to ${v.b}{v.d}$ "
            rf"and meets it at ${v.k}$. ${v.r}$ is a point on ${v.b}{v.s}$, and "
            rf"${v.a}{v.b}$, ${v.a}{v.d}$, ${v.o}{v.s}$ and ${v.o}{v.r}$ are drawn. "
            rf"${given} = {v.x}$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            SEMICIRCLE_PERP_CHORD_PARTS, semicircle_perp_chord, v, detail
        ),
        graph_svg=_semicircle_perp_chord_scene(params),
    )


def _in_terms(v: _PerpChordValues, angle: str) -> str:
    return rf"Determine, with reasons, the size of ${angle}$ in terms of ${v.x}$."


def _semicircle_perp_chord_theorem(v: _PerpChordValues) -> PartText:
    statement, completion = _PERP_CHORD_THEOREMS[v.theorem]
    return PartText(
        f"Complete the following theorem statement: {statement}",
        [MemoLine(completion, hand=1)],
    )


def _semicircle_perp_chord_semicircle(v: _PerpChordValues) -> PartText:
    tri = f"{v.a}{v.b}{v.d}"
    # the step's reason here, the statement by hand (S and R, as the paper ticks
    # this line); its value is the asked angle below
    right = MemoLine.of(
        Ticked(rf"{v.d}\hat{{{v.a}}}{v.b} = 90^\circ", hand=1),
        Ticked(r"\quad(\angle\text{ in semi-circle})", engine=1),
    )
    asked = _hat(v.d) if v.mode == "b1" else _hat(v.b, "1")
    return PartText(
        _in_terms(v, asked),
        [
            right,
            MemoLine(
                rf"{asked} = 180^\circ - 90^\circ - {v.x} = 90^\circ - {v.x}"
                rf"\quad(\angle\text{{s of }}\triangle {tri})",
                engine=1,
            ),
        ],
    )


def _semicircle_perp_chord_same_segment(v: _PerpChordValues) -> PartText:
    s12 = rf"{_hat(v.s, '1')} + {_hat(v.s, '2')}"
    tri = f"{v.b}{v.k}{v.s}"
    if v.mode == "b1":
        segment, last = rf"90^\circ - {v.x}", rf"(90^\circ - {v.x}) = {v.x}"
    else:
        segment, last = v.x, rf"{v.x} = 90^\circ - {v.x}"
    return PartText(
        _in_terms(v, _hat(v.b, "2")),
        [
            MemoLine.of(  # S by hand, R by the engine (its value is the last line)
                Ticked(rf"{s12} = {_hat(v.d)} = {segment}", hand=1),
                Ticked(r"\quad(\angle\text{s in the same segment})", engine=1),
            ),
            rf"{v.b}\hat{{{v.k}}}{v.s} = 90^\circ\quad({v.a}{v.s} \perp {v.b}{v.d})",
            MemoLine(
                rf"{_hat(v.b, '2')} = 180^\circ - 90^\circ - {last}"
                rf"\quad(\angle\text{{s of }}\triangle {tri})",
                engine=1,
            ),
        ],
    )


def _semicircle_perp_chord_isosceles(v: _PerpChordValues) -> PartText:
    b2 = v.x if v.mode == "b1" else rf"90^\circ - {v.x}"
    if v.mode == "b1":
        last = rf"(90^\circ - {v.x}) - {v.x} = 90^\circ - 2{v.x}"
    else:
        last = rf"{v.x} - (90^\circ - {v.x}) = 2{v.x} - 90^\circ"
    return PartText(
        _in_terms(v, _hat(v.s, "1")),
        [
            MemoLine(
                rf"{_hat(v.s, '2')} = {_hat(v.b, '2')} = {b2}"
                rf"\quad(\angle\text{{s opp equal sides; }}{v.o}{v.b} = {v.o}{v.s})",
                hand=1,
            ),
            MemoLine(
                rf"{_hat(v.s, '1')} = ({_hat(v.s, '1')} + {_hat(v.s, '2')}) - "
                rf"{_hat(v.s, '2')} = {last}",
                engine=1,
            ),
        ],
    )


def _semicircle_perp_chord_cyclic(v: _PerpChordValues) -> PartText:
    quad = f"{v.o}{v.k}{v.s}{v.r}"
    return PartText(
        rf"It is further given that ${v.b}{v.r} = {v.r}{v.s}$. Prove that ${quad}$ "
        "is a cyclic quadrilateral.",
        [
            MemoLine.of(  # S then R, a tick each
                Ticked(rf"{_hat(v.r, '2')} = 90^\circ", hand=1),
                Ticked(
                    rf"\quad(\text{{line from centre to midpt "
                    rf"of chord; }}{v.b}{v.r} = {v.r}{v.s})",
                    hand=1,
                ),
            ),
            rf"{_hat(v.k, '3')} = 90^\circ\quad({v.a}{v.s} \perp {v.b}{v.d})",
            rf"{_hat(v.r, '2')} + {_hat(v.k, '3')} = 180^\circ",
            MemoLine(
                rf"\therefore {quad}\text{{ is a cyclic quad}}\quad(\text{{converse "
                r"opp }\angle\text{s of cyclic quad})",
                hand=1,
            ),
        ],
    )


SEMICIRCLE_PERP_CHORD_PARTS = (
    PartSpec("theorem", _semicircle_perp_chord_theorem, default_marks=1),
    PartSpec("semicircle", _semicircle_perp_chord_semicircle, default_marks=3),
    PartSpec("same_segment", _semicircle_perp_chord_same_segment, default_marks=3),
    PartSpec("isosceles", _semicircle_perp_chord_isosceles, default_marks=2),
    PartSpec("cyclic", _semicircle_perp_chord_cyclic, default_marks=3),
)


def _touching_circles_scene(params: dict) -> str:
    """The two touching circles: the larger the unit circle with A at its foot, the
    smaller its image under the scaling about A by m/n (so they touch at A and D, E
    sit m/n of the way along AB, AC); FG the common tangent at A, G and H computed
    where the tangent at C and DE produced meet it and each other. The angles are
    numbered at each vertex as the source numbers them."""
    lab = params["labels"]
    k = params["m"] / params["n"]
    at = touching_circles_layout(params["tb"], params["tc"], k)
    small = (0.0, -1.0 + k)

    def _outward(role: str, centre: tuple[float, float]) -> tuple[float, float]:
        x, y = at[role]
        return (x - centre[0], y - centre[1])

    (ex, ey), (hx, hy) = at["E"], at["H"]
    dirs = {
        "A": (0.0, -1.0),
        "B": _outward("B", (0.0, 0.0)),
        "C": _outward("C", (0.0, 0.0)),
        "D": _outward("D", small),
        "E": (-(hy - ey), hx - ex),  # off DH, on the side away from A
        "F": (0.0, -1.0),
        "G": (0.6, -0.8),
        "H": (hx - ex, hy - ey),
    }
    pts = {
        role: Point(role, x, y, label=lab[role], label_dir=dirs[role])
        for role, (x, y) in at.items()
    }
    angles = [
        Angle(v, r1, r2, label=num, arcs=0, radius=_number_radius(pts, v, r1, r2))
        for v, num, r1, r2 in TOUCHING_CIRCLES_NUMBERED
    ]
    fig = GeometryFigure(
        points=[
            Point("O1", 0.0, 0.0, dot=False, label=""),
            Point("O2", *small, dot=False, label=""),
            *pts.values(),
        ],
        circles=[EuclidCircle("O1", 1.0), EuclidCircle("O2", k)],
        segments=[
            Segment("F", "G"),  # the common tangent, through A
            Segment("A", "B"),
            Segment("A", "C"),
            Segment("B", "C"),
            Segment("D", "H"),  # DE produced to H
            Segment("C", "G"),  # the tangent at C, through H
        ],
        angles=angles,
        pose=Pose(**params["pose"]),
        width=420,
        height=320,
        pad=36,
    )
    return render_figure(fig)


@dataclass(frozen=True)
class _TouchingValues:
    """The letters, the ratio and the lengths the stem shares with its parts."""

    a: str
    b: str
    c: str
    d: str
    e: str
    f: str
    g: str
    h: str
    m: int
    n: int
    ae: int
    ec: int
    given: str  # "ae": AE printed, EC asked; "ec": the reverse
    ratio_form: str  # "quotient" or "product"


def _touching_values(params: dict) -> _TouchingValues:
    lab = params["labels"]
    return _TouchingValues(
        **{role.lower(): lab[role] for role in "ABCDEFGH"},
        m=params["m"],
        n=params["n"],
        ae=params["ae"],
        ec=params["ec"],
        given=params["given"],
        ratio_form=params["ratio_form"],
    )


@registers(touching_circles_similar)
def template_touching_circles_similar(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2026 May/June P2 11: two circles touching at
    A, their common tangent, the tangent at C; a similarity, a length from it, and
    two riders."""
    v = _touching_values(params)
    return ProblemCard(
        instruction=(
            rf"Two circles touch internally at ${v.a}$, and ${v.f}{v.a}$ is a tangent "
            rf"to both at ${v.a}$. The chords ${v.a}{v.b}$ and ${v.a}{v.c}$ of the "
            rf"larger circle cut the smaller circle at ${v.d}$ and ${v.e}$, and "
            rf"${v.b}{v.c}$ is drawn. The tangent to the larger circle at ${v.c}$ "
            rf"meets ${v.f}{v.a}$ produced at ${v.g}$, and ${v.d}{v.e}$ produced "
            rf"meets ${v.g}{v.c}$ at ${v.h}$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            TOUCHING_CIRCLES_PARTS, touching_circles_similar, v, detail
        ),
        graph_svg=_touching_circles_scene(params),
    )


def _frac(top: str, bottom: str) -> str:
    return rf"\frac{{{top}}}{{{bottom}}}"


def _touching_similar(v: _TouchingValues) -> PartText:
    a, b, c, d, e = v.a, v.b, v.c, v.d, v.e
    return PartText(
        rf"Prove that $\triangle {a}{d}{e}\ |||\ \triangle {a}{b}{c}$.",
        [
            rf"\text{{In }}\triangle {a}{d}{e}\text{{ and }}\triangle {a}{b}{c}:",
            MemoLine(
                rf"\hat{{{a}}}_2 = \hat{{{a}}}_2\quad(\text{{common}})",
                hand=1,
            ),
            MemoLine(
                rf"\hat{{{a}}}_1 = \hat{{{e}}}_1\quad(\text{{tan-chord theorem}})",
                hand=1,
            ),
            MemoLine(
                rf"\hat{{{a}}}_1 = \hat{{{c}}}_1\quad(\text{{tan-chord theorem}})",
                hand=1,
            ),
            rf"\therefore \hat{{{e}}}_1 = \hat{{{c}}}_1",
            rf"\hat{{{a}}}_3 = \hat{{{d}}}_1\text{{ and }}\hat{{{a}}}_3 = \hat{{{b}}}"
            r"\quad(\text{tan-chord theorem})",
            rf"\therefore \hat{{{d}}}_1 = \hat{{{b}}}",
            MemoLine(
                rf"\therefore \triangle {a}{d}{e}\ |||\ \triangle {a}{b}{c}"
                r"\quad(\angle\angle\angle)",
                hand=1,
            ),
        ],
    )


def _lowest(top: int, bottom: int) -> str:
    """top/bottom in lowest terms, as a whole number when it is one."""
    q = Fraction(top, bottom)
    if q.denominator == 1:
        return str(q.numerator)
    return _frac(str(q.numerator), str(q.denominator))


def _touching_length(v: _TouchingValues) -> PartText:
    a, b, c, d, e = v.a, v.b, v.c, v.d, v.e
    if v.given == "ae":
        known, asked, have, want = (
            rf"{a}{e} = {v.ae}\text{{ cm}}",
            f"{e}{c}",
            v.ae,
            v.ec,
        )
        sub = _frac(str(v.ae), f"{e}{c}")
        scale = Fraction(v.n - v.m, v.m)
    else:
        known, asked, have, want = (
            rf"{e}{c} = {v.ec}\text{{ cm}}",
            f"{a}{e}",
            v.ec,
            v.ae,
        )
        sub = _frac(f"{a}{e}", str(v.ec))
        scale = Fraction(v.m, v.n - v.m)
    # with 1 : 2, AE = EC: the length is the given one, and "× 1" would say nothing
    if scale == 1:
        last = rf"{asked} = {want}"
    else:
        last = rf"{asked} = {have} \times {_lowest(scale.numerator, scale.denominator)}"
        last += f" = {want}"
    return PartText(
        rf"It is further given that ${a}{d} : {a}{b} = {v.m} : {v.n}$ and ${known}$. "
        rf"Calculate the length of ${asked}$.",
        [
            rf"\hat{{{d}}}_1 = \hat{{{b}}}\quad(\text{{proved}})",
            MemoLine(
                rf"\therefore {d}{e} \parallel {b}{c}\quad(\text{{corresp }}"
                r"\angle\text{s equal})",
                hand=1,
            ),
            MemoLine.of(  # S then R, a tick each
                Ticked(
                    rf"{_frac(f'{a}{d}', f'{d}{b}')} = {_frac(f'{a}{e}', f'{e}{c}')}",
                    hand=1,
                ),
                Ticked(
                    rf"\quad(\text{{prop theorem; }}{d}{e} \parallel {b}{c})", hand=1
                ),
            ),
            rf"{_lowest(v.m, v.n - v.m)} = {sub}",
            MemoLine(
                rf"{last}\text{{ cm}}",
                engine=1,
            ),
        ],
    )


def _touching_ratio(v: _TouchingValues) -> PartText:
    a, b, c, d, e, h = v.a, v.b, v.c, v.d, v.e, v.h
    if v.ratio_form == "quotient":
        claim = rf"{_frac(f'{e}{h}', f'{e}{c}')} = {_frac(f'{c}{a}', f'{c}{b}')}"
    else:
        claim = rf"{e}{h} \cdot {c}{b} = {e}{c} \cdot {c}{a}"
    return PartText(
        f"Prove that ${claim}$.",
        [
            rf"\text{{In }}\triangle {e}{c}{h}\text{{ and }}\triangle {c}{b}{a}:",
            MemoLine(
                rf"\hat{{{e}}}_3 = \hat{{{c}}}_1\quad(\text{{alt }}\angle\text{{s; }}"
                rf"{d}{e} \parallel {b}{c})",
                hand=1,
            ),
            MemoLine.of(  # S then R, a tick each
                Ticked(rf"\hat{{{c}}}_2 = \hat{{{b}}}", hand=1),
                Ticked(r"\quad(\text{tan-chord theorem})", hand=1),
            ),
            rf"\therefore \hat{{{h}}}_1 = \hat{{{a}}}_2"
            r"\quad(\angle\text{s of }\triangle)",
            MemoLine(
                rf"\therefore \triangle {e}{c}{h}\ |||\ \triangle {c}{b}{a}"
                r"\quad(\angle\angle\angle)",
                hand=1,
            ),
            rf"\therefore {_frac(f'{e}{h}', f'{c}{a}')} = "
            rf"{_frac(f'{e}{c}', f'{c}{b}')}",
            rf"\therefore {claim}",
        ],
    )


def _touching_product(v: _TouchingValues) -> PartText:
    a, b, c, d, e, h = v.a, v.b, v.c, v.d, v.e, v.h
    eh_cb, ac_db = rf"{e}{h} \cdot {c}{b}", rf"{a}{c} \cdot {d}{b}"
    top = rf"{eh_cb} \cdot {d}{b}"
    m_top = top if v.m == 1 else rf"{v.m}\,{top}"
    n_ad = rf"{v.n}\,{a}{d}"
    claim = rf"{e}{c}^2 = {_frac(m_top, n_ad)}"
    ab = n_ad if v.m == 1 else rf"{_frac(str(v.n), str(v.m))}\,{a}{d}"
    return PartText(
        f"Prove that ${claim}$.",
        [
            MemoLine(
                rf"{e}{c} = {_frac(eh_cb, f'{c}{a}')}"
                r"\quad(\text{from the previous part})",
                hand=1,
            ),
            MemoLine(
                rf"{_frac(f'{e}{c}', f'{a}{c}')} = {_frac(f'{d}{b}', f'{a}{b}')}"
                rf"\quad(\text{{prop theorem; }}{d}{e} \parallel {b}{c})",
                hand=1,
            ),
            MemoLine(
                rf"\therefore {e}{c} = {_frac(ac_db, f'{a}{b}')}",
                hand=1,
            ),
            MemoLine(
                rf"{e}{c}^2 = {_frac(eh_cb, f'{c}{a}')} \times "
                rf"{_frac(ac_db, f'{a}{b}')} = "
                rf"{_frac(top, f'{a}{b}')}",
                hand=1,
            ),
            MemoLine(
                rf"{a}{b} = {ab}\quad({a}{d} : {a}{b} = {v.m} : {v.n})",
                hand=1,
            ),
            rf"\therefore {claim}",
        ],
    )


TOUCHING_CIRCLES_PARTS = (
    PartSpec("similar", _touching_similar, default_marks=4),
    PartSpec("length", _touching_length, default_marks=4),
    PartSpec("ratio", _touching_ratio, default_marks=4),
    PartSpec("product", _touching_product, default_marks=5),
)


def _tangent_circles_scene(params: dict) -> str:
    """The two touching circles: the larger the unit circle with A at its foot, the
    smaller its image under the scaling about A by k. EA is the tangent at A
    (drawn a little past A), EF the tangent at C, and AG, AF, AB, CD and GF the
    chords. The angles are numbered at each vertex."""
    lab = params["labels"]
    k = params["k"]
    at = tangent_circles_layout(k, params["phi"])
    small = (0.0, -1.0 + k)
    (ax, ay), (ex, ey) = at["A"], at["E"]
    run = math.dist(at["A"], at["E"])
    past = (ax + 0.35 * (ax - ex) / run, ay + 0.35 * (ay - ey) / run)

    def _away(role: str, centre: tuple[float, float]) -> tuple[float, float]:
        x, y = at[role]
        return (x - centre[0], y - centre[1])

    dirs = {
        "A": (0.0, -1.0),
        "B": _away("B", (0.0, 0.0)),
        "C": _away("C", small),
        "D": _away("D", small),
        "E": _away("E", (0.0, 0.0)),
        "F": _away("F", (0.0, 0.0)),
        "G": _away("G", (0.0, 0.0)),
    }
    pts = {
        role: Point(role, x, y, label=lab[role], label_dir=dirs[role])
        for role, (x, y) in at.items()
    }
    angles = [
        Angle(v, r1, r2, label=num, arcs=0, radius=_number_radius(pts, v, r1, r2))
        for v, num, r1, r2 in TANGENT_CIRCLES_NUMBERED
    ]
    fig = GeometryFigure(
        points=[
            Point("O1", 0.0, 0.0, dot=False, label=""),
            Point("O2", *small, dot=False, label=""),
            Point("T", *past, dot=False, label=""),
            *pts.values(),
        ],
        circles=[EuclidCircle("O1", 1.0), EuclidCircle("O2", k)],
        segments=[
            Segment("E", "T"),  # the tangent at A, a little past A
            Segment("E", "F"),  # the tangent at C, through B
            Segment("A", "G"),
            Segment("A", "F"),
            Segment("A", "B"),
            Segment("C", "D"),
            Segment("G", "F"),
        ],
        angles=angles,
        pose=Pose(**params["pose"]),
        width=420,
        height=320,
        pad=36,
    )
    return render_figure(fig)


@dataclass(frozen=True)
class _TangentCirclesValues:
    """The letters and the forms the stem shares with its parts."""

    a: str
    b: str
    c: str
    d: str
    e: str
    f: str
    g: str
    x: str  # the letter for the named angle
    given: str  # "EAG", "D1" or "C4": the angle named x
    product_form: str  # "product" or "quotient"
    square_form: str  # "quotient" or "product"

    def eag(self) -> str:
        return rf"{self.e}\hat{{{self.a}}}{self.g}"

    def afg(self) -> str:
        return rf"{self.a}\hat{{{self.f}}}{self.g}"

    def named(self) -> str:
        """The angle the stem names x, as printed."""
        return {
            "EAG": self.eag(),
            "D1": _hat(self.d, "1"),
            "C4": _hat(self.c, "4"),
        }[self.given]


def _tangent_circles_values(params: dict) -> _TangentCirclesValues:
    lab = params["labels"]
    return _TangentCirclesValues(
        **{role.lower(): lab[role] for role in "ABCDEFG"},
        x=params["letter"],
        given=params["given"],
        product_form=params["product_form"],
        square_form=params["square_form"],
    )


@registers(touching_circles_tangent)
def template_touching_circles_tangent(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2024 November P2 11: two circles touching
    at A with a common tangent there, a tangent to the smaller circle cutting the
    larger; four angles equal to x, then three riders."""
    v = _tangent_circles_values(params)
    a, b, c, d, e, f, g = v.a, v.b, v.c, v.d, v.e, v.f, v.g
    return ProblemCard(
        instruction=(
            rf"Two circles touch internally at ${a}$, where ${e}{a}$ is a tangent "
            rf"to both. The straight line ${e}{b}{c}{f}$ touches the smaller circle "
            rf"at ${c}$ and cuts the larger circle at ${b}$ and ${f}$. ${a}{c}$ "
            rf"produced meets the larger circle at ${g}$, and ${a}{f}$ cuts the "
            rf"smaller circle at ${d}$. The chords ${a}{b}$, ${c}{d}$ and "
            rf"${g}{f}$ are drawn. Let ${v.named()} = {v.x}$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            TOUCHING_CIRCLES_TANGENT_PARTS, touching_circles_tangent, v, detail
        ),
        graph_svg=_tangent_circles_scene(params),
    )


def _tangent_four_angles(v: _TangentCirclesValues) -> PartText:
    c, d, x = v.c, v.d, v.x
    d1, c1, c4 = _hat(d, "1"), _hat(c, "1"), _hat(c, "4")
    tan_chord = r"\quad(\text{tan-chord theorem})"
    vert = r"\quad(\text{vert opp }\angle\text{s})"
    # the chain from the named angle: each line equates one new angle with one
    # already known to be x
    chains = {
        "EAG": [
            (d1, v.eag(), tan_chord),
            (c1, d1, tan_chord),
            (c4, c1, vert),
            (v.afg(), v.eag(), tan_chord),
        ],
        "D1": [
            (v.eag(), d1, tan_chord),
            (c1, d1, tan_chord),
            (c4, c1, vert),
            (v.afg(), v.eag(), tan_chord),
        ],
        "C4": [
            (c1, c4, vert),
            (d1, c1, tan_chord),
            (v.eag(), d1, tan_chord),
            (v.afg(), v.eag(), tan_chord),
        ],
    }[v.given]
    return PartText(
        rf"Determine, with reasons, FOUR other angles equal to ${x}$.",
        # the paper's S and R on each tan-chord line, one on the vertically opposite
        # line, and one on the last (its reason is the same theorem again)
        [
            MemoLine(rf"{new} = {known} = {x}{why}", hand=1)
            if why == vert or i == len(chains) - 1
            else MemoLine.of(  # S then R, a tick each
                Ticked(rf"{new} = {known} = {x}", hand=1), Ticked(why, hand=1)
            )
            for i, (new, known, why) in enumerate(chains)
        ],
    )


def _tangent_product(v: _TangentCirclesValues) -> PartText:
    a, c, d, f, g = v.a, v.c, v.d, v.f, v.g
    ratio = rf"{_frac(f'{a}{g}', f'{a}{c}')} = {_frac(f'{a}{f}', f'{a}{d}')}"
    why = rf"\quad(\text{{prop theorem; }}{d}{c} \parallel {f}{g})"
    steps = [
        MemoLine(
            rf"{_hat(d, '1')} = {v.afg()} = {v.x}\quad(\text{{proved}})",
            hand=1,
        ),
        MemoLine(
            rf"\therefore {d}{c} \parallel {f}{g}"
            r"\quad(\text{corresp }\angle\text{s equal})",
            hand=1,
        ),
    ]
    if v.product_form == "product":
        claim = rf"{a}{g} \cdot {a}{d} = {a}{c} \cdot {a}{f}"
        steps += [  # S then R, a tick each
            MemoLine.of(Ticked(ratio, hand=1), Ticked(why, hand=1)),
            rf"\therefore {claim}",
        ]
    else:
        claim = ratio
        steps.append(  # S then R, a tick each
            MemoLine.of(Ticked(rf"\therefore {ratio}", hand=1), Ticked(why, hand=1))
        )
    return PartText(f"Prove that ${claim}$.", steps)


def _tangent_similar(v: _TangentCirclesValues) -> PartText:
    a, b, c, f, g = v.a, v.b, v.c, v.f, v.g
    return PartText(
        rf"Prove that $\triangle {a}{g}{f}\ |||\ \triangle {a}{b}{c}$.",
        [
            rf"\text{{In }}\triangle {a}{g}{f}\text{{ and }}\triangle {a}{b}{c}:",
            MemoLine(
                rf"\hat{{{g}}} = {_hat(b, '2')}"
                r"\quad(\angle\text{s in the same segment})",
                hand=1,
            ),
            MemoLine(
                rf"{v.afg()} = {_hat(c, '1')} = {v.x}\quad(\text{{proved}})",
                hand=1,
            ),
            MemoLine(
                rf"\therefore {_hat(a, '3')} = {_hat(a, '2')}"
                r"\quad(\angle\text{s of }\triangle)",
                hand=1,
            ),
            MemoLine(
                rf"\therefore \triangle {a}{g}{f}\ |||\ \triangle {a}{b}{c}"
                r"\quad(\angle\angle\angle)",
                hand=1,
            ),
        ],
    )


def _tangent_square(v: _TangentCirclesValues) -> PartText:
    a, b, c, d, f, g = v.a, v.b, v.c, v.d, v.f, v.g
    top = rf"{b}{c} \cdot {f}{c} \cdot {a}{f}"
    if v.square_form == "quotient":
        claim = rf"{g}{f}^2 = {_frac(top, f'{a}{d}')}"
    else:
        claim = rf"{a}{d} \cdot {g}{f}^2 = {top}"
    bc_af = rf"{b}{c} \cdot {a}{f}"
    ad_gf = rf"{a}{d} \cdot {g}{f}"
    return PartText(
        f"Prove that ${claim}$.",
        [
            MemoLine(
                rf"{_frac(f'{g}{f}', f'{b}{c}')} = {_frac(f'{a}{f}', f'{a}{c}')}"
                rf"\quad(\triangle {a}{g}{f}\ |||\ \triangle {a}{b}{c})",
                hand=1,
            ),
            MemoLine(
                rf"\therefore {g}{f} = {_frac(bc_af, f'{a}{c}')}",
                hand=1,
            ),
            rf"\text{{In }}\triangle {a}{c}{d}\text{{ and }}\triangle {f}{g}{c}:",
            rf"{_hat(d, '1')} = {_hat(c, '4')} = {v.x}\quad(\text{{proved}})",
            rf"{_hat(a, '3')} = {_hat(a, '2')} = {_hat(f, '2')}"
            r"\quad(\text{proved; }\angle\text{s in the same segment})",
            MemoLine(
                rf"\therefore \triangle {a}{c}{d}\ |||\ \triangle {f}{g}{c}"
                r"\quad(\angle\angle\angle)",
                hand=1,
            ),
            MemoLine(
                rf"\therefore {_frac(f'{a}{c}', f'{g}{f}')} = "
                rf"{_frac(f'{a}{d}', f'{f}{c}')},\ \text{{so }}{a}{c} = "
                rf"{_frac(ad_gf, f'{f}{c}')}",
                hand=1,
            ),
            MemoLine(
                rf"\therefore {g}{f} = {_frac(bc_af, ad_gf)} \cdot {f}{c}",
                hand=1,
            ),
            MemoLine(rf"\therefore {claim}", hand=1),
        ],
    )


TOUCHING_CIRCLES_TANGENT_PARTS = (
    PartSpec("four_angles", _tangent_four_angles, default_marks=6),
    PartSpec("product", _tangent_product, default_marks=4),
    PartSpec("similar", _tangent_similar, default_marks=4),
    PartSpec("square", _tangent_square, default_marks=6),
)


# Each numbered angle on the cyclic quad with its diagonal: (vertex role, number,
# its two rays), as the source numbers them. B̂ and D̂ carry no number.
HALF_ANGLE_NUMBERS = (
    ("A", "1", "C", "D"),
    ("A", "2", "B", "C"),
    ("C", "1", "D", "E"),
    ("C", "2", "A", "D"),
    ("C", "3", "B", "A"),
)


def _half_angle_scene(params: dict) -> str:
    """The cyclic quad ABCD at its drawn positions (the arcs make every printed
    angle the drawn one), BC produced to E, the diagonal AC, and the angles at A
    and C numbered as the source numbers them; the two givens carry their values."""
    lab, pos = params["labels"], params["pos"]
    pts = {
        role: circle_point(
            role,
            0.0,
            0.0,
            1.0,
            pos[role],
            label=lab[role],
            label_dir=(
                math.cos(math.radians(pos[role])),
                math.sin(math.radians(pos[role])),
            ),
        )
        for role in "ABCD"
    }
    b_pt, c_pt = pts["B"], pts["C"]
    ux, uy = c_pt.x - b_pt.x, c_pt.y - b_pt.y
    norm = math.hypot(ux, uy)
    pts["E"] = Point(
        "E",
        c_pt.x + ux / norm * 0.55,
        c_pt.y + uy / norm * 0.55,
        label=lab["E"],
        label_dir=(ux / norm, uy / norm),
    )
    givens = {("A", "2"): params["a2"], ("C", "1"): params["c1"]}
    angles = []
    for vertex, number, r1, r2 in HALF_ANGLE_NUMBERS:
        rad = _number_radius(pts, vertex, r1, r2)
        angles.append(Angle(vertex, r1, r2, label=number, arcs=0, radius=rad))
        if (vertex, number) in givens:  # the given sits beyond its numeral
            angles.append(
                Angle(
                    vertex,
                    r1,
                    r2,
                    label=f"{givens[vertex, number]}°",
                    arcs=0,
                    radius=rad + 24,
                )
            )
    fig = GeometryFigure(
        points=[Point("O", 0.0, 0.0, dot=False, label=""), *pts.values()],
        circles=[EuclidCircle("O", 1.0)],
        segments=[
            Segment("A", "B"),
            Segment("B", "C"),
            Segment("C", "E"),  # BC produced to E
            Segment("C", "D"),
            Segment("D", "A"),
            Segment("A", "C"),  # the diagonal
        ],
        angles=angles,
        pose=Pose(**params["pose"]),
        width=360,
        height=320,
        pad=36,
    )
    return render_figure(fig)


@dataclass(frozen=True)
class _HalfAngleValues:
    """The letters and angles the stem shares with its parts."""

    aa: str
    bb: str
    cc: str
    dd: str
    ee: str  # on BC produced
    a2: int  # Â₂, given
    c1: int  # Ĉ₁, given
    t: int  # Â₁ = Ĉ₂ = Ĉ₁ − Â₂
    relation: str  # "half" (Â₁ = ½B̂) or "double" (B̂ = 2Â₁)


def _half_angle_values(params: dict) -> _HalfAngleValues:
    lab = params["labels"]
    return _HalfAngleValues(
        aa=lab["A"],
        bb=lab["B"],
        cc=lab["C"],
        dd=lab["D"],
        ee=lab["E"],
        a2=params["a2"],
        c1=params["c1"],
        t=params["c1"] - params["a2"],
        relation=params["relation"],
    )


def _half_angle_relation(v: _HalfAngleValues) -> str:
    if v.relation == "half":
        return rf"\hat{{{v.aa}}}_1 = \tfrac{{1}}{{2}}\hat{{{v.bb}}}"
    return rf"\hat{{{v.bb}}} = 2\hat{{{v.aa}}}_1"


@registers(cyclic_quad_half_angle)
def template_cyclic_quad_half_angle(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2024 November P2 9: the cyclic quad, BC
    produced, the diagonal AC and three givens; two parts off the one figure."""
    v = _half_angle_values(params)
    aa, bb, cc, dd, ee = v.aa, v.bb, v.cc, v.dd, v.ee
    return ProblemCard(
        instruction=(
            rf"${aa}$, ${bb}$, ${cc}$ and ${dd}$ lie on a circle in that order. "
            rf"${bb}{cc}$ is produced to ${ee}$ and the diagonal ${aa}{cc}$ is "
            rf"drawn. ${_half_angle_relation(v)}$, "
            rf"$\hat{{{aa}}}_2 = {v.a2}^\circ$ and "
            rf"$\hat{{{cc}}}_1 = {v.c1}^\circ$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            CYCLIC_QUAD_HALF_ANGLE_PARTS, cyclic_quad_half_angle, v, detail
        ),
        graph_svg=_half_angle_scene(params),
    )


def _cyclic_quad_half_angle_exterior(v: _HalfAngleValues) -> PartText:
    aa, cc = v.aa, v.cc
    quad = f"{v.aa}{v.bb}{v.cc}{v.dd}"
    return PartText(
        rf"Calculate, giving a reason, the size of $\hat{{{aa}}}_1$.",
        [
            # the reason on this line, the value on the next
            MemoLine(
                rf"\hat{{{cc}}}_1 = {v.dd}\hat{{{aa}}}{v.bb} = \hat{{{aa}}}_1 + "
                rf"\hat{{{aa}}}_2\quad(\text{{ext }}\angle\text{{ of cyclic quad }}"
                rf"{quad})",
                engine=1,
            ),
            MemoLine(
                rf"\hat{{{aa}}}_1 = {v.c1}^\circ - {v.a2}^\circ = {v.t}^\circ", engine=1
            ),
        ],
    )


def _cyclic_quad_half_angle_isosceles(v: _HalfAngleValues) -> PartText:
    aa, bb, cc, dd = v.aa, v.bb, v.cc, v.dd
    quad = f"{aa}{bb}{cc}{dd}"
    return PartText(
        rf"Hence prove that ${aa}{dd} = {dd}{cc}$.",
        [
            MemoLine(
                rf"\hat{{{bb}}} = 2\hat{{{aa}}}_1 = 2 \times {v.t}^\circ "
                rf"= {2 * v.t}^\circ\quad(\text{{given}})",
                hand=1,
            ),
            MemoLine(
                rf"\hat{{{dd}}} = 180^\circ - {2 * v.t}^\circ = {180 - 2 * v.t}^\circ"
                rf"\quad(\text{{opp }}\angle\text{{s of cyclic quad }}{quad})",
                hand=1,
            ),
            MemoLine(
                rf"\hat{{{cc}}}_2 = 180^\circ - {180 - 2 * v.t}^\circ - {v.t}^\circ "
                rf"= {v.t}^\circ\quad(\angle\text{{s of }}\triangle {aa}{cc}{dd})",
                hand=1,
            ),
            MemoLine(
                rf"\hat{{{cc}}}_2 = \hat{{{aa}}}_1,\ \text{{so }}{aa}{dd} = {dd}{cc}"
                r"\quad(\text{sides opp equal }\angle\text{s})",
                hand=1,
            ),
        ],
    )


CYCLIC_QUAD_HALF_ANGLE_PARTS = (
    PartSpec("exterior", _cyclic_quad_half_angle_exterior, default_marks=2),
    PartSpec("isosceles", _cyclic_quad_half_angle_isosceles, default_marks=4),
)


# Where each letter is pushed from its point, in layout space (the chord PS along
# the bottom, W above S): away from the lines that meet there.
_DCP_LABEL_DIRS = {
    "O": (-1.0, 0.45),
    "P": (-1.0, -0.5),
    "W": (0.5, 1.0),
    "S": (0.35, -1.0),
    "R": (0.0, -1.0),
    "T": (1.0, -0.4),
    "V": (1.0, 0.3),
}


def _diameter_chord_scene(params: dict) -> str:
    """The circle with its diameter PW, the chord PS produced to T, OR ⊥ PS (its
    right angle marked), SW and OT meeting at V — at the drawn positions, which hold
    ST : RS and OV : OT to the printed numbers."""
    lab, pts = params["labels"], params["pts"]
    points = [
        Point(
            role,
            x,
            y,
            label="O" if role == "O" else lab[role],
            label_dir=_DCP_LABEL_DIRS[role],
        )
        for role, (x, y) in pts.items()
    ]
    fig = GeometryFigure(
        points=points,
        circles=[EuclidCircle("O", 1.0)],
        segments=[
            Segment("P", "W"),  # the diameter
            Segment("P", "T"),  # PS produced to T
            Segment("S", "W"),
            Segment("O", "R"),
            Segment("O", "T"),
        ],
        angles=[Angle("R", "O", "S", right=True)],
        pose=Pose(**params["pose"]),
        width=420,
        height=300,
        pad=30,
    )
    return render_figure(fig)


@dataclass(frozen=True)
class _DiameterChordValues:
    """The letters and lengths the stem shares with its parts."""

    pp: str
    ww: str
    ss: str
    rr: str
    tt: str
    vv: str
    n: int  # OV : OT = 1 : n
    rs: int  # RS = PR = ST/(n − 1)
    st: int  # given
    ask: str  # "PT" or "RT"
    ratio_form: str  # "OT" (OV : OT = 1 : n) or "VT" (OV : VT = 1 : n − 1)


def _diameter_chord_values(params: dict) -> _DiameterChordValues:
    lab = params["labels"]
    return _DiameterChordValues(
        pp=lab["P"],
        ww=lab["W"],
        ss=lab["S"],
        rr=lab["R"],
        tt=lab["T"],
        vv=lab["V"],
        n=params["n"],
        rs=params["rs"],
        st=params["st"],
        ask=params["ask"],
        ratio_form=params["ratio_form"],
    )


def _diameter_chord_given_ratio(v: _DiameterChordValues) -> str:
    if v.ratio_form == "OT":
        return rf"O{v.vv} : O{v.tt} = 1 : {v.n}"
    return rf"O{v.vv} : {v.vv}{v.tt} = 1 : {v.n - 1}"


@registers(diameter_chord_proportion)
def template_diameter_chord_proportion(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2024 November P2 10.2: the diameter, the
    perpendicular from the centre to a chord produced, the ratio on OT and ST;
    two parts off the one figure."""
    v = _diameter_chord_values(params)
    pp, ww, ss, rr, tt, vv = v.pp, v.ww, v.ss, v.rr, v.tt, v.vv
    return ProblemCard(
        instruction=(
            rf"$O$ is the centre of the circle, and ${pp}$, ${ww}$ and ${ss}$ lie "
            rf"on it with ${pp}{ww}$ a diameter. ${rr}$ is the point on ${pp}{ss}$ "
            rf"with $O{rr} \perp {pp}{ss}$. ${pp}{ss}$ is produced to ${tt}$, and "
            rf"${ss}{ww}$ meets $O{tt}$ at ${vv}$. "
            rf"${_diameter_chord_given_ratio(v)}$ and ${ss}{tt} = {v.st}$ units."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            DIAMETER_CHORD_PROPORTION_PARTS, diameter_chord_proportion, v, detail
        ),
        graph_svg=_diameter_chord_scene(params),
    )


def _diameter_chord_proportion_ratio(v: _DiameterChordValues) -> PartText:
    pp, ww, ss, rr = v.pp, v.ww, v.ss, v.rr
    return PartText(
        rf"Prove that $O{rr} : {ww}{ss} = 1 : 2$, giving reasons.",
        [
            MemoLine.of(  # S then R, a tick each
                Ticked(rf"{pp}{rr} = {rr}{ss}", hand=1),
                Ticked(r"\quad(\text{line from centre} \perp \text{chord})", hand=1),
            ),
            MemoLine(
                rf"{pp}O = O{ww}\quad(\text{{radii}})",
                hand=1,
            ),
            MemoLine.of(  # S then R, a tick each
                Ticked(
                    rf"O{rr} \parallel {ww}{ss}\ \text{{and}}\ O{rr} = \tfrac{{1}}{{2}}"
                    rf"{ww}{ss}",
                    hand=1,
                ),
                Ticked(
                    rf"\quad(\text{{midpoint theorem in }}\triangle {pp}{ww}{ss})",
                    hand=1,
                ),
            ),
            rf"O{rr} : {ww}{ss} = 1 : 2",
        ],
    )


def _diameter_chord_proportion_length(v: _DiameterChordValues) -> PartText:
    pp, ss, rr, tt, vv = v.pp, v.ss, v.rr, v.tt, v.vv
    k = v.n - 1
    steps = [
        rf"\text{{In }}\triangle {tt}{rr}O:\ {ss}{vv} \parallel {rr}O"
        r"\quad(\text{shown in the first part})",
    ]
    if v.ratio_form == "OT":
        steps.append(
            rf"O{vv} : {vv}{tt} = 1 : ({v.n} - 1) = 1 : {k}"
            rf"\quad(O{vv} : O{tt} = 1 : {v.n})"
        )
    steps.append(
        MemoLine(
            rf"\frac{{{rr}{ss}}}{{{ss}{tt}}} = \frac{{O{vv}}}{{{vv}{tt}}} = "
            rf"\frac{{1}}{{{k}}}\quad(\text{{prop theorem; }}{ss}{vv} \parallel {rr}O)",
            hand=1,
        )
    )
    if k == 1:
        steps.append(MemoLine(rf"{rr}{ss} = {ss}{tt} = {v.rs}", hand=1))
    else:
        steps.append(MemoLine(rf"{rr}{ss} = \frac{{{v.st}}}{{{k}}} = {v.rs}", hand=1))
    if v.ask == "PT":
        steps += [
            MemoLine(
                rf"{pp}{rr} = {rr}{ss} = {v.rs}\quad(\text{{line from centre}} \perp "
                r"\text{chord})",
                hand=1,
            ),
            MemoLine(
                rf"{pp}{tt} = {pp}{rr} + {rr}{ss} + {ss}{tt} = {v.rs} + {v.rs} + "
                rf"{v.st} = {2 * v.rs + v.st}\text{{ units}}",
                engine=1,
            ),
        ]
        asked = f"{pp}{tt}"
    else:
        # no line-from-centre step on this ask: the sum carries that mark
        steps.append(
            MemoLine(
                rf"{rr}{tt} = {rr}{ss} + {ss}{tt} = {v.rs} + {v.st} = "
                rf"{v.rs + v.st}\text{{ units}}",
                engine=1,
                hand=1,
            )
        )
        asked = f"{rr}{tt}"
    return PartText(rf"Calculate the length of ${asked}$.", steps)


DIAMETER_CHORD_PROPORTION_PARTS = (
    PartSpec("ratio", _diameter_chord_proportion_ratio, default_marks=5),
    PartSpec("length", _diameter_chord_proportion_length, default_marks=4),
)


def _linear_deg(coef: int, const: int, var: str) -> str:
    """``coef·var + const`` in degrees, as a paper prints it: 4x + 100°, x − 12°, 2x."""
    head = var if coef == 1 else f"{coef}{var}"
    if const == 0:
        return head
    sign = "+" if const > 0 else "-"
    return rf"{head} {sign} {abs(const)}^\circ"


def _quad_name(lab: dict) -> str:
    """The quadrilateral's name in its order round the circle, from its first letter
    alphabetically and towards the nearer one: ABCD, not CDAB or ADCB."""
    ring = [lab[r] for r in ("A", "B", "C", "D")]
    i = ring.index(min(ring))
    fwd = ring[i:] + ring[:i]
    back = [fwd[0]] + fwd[1:][::-1]
    return "".join(min(fwd, back))


def _centre_cyclic_quad_scene(params: dict) -> str:
    """The circle about O, the quadrilateral round it, the radii OB and OD, and Ô₁
    marked on C's side (reflex when it is), at the drawn positions."""
    lab, pts = params["labels"], params["pts"]
    ax, ay = pts["A"]
    points = [
        Point(
            role,
            x,
            y,
            label="O" if role == "O" else lab[role],
            # vertices: outward from the centre; O: towards A, clear of Ô₁'s arc
            label_dir=(ax, ay) if role == "O" else (x, y),
        )
        for role, (x, y) in pts.items()
    ]
    fig = GeometryFigure(
        points=points,
        circles=[EuclidCircle("O", 1.0)],
        segments=[
            Segment("A", "B"),
            Segment("B", "C"),
            Segment("C", "D"),
            Segment("D", "A"),
            Segment("O", "B"),
            Segment("O", "D"),
        ],
        angles=[Angle("O", "B", "D", label="1", through="C", radius=15.0)],
        pose=Pose(**params["pose"]),
        width=340,
        height=300,
        pad=30,
    )
    return render_figure(fig)


@registers(centre_cyclic_quad_in_x)
def template_centre_cyclic_quad_in_x(
    params: dict, *, conv: Conventions = NSC, **_
) -> ProblemCard:
    """The card for 2023 November P2 8.2: the angle at the centre and the angle at C
    in a letter; the angle at A by the centre, then opposite angles, then solve."""
    lab, v = params["labels"], params["var"]
    a, c = lab["A"], lab["C"]
    p, q, r, s = params["p"], params["q"], params["r"], params["s"]
    half_p, half_q = p // 2, q // 2
    k, rhs = half_p + r, 180 - half_q - s
    centre = _linear_deg(p, q, v)
    at_a = _linear_deg(half_p, half_q, v)
    at_c = _linear_deg(r, s, v)
    hat_a, hat_c = rf"\hat{{{a}}}", rf"\hat{{{c}}}"
    return ProblemCard(
        instruction=(
            rf"$O$ is the centre of the circle and ${_quad_name(lab)}$ is a cyclic "
            rf"quadrilateral. $O{lab['B']}$ and $O{lab['D']}$ are drawn. "
            rf"If $\hat{{O}}_1 = {centre}$ and ${hat_c} = {at_c}$, calculate, giving "
            rf"reasons, the value of ${v}$."
        ),
        display_math="",
        worked_steps=[
            MemoLine.of(  # S then R, a tick each
                Ticked(
                    rf"{hat_a} = \tfrac{{1}}{{2}}\hat{{O}}_1 = "
                    rf"\tfrac{{1}}{{2}}({centre}) = {at_a}",
                    hand=1,
                ),
                Ticked(
                    r"\quad(\angle\text{ at centre} = 2 \times \angle"
                    r"\text{ at circumference})",
                    hand=1,
                ),
            ),
            MemoLine.of(  # S then R, a tick each
                Ticked(rf"{hat_a} + {hat_c} = 180^\circ", hand=1),
                Ticked(r"\quad(\text{opp }\angle\text{s of cyclic quad})", hand=1),
            ),
            rf"({at_a}) + ({at_c}) = 180^\circ",
            rf"{_linear_deg(k, 0, v)} = {rhs}^\circ",
            MemoLine(
                rf"{v} = {params['x']}^\circ",
                engine=1,
            ),
        ],
        graph_svg=_centre_cyclic_quad_scene(params),
    )


def _chord_small_circle_scene(params: dict) -> str:
    """The two circles: the larger the unit circle about O, the smaller on the
    radius OB as diameter (its centre the midpoint of OB, not drawn), the chord AB,
    OM, and the right angle at M."""
    lab, pts = params["labels"], params["pts"]
    (ax, ay), (mx, my) = pts["A"], pts["M"]
    points = [
        Point("O", 0.0, 0.0, label=lab["O"], label_dir=(-mx, -my)),
        Point("B", 1.0, 0.0, label=lab["B"], label_dir=(1.0, 0.0)),
        Point("A", ax, ay, label=lab["A"], label_dir=(ax, ay)),
        # M's label along OM produced: across the chord from O and the right angle
        Point("M", mx, my, label=lab["M"], label_dir=(mx, my)),
        Point("C", 0.5, 0.0, dot=False, label=""),
    ]
    fig = GeometryFigure(
        points=points,
        circles=[EuclidCircle("O", 1.0), EuclidCircle("C", 0.5)],
        segments=[Segment("A", "B"), Segment("O", "B"), Segment("O", "M")],
        angles=[Angle("M", "O", "B", right=True)],
        pose=Pose(**params["pose"]),
        width=320,
        height=300,
        pad=30,
    )
    return render_figure(fig)


def _surd_tex(n: int) -> str:
    """√n in simplest form: ``6``, ``\\sqrt{7}`` or ``5\\sqrt{3}``."""
    out = 1
    for f in range(math.isqrt(n), 1, -1):
        if n % (f * f) == 0:
            out = f
            break
    rest = n // (out * out)
    if rest == 1:
        return str(out)
    return rf"\sqrt{{{rest}}}" if out == 1 else rf"{out}\sqrt{{{rest}}}"


@dataclass(frozen=True)
class _ChordSmallValues:
    """The letters and numbers the stem shares with its parts."""

    a: str
    b: str
    m: str
    o: str
    mode: str  # "OB": OM given, OB asked; "OM": OB given, OM asked
    ob: int
    om: int
    ab_sq: int  # AB²


def _chord_small_values(params: dict) -> _ChordSmallValues:
    lab = params["labels"]
    return _ChordSmallValues(
        a=lab["A"],
        b=lab["B"],
        m=lab["M"],
        o=lab["O"],
        mode=params["mode"],
        ob=params["R"],
        om=params["a"],
        ab_sq=params["ab_sq"],
    )


@registers(chord_through_small_circle)
def template_chord_through_small_circle(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2023 November P2 8.3: the right angle in the
    smaller circle's semicircle, then a length by the bisected chord and
    Pythagoras."""
    v = _chord_small_values(params)
    return ProblemCard(
        instruction=(
            rf"The larger circle has centre ${v.o}$, and ${v.o}{v.b}$ is a diameter "
            rf"of the smaller circle. ${v.a}{v.b}$ is a chord of the larger circle, "
            rf"and it cuts the smaller circle again at ${v.m}$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            CHORD_THROUGH_SMALL_CIRCLE_PARTS, chord_through_small_circle, v, detail
        ),
        graph_svg=_chord_small_circle_scene(params),
    )


def _chord_through_small_circle_right(v: _ChordSmallValues) -> PartText:
    angle = rf"{v.o}\hat{{{v.m}}}{v.b}"
    return PartText(
        f"Write down the size of ${angle}$, with a reason.",
        [
            MemoLine.of(  # S then R, a tick each
                Ticked(rf"{angle} = 90^\circ", engine=1),
                Ticked(
                    rf"\quad(\angle\text{{ in semi-circle; }}{v.o}{v.b}"
                    r"\text{ a diameter})",
                    engine=1,
                ),
            ),
        ],
    )


def _chord_through_small_circle_length(v: _ChordSmallValues) -> PartText:
    ab, mb, om, ob = f"{v.a}{v.b}", f"{v.m}{v.b}", f"{v.o}{v.m}", f"{v.o}{v.b}"
    mb_sq = v.ab_sq // 4
    whole_ab = math.isqrt(v.ab_sq) ** 2 == v.ab_sq
    printed_ab = str(math.isqrt(v.ab_sq)) if whole_ab else rf"\sqrt{{{v.ab_sq}}}"
    mb_val = _surd_tex(mb_sq)
    mb_term = mb_val if math.isqrt(mb_sq) ** 2 == mb_sq else f"({mb_val})"
    if v.mode == "OB":
        given, asked = rf"{om} = {v.om}", ob
        last = [
            MemoLine(
                rf"{ob}^2 = {om}^2 + {mb}^2\quad(\text{{Pythagoras}})",
                hand=1,
            ),
            rf"{ob}^2 = {v.om}^2 + {mb_term}^2 = {v.om * v.om} + {mb_sq} "
            rf"= {v.ob * v.ob}",
            MemoLine(
                rf"{ob} = {v.ob}\text{{ units}}",
                engine=1,
            ),
        ]
    else:
        given, asked = rf"{ob} = {v.ob}", om
        last = [
            MemoLine(
                rf"{om}^2 = {ob}^2 - {mb}^2\quad(\text{{Pythagoras}})",
                hand=1,
            ),
            rf"{om}^2 = {v.ob}^2 - {mb_term}^2 = {v.ob * v.ob} - {mb_sq} "
            rf"= {v.om * v.om}",
            MemoLine(
                rf"{om} = {v.om}\text{{ units}}",
                engine=1,
            ),
        ]
    steps = [] if whole_ab else [rf"{ab} = {printed_ab} = {_surd_tex(v.ab_sq)}"]
    return PartText(
        rf"Given that ${ab} = {printed_ab}$ units and ${given}$ units, calculate, "
        rf"with reasons, the length of ${asked}$.",
        [
            *steps,
            MemoLine.of(  # S then R, a tick each
                Ticked(rf"{mb} = \tfrac{{1}}{{2}}{ab} = {mb_val}", hand=1),
                Ticked(
                    r"\quad(\text{line from centre }\perp\text{ chord bisects chord})",
                    hand=1,
                ),
            ),
            *last,
        ],
    )


CHORD_THROUGH_SMALL_CIRCLE_PARTS = (
    PartSpec("right", _chord_through_small_circle_right, default_marks=2),
    PartSpec("length", _chord_through_small_circle_length, default_marks=4),
)


def _unit(x: float, y: float) -> tuple[float, float]:
    r = math.hypot(x, y)
    return (x / r, y / r)


def _parallelogram_produced_scene(params: dict) -> str:
    """The parallelogram ABCD, AD produced to E, and EB crossing DC at F — at the
    drawn positions, which hold EB : AB, AD : DE and DF : FC to the printed
    numbers."""
    lab, pts = params["labels"], params["pts"]
    (dx, dy), (ex, ey) = pts["D"], pts["E"]
    (fx, fy), (cx, cy) = pts["F"], pts["C"]
    mid = ((dx + 1.0) / 2, dy / 2)  # the parallelogram's centre
    fc, fe = _unit(cx - fx, cy - fy), _unit(ex - fx, ey - fy)
    dirs = {
        "A": (-mid[0], -mid[1]),
        "B": (1.0 - mid[0], -mid[1]),
        "C": (cx - mid[0], cy - mid[1]),
        "D": (-ey, ex),  # left of AE, away from B
        "E": (ex, ey),  # along AE produced
        "F": (fc[0] + fe[0], fc[1] + fe[1]),  # between FC and FE
    }
    points = [
        Point(role, x, y, label=lab[role], label_dir=dirs[role])
        for role, (x, y) in pts.items()
    ]
    fig = GeometryFigure(
        points=points,
        segments=[
            Segment("A", "B"),
            Segment("B", "C"),
            Segment("C", "D"),
            Segment("A", "E"),  # AD produced
            Segment("E", "B"),
        ],
        pose=Pose(**params["pose"]),
        width=360,
        height=320,
        pad=30,
    )
    return render_figure(fig)


@dataclass(frozen=True)
class _ParallelogramProducedValues:
    """The letters and numbers the stem shares with its parts."""

    a: str
    b: str
    c: str
    d: str
    e: str
    f: str
    m: int  # AD : DE = m : n
    n: int
    ab: int
    eb: int
    ratio_form: str  # "DE": AD : DE = m : n; "AE": AD : AE = m : m + n
    prop_ask: str  # "FB" or "EF"
    length_ask: str  # "FC" or "DF"


def _parallelogram_produced_values(params: dict) -> _ParallelogramProducedValues:
    lab = params["labels"]
    return _ParallelogramProducedValues(
        a=lab["A"],
        b=lab["B"],
        c=lab["C"],
        d=lab["D"],
        e=lab["E"],
        f=lab["F"],
        m=params["m"],
        n=params["n"],
        ab=params["ab"],
        eb=params["eb"],
        ratio_form=params["ratio_form"],
        prop_ask=params["prop_ask"],
        length_ask=params["length_ask"],
    )


def _pps_given_ratio(v: _ParallelogramProducedValues) -> str:
    if v.ratio_form == "DE":
        return rf"{v.a}{v.d} : {v.d}{v.e} = {v.m} : {v.n}"
    return rf"{v.a}{v.d} : {v.a}{v.e} = {v.m} : {v.m + v.n}"


def _pps_in_p(v: _ParallelogramProducedValues) -> str:
    """The ratio as lengths in p, the third one the sum or the difference."""
    k = v.m + v.n
    ad, de, ae = f"{v.a}{v.d}", f"{v.d}{v.e}", f"{v.a}{v.e}"
    if v.ratio_form == "DE":
        return rf"{ad} = {v.m}p,\ {de} = {v.n}p,\ \text{{so }}{ae} = {k}p"
    return rf"{ad} = {v.m}p,\ {ae} = {k}p,\ \text{{so }}{de} = {v.n}p"


@registers(parallelogram_produced_side)
def template_parallelogram_produced_side(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2023 November P2 9: a parallelogram with a
    side produced and a line from its end cutting the opposite side; a length by
    proportion, a similarity proof, then a length from it."""
    v = _parallelogram_produced_values(params)
    a, b, c, d, e, f = v.a, v.b, v.c, v.d, v.e, v.f
    return ProblemCard(
        instruction=(
            rf"${a}{b}{c}{d}$ is a parallelogram, and ${e}$ is a point on ${a}{d}$ "
            rf"produced with ${_pps_given_ratio(v)}$. ${e}{b}$ crosses ${d}{c}$ at "
            rf"${f}$. ${a}{b} = {v.ab}$ units and ${e}{b} = {v.eb}$ units."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            PARALLELOGRAM_PRODUCED_SIDE_PARTS, parallelogram_produced_side, v, detail
        ),
        graph_svg=_parallelogram_produced_scene(params),
    )


def _parallelogram_produced_side_prop(v: _ParallelogramProducedValues) -> PartText:
    a, b, d, e, f = v.a, v.b, v.d, v.e, v.f
    k = v.m + v.n
    if v.prop_ask == "FB":
        asked, top, num = f"{f}{b}", f"{a}{d}", v.m
    else:
        asked, top, num = f"{e}{f}", f"{d}{e}", v.n
    return PartText(
        rf"Calculate, with reasons, the length of ${asked}$.",
        [
            MemoLine.of(  # S then R, a tick each
                Ticked(
                    rf"\frac{{{asked}}}{{{e}{b}}} = \frac{{{top}}}{{{a}{e}}}", hand=1
                ),
                Ticked(
                    rf"\quad(\text{{prop theorem; }}{d}{f} \parallel {a}{b})", hand=1
                ),
            ),
            _pps_in_p(v),
            rf"\frac{{{asked}}}{{{v.eb}}} = \frac{{{num}p}}{{{k}p}}",
            MemoLine(
                rf"{asked} = \frac{{{num}}}{{{k}}} \times {v.eb} = {num * v.eb // k}"
                r"\text{ units}",
                engine=1,
            ),
        ],
    )


def _parallelogram_produced_side_similar(
    v: _ParallelogramProducedValues,
) -> PartText:
    a, b, d, e, f = v.a, v.b, v.d, v.e, v.f
    small, big = f"{e}{d}{f}", f"{e}{a}{b}"
    par = rf"{d}{f} \parallel {a}{b}"
    return PartText(
        rf"Prove that $\triangle {small}\ |||\ \triangle {big}$.",
        [
            rf"\text{{In }}\triangle {small}\text{{ and }}\triangle {big}:",
            MemoLine(
                rf"\hat{{{e}}}\text{{ is common}}",
                hand=1,
            ),
            MemoLine(
                rf"{e}\hat{{{d}}}{f} = {e}\hat{{{a}}}{b}\quad(\text{{corresp }}"
                rf"\angle\text{{s; }}{par})",
                hand=1,
            ),
            MemoLine(
                rf"{e}\hat{{{f}}}{d} = {e}\hat{{{b}}}{a}\quad(\text{{corresp }}"
                rf"\angle\text{{s; }}{par})",
                hand=1,
            ),
            rf"\therefore \triangle {small}\ |||\ \triangle {big}"
            r"\quad(\angle\angle\angle)",
        ],
    )


def _parallelogram_produced_side_length(
    v: _ParallelogramProducedValues,
) -> PartText:
    a, b, c, d, e, f = v.a, v.b, v.c, v.d, v.e, v.f
    k = v.m + v.n
    df = v.n * v.ab // k
    # two hand marks: the ratio, then the substitution (DF) or the opposite
    # sides (FC), whichever the ask needs
    steps = [
        MemoLine(
            rf"\frac{{{d}{f}}}{{{a}{b}}} = \frac{{{e}{d}}}{{{e}{a}}}\quad"
            r"(|||\ \triangle\text{s})",
            hand=1,
        ),
        MemoLine(
            rf"\frac{{{d}{f}}}{{{v.ab}}} = \frac{{{v.n}p}}{{{k}p}}",
            hand=int(v.length_ask == "DF"),
        ),
    ]
    if v.length_ask == "DF":
        steps.append(
            MemoLine(
                rf"{d}{f} = \frac{{{v.n}}}{{{k}}} \times {v.ab} = {df}\text{{ units}}",
                engine=1,
            )
        )
        asked = f"{d}{f}"
    else:
        steps += [
            rf"{d}{f} = \frac{{{v.n}}}{{{k}}} \times {v.ab} = {df}",
            MemoLine(
                rf"{d}{c} = {a}{b} = {v.ab}\quad(\text{{opp sides of parallelogram}})",
                hand=1,
            ),
            MemoLine(
                rf"{f}{c} = {d}{c} - {d}{f} = {v.ab} - {df} = {v.ab - df}"
                r"\text{ units}",
                engine=1,
            ),
        ]
        asked = f"{f}{c}"
    return PartText(rf"Calculate, with reasons, the length of ${asked}$.", steps)


PARALLELOGRAM_PRODUCED_SIDE_PARTS = (
    PartSpec("prop", _parallelogram_produced_side_prop, default_marks=3),
    PartSpec("similar", _parallelogram_produced_side_similar, default_marks=3),
    PartSpec("length", _parallelogram_produced_side_length, default_marks=3),
)


def _isosceles_tangents_scene(params: dict) -> str:
    """The circle with the cyclic quad PQRS (PQ = PR), the tangents at P and R
    meeting at A (each drawn a little past its point of contact), QS produced to A,
    RS produced to B, PS produced to C, and PR. The angles are numbered at S, R, P
    and A."""
    lab, at = params["labels"], params["pts"]

    def _past(role: str) -> tuple[float, float]:
        (x, y), (ax, ay) = at[role], at["A"]
        run = math.dist((x, y), (ax, ay))
        return (x + 0.3 * (x - ax) / run, y + 0.3 * (y - ay) / run)

    (mx, my) = at["M"]
    to_q = _unit(at["Q"][0] - mx, at["Q"][1] - my)
    to_r = _unit(at["R"][0] - mx, at["R"][1] - my)
    dirs = {role: at[role] for role in ("P", "Q", "R", "A", "B", "C")}
    dirs["M"] = (to_q[0] + to_r[0], to_q[1] + to_r[1])  # between MQ and MR
    # Ŝ₁–Ŝ₃ fill the half-turn from SA round to SQ; the letter goes in Q̂SR
    (sx, sy) = at["S"]
    sq = _unit(at["Q"][0] - sx, at["Q"][1] - sy)
    sr = _unit(at["R"][0] - sx, at["R"][1] - sy)
    dirs["S"] = (sq[0] + sr[0], sq[1] + sr[1])
    pts = {
        role: Point(role, x, y, label=lab[role], label_dir=dirs[role])
        for role, (x, y) in at.items()
    }
    angles = [
        Angle(v, r1, r2, label=num, arcs=0, radius=_number_radius(pts, v, r1, r2))
        for v, num, r1, r2 in ISOSCELES_TANGENTS_NUMBERED
    ]
    fig = GeometryFigure(
        points=[
            Point("O", 0.0, 0.0, dot=False, label=""),
            Point("TP", *_past("P"), dot=False, label=""),
            Point("TR", *_past("R"), dot=False, label=""),
            *pts.values(),
        ],
        circles=[EuclidCircle("O", 1.0)],
        segments=[
            Segment("A", "TP"),  # the tangent at P, through B
            Segment("A", "TR"),  # the tangent at R, through C
            Segment("P", "Q"),
            Segment("Q", "R"),
            Segment("R", "B"),  # RS produced
            Segment("P", "C"),  # PS produced
            Segment("Q", "A"),  # QS produced, through M
            Segment("P", "R"),
        ],
        angles=angles,
        pose=Pose(**params["pose"]),
        width=420,
        height=340,
        pad=36,
    )
    return render_figure(fig)


@dataclass(frozen=True)
class _IsoscelesTangentsValues:
    """The letters the stem shares with its parts."""

    p: str
    q: str
    r: str
    s: str
    a: str
    b: str
    c: str
    m: str


def _isosceles_tangents_values(params: dict) -> _IsoscelesTangentsValues:
    lab = params["labels"]
    return _IsoscelesTangentsValues(*(lab[k] for k in ISOSCELES_TANGENTS_ROLES))


@registers(isosceles_cyclic_two_tangents)
def template_isosceles_cyclic_two_tangents(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2023 November P2 10: an isosceles cyclic
    quad, the tangents at two of its vertices meeting on a diagonal produced; three
    riders."""
    v = _isosceles_tangents_values(params)
    p, q, r, s, a, b, c, m = v.p, v.q, v.r, v.s, v.a, v.b, v.c, v.m
    return ProblemCard(
        instruction=(
            rf"${p}{q}{r}{s}$ is a cyclic quadrilateral with ${p}{q} = {p}{r}$. "
            rf"The tangents to the circle at ${p}$ and ${r}$ meet at ${a}$, a point "
            rf"on ${q}{s}$ produced. ${r}{s}$ produced meets ${a}{p}$ at ${b}$, "
            rf"${p}{s}$ produced meets ${a}{r}$ at ${c}$, and ${p}{r}$ cuts "
            rf"${q}{s}$ at ${m}$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            ISOSCELES_CYCLIC_TWO_TANGENTS_PARTS,
            isosceles_cyclic_two_tangents,
            v,
            detail,
        ),
        graph_svg=_isosceles_tangents_scene(params),
    )


def _isosceles_tangents_equal(v: _IsoscelesTangentsValues) -> PartText:
    p, q, r, s = v.p, v.q, v.r, v.s
    s2, s3, r3 = _hat(s, "2"), _hat(s, "3"), _hat(r, "3")
    pqr = rf"{p}\hat{{{q}}}{r}"
    return PartText(
        rf"Prove that ${s2} = {s3}$.",
        [
            MemoLine.of(  # S then R, a tick each
                Ticked(rf"{s2} = {pqr}", hand=1),
                Ticked(r"\quad(\text{ext }\angle\text{ of cyclic quad})", hand=1),
            ),
            MemoLine(
                rf"{r3} = {pqr}"
                rf"\quad(\angle\text{{s opp equal sides; }}{p}{q} = {p}{r})",
                hand=1,
            ),
            rf"\therefore {s2} = {r3}",
            MemoLine.of(  # S then R, a tick each
                Ticked(rf"{s3} = {r3}", hand=1),
                Ticked(r"\quad(\angle\text{s in the same segment})", hand=1),
            ),
            rf"\therefore {s2} = {s3}",
        ],
    )


def _isosceles_tangents_cyclic(v: _IsoscelesTangentsValues) -> PartText:
    p, q, r, s, c, m = v.p, v.q, v.r, v.s, v.c, v.m
    r12 = rf"{_hat(r, '1')} + {_hat(r, '2')}"
    s3 = _hat(s, "3")
    pqr = rf"{p}\hat{{{q}}}{r}"
    return PartText(
        rf"Prove that ${s}{m}{r}{c}$ is a cyclic quadrilateral.",
        [
            MemoLine.of(  # S then R, a tick each
                Ticked(rf"{r12} = {pqr}", hand=1),
                Ticked(r"\quad(\text{tan-chord theorem})", hand=1),
            ),
            MemoLine(
                rf"{s3} = {pqr}\quad(\text{{proved in the first part}})",
                hand=1,
            ),
            rf"\therefore {s3} = {r12}",
            MemoLine(
                rf"\therefore {s}{m}{r}{c}\text{{ is a cyclic quad}}\quad"
                r"(\text{converse ext }\angle\text{ of cyclic quad})",
                hand=1,
            ),
        ],
    )


def _isosceles_tangents_tangent(v: _IsoscelesTangentsValues) -> PartText:
    p, r, s, a = v.p, v.r, v.s, v.a
    s2, s3 = _hat(s, "2"), _hat(s, "3")
    p1, p2, r2, a1 = _hat(p, "1"), _hat(p, "2"), _hat(r, "2"), _hat(a, "1")
    return PartText(
        rf"Prove that ${r}{p}$ is a tangent at ${p}$ to the circle through ${p}$, "
        rf"${s}$ and ${a}$.",
        [
            MemoLine.of(  # S then R, a tick each
                Ticked(rf"{s2} = {r2} + {p2}", hand=1),
                Ticked(
                    rf"\quad(\text{{ext }}\angle\text{{ of }}\triangle {p}{s}{r})",
                    hand=1,
                ),
            ),
            MemoLine(
                rf"{s3} = {p1} + {a1}\quad(\text{{ext }}\angle\text{{ of }}\triangle "
                rf"{p}{s}{a})",
                hand=1,
            ),
            rf"{s2} = {s3}\quad(\text{{proved in the first part}})",
            rf"\therefore {r2} + {p2} = {p1} + {a1}",
            MemoLine.of(  # S then R, a tick each
                Ticked(rf"{p1} = {r2}", hand=1),
                Ticked(r"\quad(\text{tan-chord theorem})", hand=1),
            ),
            rf"\therefore {p2} = {a1}",
            MemoLine(
                rf"\therefore {r}{p}\text{{ is a tangent to circle }}{p}{s}{a}"
                rf"\text{{ at }}{p}\quad(\text{{converse tan-chord theorem}})",
                hand=1,
            ),
        ],
    )


ISOSCELES_CYCLIC_TWO_TANGENTS_PARTS = (
    PartSpec("equal", _isosceles_tangents_equal, default_marks=5),
    PartSpec("cyclic", _isosceles_tangents_cyclic, default_marks=4),
    PartSpec("tangent", _isosceles_tangents_tangent, default_marks=6),
)


def _diameter_tangent_scene(params: dict) -> str:
    """The diameter-and-tangent figure: P at the top of the unit circle, F at the
    foot with the horizontal tangent through it, L 2θ round from F, and M where OL
    produced meets the tangent (computed, so M, L and O are collinear on the
    drawing). P̂ carries the given; O's two angles are numbered as the source
    numbers them. Display-only — every answer is baked by the generator."""
    lab, pos, theta = params["labels"], params["pos"], params["theta"]
    pts = {
        role: circle_point(
            role,
            0.0,
            0.0,
            1.0,
            pos[role],
            label=lab[role],
            label_dir=(
                math.cos(math.radians(pos[role])),
                math.sin(math.radians(pos[role])),
            ),
        )
        for role in "PFL"
    }
    lx, ly = pts["L"].x, pts["L"].y
    om = -1.0 / ly  # OM in radii: M = OM·L reaches the tangent y = −1
    # L's radial label would sit on the line, towards M: turn it 60° to P's side
    up = math.radians(pos["L"] - 60.0)
    pts["L"] = circle_point(
        "L",
        0.0,
        0.0,
        1.0,
        pos["L"],
        label=lab["L"],
        label_dir=(math.cos(up), math.sin(up)),
    )
    # O's label goes right, away from both numbered angles (which open left)
    pts["O"] = Point("O", 0.0, 0.0, label=lab["O"], label_dir=(1.0, 0.25))
    pts["M"] = Point("M", om * lx, om * ly, label=lab["M"], label_dir=(-1.0, -0.5))
    # the tangent runs on past F, unlabelled, so it reads as a line at F
    pts["Mf"] = Point("Mf", 0.9, -1.0, dot=False, label="")
    angles = [
        Angle("P", "L", "F", label=f"{theta}°", radius=34),
        Angle("O", "P", "L", label="1", arcs=0, radius=14),
        Angle(
            "O", "L", "F", label="2", arcs=0, radius=_number_radius(pts, "O", "L", "F")
        ),
    ]
    fig = GeometryFigure(
        points=list(pts.values()),
        circles=[EuclidCircle("O", 1.0)],
        segments=[
            Segment("P", "F"),  # the diameter, through O
            Segment("P", "L"),  # the chord
            Segment("M", "O"),  # through L
            Segment("M", "Mf"),  # the tangent at F
        ],
        angles=angles,
        pose=Pose(**params["pose"]),
        width=380,
        height=320,
        pad=36,
    )
    return render_figure(fig)


@dataclass(frozen=True)
class _DiameterTangentValues:
    """The letters and the given angle the stem shares with its parts."""

    o: str
    p: str
    f: str
    lp: str  # L
    m: str
    theta: int
    central: int  # 2θ
    tangent: int  # 90° − 2θ


def _diameter_tangent_values(params: dict) -> _DiameterTangentValues:
    lab = params["labels"]
    return _DiameterTangentValues(
        o=lab["O"],
        p=lab["P"],
        f=lab["F"],
        lp=lab["L"],
        m=lab["M"],
        theta=params["theta"],
        central=params["answer_central"],
        tangent=params["answer_tangent"],
    )


@registers(diameter_tangent_angles)
def template_diameter_tangent_angles(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2025 November P2 9.2: the diameter, the
    tangent at its foot, a line from the tangent through the centre, and the
    angle at the top; the angle at the centre, then the angle on the tangent."""
    v = _diameter_tangent_values(params)
    o, p, f, lp, m = v.o, v.p, v.f, v.lp, v.m
    return ProblemCard(
        instruction=(
            rf"${p}{f}$ is a diameter of the circle with centre ${o}$, and "
            rf"${m}{f}$ is a tangent to the circle at ${f}$. ${m}{o}$ cuts the "
            rf"circle at ${lp}$, and the chord ${p}{lp}$ is drawn. "
            rf"$\hat{{{p}}} = {v.theta}^\circ$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            DIAMETER_TANGENT_ANGLES_PARTS, diameter_tangent_angles, v, detail
        ),
        graph_svg=_diameter_tangent_scene(params),
    )


def _diameter_tangent_angles_central(v: _DiameterTangentValues) -> PartText:
    o, p, lp = v.o, v.p, v.lp
    return PartText(
        rf"Calculate, with a reason, the size of ${_hat(o, '2')}$.",
        [
            MemoLine.of(  # S then R, a tick each
                Ticked(
                    rf"{_hat(o, '2')} = 2\hat{{{p}}} = 2 \times {v.theta}^\circ "
                    rf"= {v.central}^\circ",
                    engine=1,
                ),
                Ticked(
                    r"\quad(\angle\text{ at centre} = 2 \times \angle\text{ at "
                    r"circumference})",
                    engine=1,
                ),
            ),
            rf"\text{{or: }} {o}\hat{{{lp}}}{p} = \hat{{{p}}} = {v.theta}^\circ"
            rf"\ (\angle\text{{s opp equal radii}}),\ "
            rf"{_hat(o, '2')} = {v.theta}^\circ + {v.theta}^\circ = {v.central}^\circ"
            r"\ (\text{ext }\angle\text{ of }\triangle)",
        ],
    )


def _diameter_tangent_angles_tangent(v: _DiameterTangentValues) -> PartText:
    o, p, f, m = v.o, v.p, v.f, v.m
    return PartText(
        rf"Calculate, with reasons, the size of $\hat{{{m}}}$.",
        [
            MemoLine.of(  # S by hand, R by the engine (its value is the next line)
                Ticked(rf"{p}\hat{{{f}}}{m} = 90^\circ", hand=1),
                Ticked(r"\quad(\text{tan} \perp \text{diameter})", engine=1),
            ),
            MemoLine(
                rf"\hat{{{m}}} = 180^\circ - 90^\circ - {v.central}^\circ "
                rf"= {v.tangent}^\circ\quad(\angle\text{{s of }}\triangle {m}{o}{f})",
                engine=1,
            ),
        ],
    )


DIAMETER_TANGENT_ANGLES_PARTS = (
    PartSpec("central", _diameter_tangent_angles_central, default_marks=2),
    PartSpec("tangent", _diameter_tangent_angles_tangent, default_marks=3),
)


def _perpendicular_chord_scene(params: dict) -> str:
    """The cyclic quad PQRS with the chord QT perpendicular to SR at V (computed as
    the two chords' meet, so it is on both), and the chords PT and ST. The angles
    are numbered at P, Q, S, T and V as the source numbers them; Q̂₂ carries the
    given, V̂₁ the right angle. Display-only — the answer is baked by the
    generator."""
    lab, pos, alpha = params["labels"], params["pos"], params["alpha"]
    pts = {
        role: circle_point(
            role,
            0.0,
            0.0,
            1.0,
            pos[role],
            label=lab[role],
            label_dir=(
                math.cos(math.radians(pos[role])),
                math.sin(math.radians(pos[role])),
            ),
        )
        for role in "PQRST"
    }
    q, t, s, r = pts["Q"], pts["T"], pts["S"], pts["R"]
    d = (q.x - t.x) * (s.y - r.y) - (q.y - t.y) * (s.x - r.x)
    k = ((q.x - s.x) * (s.y - r.y) - (q.y - s.y) * (s.x - r.x)) / d
    vx, vy = q.x + k * (t.x - q.x), q.y + k * (t.y - q.y)
    # V's letter sits out in the corner V̂₃ opens towards, past its numeral: on an
    # undotted carrier point a little way along that corner's bisector
    to_r, to_t = _unit(r.x - vx, r.y - vy), _unit(t.x - vx, t.y - vy)
    bis = _unit(to_r[0] + to_t[0], to_r[1] + to_t[1])
    pts["V"] = Point("V", vx, vy, label="")
    pts["Vl"] = Point(
        "Vl",
        vx + 0.12 * bis[0],
        vy + 0.12 * bis[1],
        dot=False,
        label=lab["V"],
        label_dir=bis,
    )
    angles = [
        Angle(v, r1, r2, label=num, arcs=0, radius=_number_radius(pts, v, r1, r2))
        for v, num, r1, r2 in PERPENDICULAR_CHORD_NUMBERED
        if v != "V"
    ]
    angles += [
        Angle("V", r1, r2, label=num, arcs=0, radius=10)
        for v, num, r1, r2 in PERPENDICULAR_CHORD_NUMBERED
        if v == "V"
    ]
    q2 = _number_radius(pts, "Q", "T", "R")
    angles += [
        Angle("V", "Q", "S", right=True),
        # the given sits beyond its numeral
        Angle("Q", "T", "R", label=f"{alpha}°", arcs=0, radius=q2 + 24),
    ]
    fig = GeometryFigure(
        points=[Point("O", 0.0, 0.0, dot=False, label=""), *pts.values()],
        circles=[EuclidCircle("O", 1.0)],
        segments=[
            Segment("P", "Q"),
            Segment("Q", "R"),
            Segment("R", "S"),
            Segment("S", "P"),
            Segment("Q", "T"),
            Segment("P", "T"),
            Segment("S", "T"),
        ],
        angles=angles,
        pose=Pose(**params["pose"]),
        width=400,
        height=340,
        pad=36,
    )
    return render_figure(fig)


@dataclass(frozen=True)
class _PerpendicularChordValues:
    """The letters and the given angle the stem shares with its parts."""

    p: str
    q: str
    r: str
    s: str
    t: str
    v: str
    alpha: int
    angle: int  # QT̂S = 90° − α


def _perpendicular_chord_values(params: dict) -> _PerpendicularChordValues:
    lab = params["labels"]
    return _PerpendicularChordValues(
        *(lab[k] for k in "PQRSTV"),
        alpha=params["alpha"],
        angle=params["answer_angle"],
    )


@registers(cyclic_quad_perpendicular_chord)
def template_cyclic_quad_perpendicular_chord(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2025 November P2 10: a cyclic quad cut at
    right angles by a chord from one vertex; an angle, then two riders."""
    v = _perpendicular_chord_values(params)
    p, q, r, s, t, vv = v.p, v.q, v.r, v.s, v.t, v.v
    return ProblemCard(
        instruction=(
            rf"${p}{q}{r}{s}$ is a cyclic quadrilateral, and the chord ${q}{t}$ "
            rf"meets ${s}{r}$ at right angles at ${vv}$. The chords ${p}{t}$ and "
            rf"${s}{t}$ are drawn. ${_hat(q, '2')} = {v.alpha}^\circ$ and "
            rf"$\hat{{{r}}} = {_hat(s, '1')}$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            CYCLIC_QUAD_PERPENDICULAR_CHORD_PARTS,
            cyclic_quad_perpendicular_chord,
            v,
            detail,
        ),
        graph_svg=_perpendicular_chord_scene(params),
    )


def _cyclic_quad_perpendicular_chord_angle(v: _PerpendicularChordValues) -> PartText:
    q, r, s, t, vv = v.q, v.r, v.s, v.t, v.v
    qts = rf"{q}\hat{{{t}}}{s}"
    return PartText(
        rf"Calculate, with reasons, the size of ${qts}$.",
        [
            MemoLine(
                rf"\hat{{{r}}} = 180^\circ - 90^\circ - {v.alpha}^\circ "
                rf"= {v.angle}^\circ\quad(\angle\text{{s of }}\triangle {q}{vv}{r})",
                hand=1,
            ),
            MemoLine.of(  # S then R, a tick each
                Ticked(rf"{qts} = \hat{{{r}}} = {v.angle}^\circ", engine=1),
                Ticked(r"\quad(\angle\text{s in the same segment})", engine=1),
            ),
            rf"\text{{or: }} {_hat(s, '2')} = {_hat(q, '2')} = {v.alpha}^\circ"
            r"\ (\angle\text{s in the same segment}),\ "
            rf"{qts} = 180^\circ - 90^\circ - {v.alpha}^\circ = {v.angle}^\circ"
            rf"\ (\angle\text{{s of }}\triangle {s}{vv}{t})",
        ],
    )


def _cyclic_quad_perpendicular_chord_parallel(
    v: _PerpendicularChordValues,
) -> PartText:
    p, q, r, s = v.p, v.q, v.r, v.s
    spq = rf"{s}\hat{{{p}}}{q}"
    s1 = _hat(s, "1")
    return PartText(
        rf"Prove that ${p}{q} \parallel {s}{r}$.",
        [
            MemoLine.of(  # S then R, a tick each
                Ticked(
                    rf"{spq} = 180^\circ - \hat{{{r}}} = {180 - v.angle}^\circ", hand=1
                ),
                Ticked(r"\quad(\text{opp }\angle\text{s of cyclic quad})", hand=1),
            ),
            rf"{s1} = \hat{{{r}}} = {v.angle}^\circ\quad(\text{{given}})",
            rf"\therefore {spq} + {s1} = 180^\circ",
            MemoLine(
                rf"\therefore {p}{q} \parallel {s}{r}"
                r"\quad(\text{co-int }\angle\text{s supplementary})",
                hand=1,
            ),
        ],
    )


def _cyclic_quad_perpendicular_chord_diameter(
    v: _PerpendicularChordValues,
) -> PartText:
    p, q, r, s, t = v.p, v.q, v.r, v.s, v.t
    q1, v1 = _hat(q, "1"), _hat(v.v, "1")
    return PartText(
        rf"Prove that ${p}{t}$ is a diameter of the circle.",
        [
            MemoLine(
                rf"{q1} = 180^\circ - {v1} = 90^\circ"
                rf"\quad(\text{{co-int }}\angle\text{{s; }}{p}{q} \parallel {s}{r})",
                hand=1,
            ),
            MemoLine(
                rf"\therefore {p}{t}\text{{ is a diameter}}"
                r"\quad(\text{converse }\angle\text{ in semi-circle})",
                hand=1,
            ),
        ],
    )


CYCLIC_QUAD_PERPENDICULAR_CHORD_PARTS = (
    PartSpec("angle", _cyclic_quad_perpendicular_chord_angle, default_marks=3),
    PartSpec("parallel", _cyclic_quad_perpendicular_chord_parallel, default_marks=3),
    PartSpec("diameter", _cyclic_quad_perpendicular_chord_diameter, default_marks=2),
)


def _parallel_lines_scene(params: dict) -> str:
    """△ABC with BA produced to E, AD ∥ EF (D and F on BC) and G where EF cuts AC,
    at the drawn positions, which hold the printed ratios. Display-only — the
    answers are baked by the generator."""
    lab, pts = params["labels"], params["pts"]

    def unit_to(v: str, w: str) -> tuple[float, float]:
        return _unit(pts[w][0] - pts[v][0], pts[w][1] - pts[v][1])

    def between(v: str, w1: str, w2: str) -> tuple[float, float]:
        a, b = unit_to(v, w1), unit_to(v, w2)
        return (a[0] + b[0], a[1] + b[1])

    cb = unit_to("C", "B")
    out_bc = (cb[1], -cb[0])  # perpendicular to CB, away from A (above, AB)
    if out_bc[1] > 0:
        out_bc = (-out_bc[0], -out_bc[1])
    dirs = {
        "A": (0.0, 1.0),
        "B": (-between("B", "A", "C")[0], -between("B", "A", "C")[1]),
        "C": (-between("C", "A", "B")[0], -between("C", "A", "B")[1]),
        "D": out_bc,
        "E": (-between("E", "B", "F")[0], -between("E", "B", "F")[1]),
        "F": out_bc,
        "G": between("G", "E", "C"),  # the free corner, below EG and left of GC
    }
    points = [
        Point(role, x, y, label=lab[role], label_dir=dirs[role])
        for role, (x, y) in pts.items()
    ]
    fig = GeometryFigure(
        points=points,
        segments=[
            Segment("E", "B"),  # BA produced
            Segment("B", "C"),
            Segment("C", "A"),
            Segment("A", "D", arrows=1),
            Segment("E", "F", arrows=1, mark_pos=0.35),
        ],
        pose=Pose(**params["pose"]),
        width=400,
        height=300,
        pad=30,
    )
    return render_figure(fig)


def _q_tex(q: Fraction) -> str:
    """A fraction in lowest terms, a whole number bare."""
    if q.denominator == 1:
        return str(q.numerator)
    return _frac(str(q.numerator), str(q.denominator))


def _q_times(q: Fraction, sym: str) -> str:
    """q times a letter, with no coefficient when q is 1."""
    return sym if q == 1 else _q_tex(q) + sym


@dataclass(frozen=True)
class _ParallelLinesValues:
    """The letters and ratios the stem shares with its parts."""

    a: str
    b: str
    c: str
    d: str
    e: str
    f: str
    g: str
    m: int  # CG : GA = m : n
    n: int
    p: int  # CF : FB = p : q
    q: int


def _parallel_lines_values(params: dict) -> _ParallelLinesValues:
    lab = params["labels"]
    return _ParallelLinesValues(
        *(lab[k] for k in "ABCDEFG"),
        m=params["m"],
        n=params["n"],
        p=params["p"],
        q=params["q"],
    )


@registers(parallel_lines_ratio_area)
def template_parallel_lines_ratio_area(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2025 November P2 11.1: a triangle with one
    side produced and two parallel lines across it; two ratios by the
    proportionality theorem, then a ratio of areas."""
    v = _parallel_lines_values(params)
    a, b, c, d, e, f, g = v.a, v.b, v.c, v.d, v.e, v.f, v.g
    return ProblemCard(
        instruction=(
            rf"In $\triangle {a}{b}{c}$, ${e}$ lies on ${b}{a}$ produced, and ${d}$ "
            rf"and ${f}$ lie on ${b}{c}$ with ${a}{d} \parallel {e}{f}$. ${e}{f}$ "
            rf"cuts ${a}{c}$ at ${g}$. "
            rf"${_frac(c + f, f + b)} = {_frac(str(v.p), str(v.q))}$ and "
            rf"${_frac(c + g, g + a)} = {_frac(str(v.m), str(v.n))}$."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            PARALLEL_LINES_RATIO_AREA_PARTS, parallel_lines_ratio_area, v, detail
        ),
        graph_svg=_parallel_lines_scene(params),
    )


def _parallel_lines_ratio_area_ratio(v: _ParallelLinesValues) -> PartText:
    a, c, d, e, f, g = v.a, v.c, v.d, v.e, v.f, v.g
    return PartText(
        rf"Calculate, with reasons, the value of ${_frac(f + d, c + f)}$.",
        [
            MemoLine(
                rf"{_frac(f + d, c + f)} = {_frac(g + a, c + g)}\quad"
                rf"(\text{{prop theorem; }}{a}{d} \parallel {e}{f})",
                engine=1,
            ),
            MemoLine(
                rf"= {_q_tex(Fraction(v.n, v.m))}",
                engine=1,
            ),
        ],
    )


def _parallel_lines_ratio_area_produced(v: _ParallelLinesValues) -> PartText:
    a, b, c, d, e, f = v.a, v.b, v.c, v.d, v.e, v.f
    fd = Fraction(v.n * v.p, v.m)
    bd = v.q - fd
    cf_x, fb_x = _q_times(Fraction(v.p), "x"), _q_times(Fraction(v.q), "x")
    fd_x, bd_x = _q_times(fd, "x"), _q_times(bd, "x")
    return PartText(
        rf"Calculate, with reasons, the value of ${_frac(b + a, e + a)}$.",
        [
            rf"{c}{f} = {cf_x},\ {f}{b} = {fb_x}",
            MemoLine(
                rf"{f}{d} = {_q_tex(Fraction(v.n, v.m))}\,{c}{f}"
                rf" = {fd_x}\quad(\text{{from the previous part}})",
                hand=1,
            ),
            rf"{b}{d} = {f}{b} - {f}{d} = {fb_x} - {fd_x} = {bd_x}",
            MemoLine(
                rf"{_frac(b + a, e + a)} = {_frac(b + d, d + f)}\quad"
                rf"(\text{{prop theorem; }}{a}{d} \parallel {e}{f})",
                engine=1,
            ),
            MemoLine.of(  # the substitution by hand, the answer by the engine
                Ticked(rf"= {_frac(bd_x, fd_x)}", hand=1),
                Ticked(rf" = {_q_tex(bd / fd)}", engine=1),
            ),
        ],
    )


def _parallel_lines_ratio_area_area(v: _ParallelLinesValues) -> PartText:
    a, c, d, f, g = v.a, v.c, v.d, v.f, v.g
    k = v.m + v.n
    sin_c = rf"\sin\hat{{{c}}}"
    mk, mt = _q_times(Fraction(v.m), "k"), _q_times(Fraction(v.m), "t")
    small = rf"\tfrac{{1}}{{2}}({mk})({mt}){sin_c}"
    big = rf"\tfrac{{1}}{{2}}({k}k)({k}t){sin_c}"
    tri, quad = rf"\triangle {g}{c}{f}", f"{g}{f}{d}{a}"
    asked = _frac(rf"\text{{Area of }}{tri}", rf"\text{{Area of }}{quad}")
    ratio = _frac(rf"\text{{Area }}{tri}", rf"\text{{Area }}{quad}")
    return PartText(
        rf"Calculate the value of ${asked}$.",
        [
            rf"{c}{g} = {mk},\ {c}{a} = {k}k\ \text{{(given) and }}{c}{f} = "
            rf"{mt},\ {c}{d} = {k}t\ \text{{(from the first part)}}",
            MemoLine(
                rf"\text{{Area }}{quad} = \text{{Area }}\triangle {a}{c}{d}"
                rf" - \text{{Area }}{tri}",
                hand=1,
            ),
            MemoLine(
                rf"{ratio} = {_frac(small, big + ' - ' + small)}",
                hand=2,
            ),
            MemoLine(
                rf"= {_frac(str(v.m * v.m), f'{k * k} - {v.m * v.m}')}"
                rf" = {_q_tex(Fraction(v.m * v.m, k * k - v.m * v.m))}",
                engine=1,
            ),
        ],
    )


PARALLEL_LINES_RATIO_AREA_PARTS = (
    PartSpec("ratio", _parallel_lines_ratio_area_ratio, default_marks=2),
    PartSpec("produced", _parallel_lines_ratio_area_produced, default_marks=4),
    PartSpec("area", _parallel_lines_ratio_area_area, default_marks=4),
)


def _tangent_proportion_scene(params: dict) -> str:
    """The circle through W, V, Z, R and S; RW produced and ZV produced to P, RZ
    produced to Q, PQ and WE (each with the parallel arrow), the tangent QS, and
    RS and ZS. The angles are numbered as the source numbers them."""
    lab, at = params["labels"], params["pts"]

    def u(frm: str, to: str) -> tuple[float, float]:
        (x1, y1), (x2, y2) = at[frm], at[to]
        return _unit(x2 - x1, y2 - y1)

    def away(role: str, *rays: str) -> tuple[float, float]:
        sx = sum(u(role, r)[0] for r in rays)
        sy = sum(u(role, r)[1] for r in rays)
        return (-sx, -sy)

    def between(role: str, r1: str, r2: str) -> tuple[float, float]:
        (ax, ay), (bx, by) = u(role, r1), u(role, r2)
        return (ax + bx, ay + by)

    # W sits on the straight line PR: its letter goes off the side V is not on
    (px, py), (rx, ry) = at["P"], at["R"]
    nx, ny = -(ry - py), rx - px
    (wx, wy), (vx, vy) = at["W"], at["V"]
    if nx * (vx - wx) + ny * (vy - wy) > 0:
        nx, ny = -nx, -ny
    dirs = {
        "P": away("P", "Q", "V", "W"),
        "Q": away("Q", "P", "Z", "S"),
        "R": away("R", "W", "Z", "S"),
        "S": away("S", "Q", "Z", "R"),
        "W": (nx, ny),
        "V": between("V", "P", "E"),
        "Z": between("Z", "V", "Q"),
        "E": (-u("E", "V")[0], -u("E", "V")[1]),  # on WE produced, not drawn
    }
    pts = {
        role: Point(role, x, y, label=lab[role], label_dir=dirs[role])
        for role, (x, y) in at.items()
    }
    angles = [
        Angle(v, r1, r2, label=num, arcs=0, radius=_number_radius(pts, v, r1, r2))
        for v, num, r1, r2 in TANGENT_PROPORTION_NUMBERED
    ]
    fig = GeometryFigure(
        points=[Point("O", 0.0, 0.0, dot=False, label=""), *pts.values()],
        circles=[EuclidCircle("O", 1.0)],
        segments=[
            Segment("P", "R"),  # RW produced
            Segment("P", "Z"),  # ZV produced
            Segment("Q", "R"),  # RZ produced, through E
            Segment("P", "Q", arrows=1),
            Segment("W", "E", arrows=1, mark_pos=0.8),  # WV produced
            Segment("Q", "S"),
            Segment("R", "S"),
            Segment("Z", "S"),
        ],
        angles=angles,
        pose=Pose(**params["pose"]),
        width=440,
        height=360,
        pad=36,
    )
    return render_figure(fig)


@dataclass(frozen=True)
class _TangentProportionValues:
    """The letters the stem shares with its parts."""

    w: str
    v: str
    z: str
    r: str
    p: str
    q: str
    e: str
    s: str


def _tangent_proportion_values(params: dict) -> _TangentProportionValues:
    lab = params["labels"]
    return _TangentProportionValues(*(lab[k] for k in TANGENT_PROPORTION_ROLES))


@registers(cyclic_quad_tangent_proportion)
def template_cyclic_quad_tangent_proportion(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound (shared-stem) card for 2025 November P2 11.2: a cyclic quad, two
    of its sides produced to meet, a parallel and a tangent; five riders on
    proportion and similar triangles."""
    v = _tangent_proportion_values(params)
    w, vv, z, r, p, q, e, s = v.w, v.v, v.z, v.r, v.p, v.q, v.e, v.s
    return ProblemCard(
        instruction=(
            rf"${w}{vv}{z}{r}$ is a cyclic quadrilateral. ${r}{w}$ and ${z}{vv}$ "
            rf"are produced to meet at ${p}$, and ${q}$ is the point on ${r}{z}$ "
            rf"produced with ${p}{q} \parallel {w}{vv}$. ${w}{vv}$ produced meets "
            rf"${z}{q}$ at ${e}$, and ${q}{s}$ is a tangent to the circle at "
            rf"${s}$. ${r}{s}$ and ${z}{s}$ are joined."
        ),
        display_math="",
        worked_steps=[],
        subparts=compose_parts(
            CYCLIC_QUAD_TANGENT_PROPORTION_PARTS,
            cyclic_quad_tangent_proportion,
            v,
            detail,
        ),
        graph_svg=_tangent_proportion_scene(params),
    )


def _dot(*segs: str) -> str:
    return r" \cdot ".join(segs)


def _tangent_proportion_length(v: _TangentProportionValues) -> PartText:
    w, p, q, r, e = v.w, v.p, v.q, v.r, v.e
    claim = _frac(_dot(p + w, q + r), q + e)
    return PartText(
        rf"Prove that ${p}{r} = {claim}$.",
        [
            MemoLine.of(  # S then R, a tick each
                Ticked(rf"{_frac(p + r, p + w)} = {_frac(q + r, q + e)}", hand=1),
                Ticked(
                    rf"\quad(\text{{prop theorem; }}{w}{e} \parallel {p}{q})", hand=1
                ),
            ),
            rf"\therefore {p}{r} = {claim}",
        ],
    )


def _tangent_proportion_square(v: _TangentProportionValues) -> PartText:
    z, r, p, q = v.z, v.r, v.p, v.q
    return PartText(
        rf"Given that $\triangle {p}{q}{z}\ |||\ \triangle {r}{q}{p}$, prove that "
        rf"${p}{q}^2 = {_dot(r + q, q + z)}$.",
        [
            MemoLine(
                rf"{_frac(p + q, r + q)} = {_frac(q + z, q + p)}\quad"
                rf"(|||\ \triangle\text{{s}})",
                hand=1,
            ),
            rf"\therefore {p}{q}^2 = {_dot(r + q, q + z)}",
        ],
    )


def _tangent_proportion_similar(v: _TangentProportionValues) -> PartText:
    z, r, q, s = v.z, v.r, v.q, v.s
    q2, s1, r2, z1 = _hat(q, "2"), _hat(s, "1"), _hat(r, "2"), _hat(z, "1")
    qsr = rf"{q}\hat{{{s}}}{r}"
    return PartText(
        rf"Prove that $\triangle {q}{s}{z}\ |||\ \triangle {q}{r}{s}$.",
        [
            rf"\text{{In }}\triangle {q}{s}{z}\text{{ and }}\triangle {q}{r}{s}:",
            MemoLine(
                rf"{q2} = {q2}\quad(\text{{common}})",
                hand=1,
            ),
            MemoLine(
                rf"{s1} = {r2}\quad(\text{{tan-chord theorem}})",
                hand=1,
            ),
            rf"{z1} = {qsr}\quad(\text{{sum of }}\angle\text{{s in }}\triangle)",
            MemoLine(
                rf"\therefore \triangle {q}{s}{z}\ |||\ \triangle {q}{r}{s}"
                r"\quad(\angle\angle\angle)",
                hand=1,
            ),
        ],
    )


def _tangent_proportion_equal(v: _TangentProportionValues) -> PartText:
    z, r, p, q, s = v.z, v.r, v.p, v.q, v.s
    return PartText(
        rf"Prove that ${p}{q} = {q}{s}$.",
        [
            MemoLine(
                rf"{_frac(q + s, q + r)} = {_frac(q + z, q + s)}\quad"
                rf"(|||\ \triangle\text{{s}})",
                hand=1,
            ),
            MemoLine(
                rf"\therefore {q}{s}^2 = {_dot(q + r, q + z)}",
                hand=1,
            ),
            MemoLine(
                rf"{p}{q}^2 = {_dot(r + q, q + z)}\quad(\text{{the second part}})",
                hand=1,
            ),
            rf"\therefore {p}{q}^2 = {q}{s}^2",
            rf"\therefore {p}{q} = {q}{s}",
        ],
    )


def _tangent_proportion_combined(v: _TangentProportionValues) -> PartText:
    w, z, r, p, q, e = v.w, v.z, v.r, v.p, v.q, v.e
    root = rf"\sqrt{{{_dot(q + r, q + z)}}}"
    return PartText(
        rf"Prove that ${p}{w} = {_frac(_dot(q + e, p + z), root)}$.",
        [
            rf"{_frac(p + q, r + q)} = {_frac(p + z, r + p)}\quad"
            rf"(\triangle {p}{q}{z}\ |||\ \triangle {r}{q}{p})",
            MemoLine(
                rf"\therefore {p}{r} = {_frac(_dot(q + r, p + z), p + q)}",
                hand=1,
            ),
            rf"{p}{r} = {_frac(_dot(p + w, q + r), q + e)}\quad"
            rf"(\text{{the first part}})",
            MemoLine(
                rf"\therefore {_frac(_dot(p + w, q + r), q + e)} = "
                rf"{_frac(_dot(q + r, p + z), p + q)}",
                hand=1,
            ),
            MemoLine(
                rf"\therefore {p}{w} = {_frac(_dot(q + e, p + z), p + q)}",
                hand=1,
            ),
            MemoLine(
                rf"{p}{q} = {root}\quad(\text{{the second part}})",
                hand=1,
            ),
            rf"\therefore {p}{w} = {_frac(_dot(q + e, p + z), root)}",
        ],
    )


CYCLIC_QUAD_TANGENT_PROPORTION_PARTS = (
    PartSpec("length", _tangent_proportion_length, default_marks=2),
    PartSpec("square", _tangent_proportion_square, default_marks=1),
    PartSpec("similar", _tangent_proportion_similar, default_marks=3),
    PartSpec("equal", _tangent_proportion_equal, default_marks=3),
    PartSpec("combined", _tangent_proportion_combined, default_marks=4),
)


@registers(triangle_construct_sss)
def template_triangle_construct_sss(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0580 2025 Specimen P4 2: the side PQ printed to
    true size; construct triangle PQR from QR and PR (see
    ``content/problems/triangle_construct_sss.py``). Wholly hand-marked; the memo
    draws the construction to mark against."""
    pq, qr, pr = params["pq"], params["qr"], params["pr"]
    full = [
        rf"\text{{an arc of radius {qr} cm centred on }} Q",
        rf"\text{{an arc of radius {pr} cm centred on }} P",
        MemoLine(
            r"R \text{ where the arcs cross; } QR \text{ and } PR"
            r"\text{ ruled, arcs shown}",
            hand=2,
        ),
        r"\text{one mark of the two instead for the triangle without arcs}",
    ]
    return ProblemCard(
        instruction=(
            f"The line $PQ$, {pq}\u00a0cm long, is one side of triangle $PQR$, in "
            f"which $QR = {qr}$\u00a0cm and $PR = {pr}$\u00a0cm. Using a ruler and "
            "compasses only, "
            "construct triangle $PQR$. Leave your construction arcs."
        ),
        display_math="",
        worked_steps=full if detail == "full" else full[2:3],
        graph_svg=triangle_construct_svg(params),
        memo_svg=triangle_construct_svg(params, constructed=True),
    )


_TCS_MARGIN = 15.0  # mm round the drawing space, for the labels


def _tcs_frame() -> tuple[float, float, float, float]:
    """P's place and the drawing's size, in mm: fixed over every draw, so the
    space left for the construction says nothing about where R goes."""
    right, above, below = extent()
    px, py = _TCS_MARGIN, _TCS_MARGIN + 10 * above
    return px, py, px + 10 * right + _TCS_MARGIN, py + 10 * below + _TCS_MARGIN


def _tcs_arc(cx: float, cy: float, r: float, through: tuple[float, float]) -> str:
    """A short arc of radius r (mm) centred on (cx, cy), 12° either side of the
    point it passes through."""
    mid = math.atan2(through[1] - cy, through[0] - cx)
    a, b = mid - math.radians(12), mid + math.radians(12)
    x1, y1 = cx + r * math.cos(a), cy + r * math.sin(a)
    x2, y2 = cx + r * math.cos(b), cy + r * math.sin(b)
    return (
        f'<path d="M{x1:.2f},{y1:.2f} A{r:.2f},{r:.2f} 0 0 1 {x2:.2f},{y2:.2f}" '
        'fill="none" stroke="#000" stroke-width="0.25"/>'
    )


def triangle_construct_svg(p: dict, *, constructed: bool = False) -> str:
    """PQ upright to true size (the SVG's units are millimetres), in a drawing
    space fixed for every draw; ``constructed`` adds the arcs, R and the two
    sides, for the memo."""
    px, py, width, height = _tcs_frame()
    qx, qy = px, py + 10 * p["pq"]
    body = [
        f'<line x1="{px:.2f}" y1="{py:.2f}" x2="{qx:.2f}" y2="{qy:.2f}" '
        'stroke="#000" stroke-width="0.35"/>',
        f'<text x="{px - 5:.2f}" y="{py + 1.3:.2f}" font-size="4" '
        'font-style="italic">P</text>',
        f'<text x="{qx - 5:.2f}" y="{qy + 1.3:.2f}" font-size="4" '
        'font-style="italic">Q</text>',
    ]
    if constructed:
        ax, ay = apex(p["pq"], p["qr"], p["pr"])
        rx, ry = px + 10 * ax, py + 10 * ay
        body += [
            _tcs_arc(qx, qy, 10 * p["qr"], (rx, ry)),
            _tcs_arc(px, py, 10 * p["pr"], (rx, ry)),
            f'<line x1="{px:.2f}" y1="{py:.2f}" x2="{rx:.2f}" y2="{ry:.2f}" '
            'stroke="#000" stroke-width="0.35"/>',
            f'<line x1="{qx:.2f}" y1="{qy:.2f}" x2="{rx:.2f}" y2="{ry:.2f}" '
            'stroke="#000" stroke-width="0.35"/>',
            f'<text x="{rx + 6:.2f}" y="{ry + 1.3:.2f}" font-size="4" '
            'font-style="italic">R</text>',
        ]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.1f}mm" '
        f'height="{height:.1f}mm" viewBox="0 0 {width:.1f} {height:.1f}" '
        f'font-family="serif">{"".join(body)}</svg>'
    )
