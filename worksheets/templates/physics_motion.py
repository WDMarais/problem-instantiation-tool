"""
One speed-time graph with two parts under it, for Cambridge IGCSE Physics 0625
Paper 4: the motion each section shows, picked (``worksheets.items.Taps``), and a
distance from the area under the graph.
"""

from __future__ import annotations

from content.problems.speed_time_journey import ASKED, speed_time_journey
from content.problems.speed_time_motion_tap import LETTERS
from render.cartesian import CartesianScene, Polyline, render_scene
from render.cartesian import Point as ScenePoint
from worksheets.cards import MemoLine, ProblemCard
from worksheets.conventions import NSC, Conventions
from worksheets.items import Taps
from worksheets.registration import registers
from worksheets.templates._compound import PartSpec, PartText, bind_conv, compose_parts
from worksheets.templates.physics import _phys_answer
from worksheets.templates.physics_recall import speed_time_points


def speed_time_journey_svg(segments: list[dict]) -> str:
    """The journey, lettered A to E: A a third of the way up the straight rise, B at
    its end with a dashed line to each axis, then the other sections' ends. Only
    B's time and speed are numbered, as in the source."""
    t, v = segments[0]["t1"], segments[0]["v1"]
    end, top = float(segments[-1]["t1"]), float(segments[1]["v1"])
    marked = [(t / 3, v / 3), (t, v)] + [
        (float(s["t1"]), float(s["v1"])) for s in segments[1:]
    ]
    return render_scene(
        CartesianScene(
            x_min=0,
            x_max=end * 1.3,  # room for E's label beside the axis title
            y_min=0,
            y_max=top * 1.25,
            items=(
                Polyline(
                    tuple((float(x), float(y)) for x, y in speed_time_points(segments))
                ),
                *(
                    ScenePoint(x, y, label=letter, droplines=letter == "B")
                    for (x, y), letter in zip(marked, LETTERS)
                ),
            ),
            x_ticks=(0, t),
            y_ticks=(0, v),
            x_label="time / s",
            y_label="speed / (m/s)",
        ),
        width=400,
        height=250,
    )


def _motion(p: dict, *, conv: Conventions) -> PartText:
    taps = Taps.of(
        p,
        speed_time_journey.verifier_spec,
        leads=[f"{LETTERS[i]} to {LETTERS[i + 1]}:" for i in ASKED],
        part="motion",
    )
    return PartText(
        f"Describe the motion of the {p['vehicle']} between each pair of points.",
        taps.memo_lines(),
        response=taps,
    )


def _distance(p: dict, *, conv: Conventions) -> PartText:
    t, v = p["t"], p["v"]
    return PartText(
        f"Calculate the distance travelled between time = 0 and time = {t} s.",
        [
            r"\text{distance} = \text{area under the graph}",
            MemoLine(rf"= \tfrac{{1}}{{2}} \times {t} \times {v}", engine=1),
            MemoLine("= " + _phys_answer(p["distance"], 2, conv, "m"), engine=1),
        ],
    )


SPEED_TIME_JOURNEY_PARTS = (
    PartSpec("motion", _motion, default_marks=3),
    PartSpec("distance", _distance, default_marks=2),
)


@registers(speed_time_journey)
def template_speed_time_journey(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """The card for Cambridge 0625 2026 May/June P42 1(a): one graph, the motion in
    three of its sections, then the distance under its first part
    (``content/problems/speed_time_journey.py``)."""
    return ProblemCard(
        instruction=(
            f"The graph shows how the speed of a {params['vehicle']} changes during "
            "a journey."
        ),
        display_math="",
        worked_steps=[],
        graph_svg=speed_time_journey_svg(params["segments"]),
        subparts=compose_parts(
            bind_conv(SPEED_TIME_JOURNEY_PARTS, conv),
            speed_time_journey,
            params,
            detail,
        ),
    )
