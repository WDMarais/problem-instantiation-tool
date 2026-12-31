"""
The function-kind template: a graph, and three taps about what it is.
"""

from __future__ import annotations

import math

from content.problems.function_kind import function_kind
from render.cartesian import (
    _REFERENCE_COLOR,
    CartesianScene,
    ConstantLine,
    Point,
    Polyline,
    render_scene,
)
from worksheets.cards import MemoLine, ProblemCard
from worksheets.conventions import NSC, Conventions
from worksheets.items import Taps
from worksheets.registration import registers

EDGE = 6.0
_CURVE = "#2563EB"

# each shape about the origin, the right way up and round: (from, to, t → (x; y)) runs
_RUNS = {
    "line": [(-20, 20, lambda t: (t, t))],
    "half_parabola": [(0, 5, lambda t: (t, t * t / 2))],
    "exponential": [(-12, 4, lambda t: (t, 2**t))],
    "logarithm": [(-12, 4, lambda t: (2**t, t))],
    # t is x on a log scale, so that the bend is as well drawn as the ends
    "hyperbola": [
        (-3, 3, lambda t: (2 * math.exp(t), 2 * math.exp(-t))),
        (-3, 3, lambda t: (-2 * math.exp(t), -2 * math.exp(-t))),
    ],
    "cubic_no_turn": [(-6, 6, lambda t: (t, t**3 / 8 + t / 2))],
    "parabola": [(-5, 5, lambda t: (t, t * t / 2))],
    "cubic_turns": [(-6, 6, lambda t: (t, t**3 / 6 - 2 * t))],
    "horizontal": [(-20, 20, lambda t: (t, 0.0))],
    "vertical": [(-20, 20, lambda t: (0.0, t))],
    "sideways_parabola": [(-5, 5, lambda t: (t * t / 2, t))],
    "circle": [(0, 2 * math.pi, lambda t: (3 * math.cos(t), 3 * math.sin(t)))],
}
_SAMPLES = 160


def runs_of(p: dict) -> list[list[tuple[float, float]]]:
    """The graph as drawn: each unbroken run as points, inside the figure or just past
    its edge."""
    h, k, up, right = p["h"], p["k"], p["up"], p["right"]
    runs = []
    for lo, hi, at in _RUNS[p["shape"]]:
        points = [at(lo + (hi - lo) * i / _SAMPLES) for i in range(_SAMPLES + 1)]
        runs.append([(h + right * x, k + up * y) for x, y in points])
    return runs


def function_kind_svg(p: dict) -> str:
    """The graph on axes with no numbers, an asymptote dashed, and a dot where a graph
    starts."""
    shape, h, k = p["shape"], float(p["h"]), float(p["k"])
    items: list = []
    if shape in ("hyperbola", "logarithm"):
        items.append(ConstantLine("v", h, color=_REFERENCE_COLOR))
    if shape in ("hyperbola", "exponential"):
        items.append(ConstantLine("h", k, color=_REFERENCE_COLOR))
    items += [Polyline(points=tuple(run), color=_CURVE) for run in runs_of(p)]
    if shape == "half_parabola":
        items.append(Point(h, k, color=_CURVE))
    scene = CartesianScene(
        x_min=-EDGE,
        x_max=EDGE,
        y_min=-EDGE,
        y_max=EDGE,
        items=tuple(items),
        equal_aspect=True,
    )
    return render_scene(scene, width=270, height=260)


def _reasons(p: dict) -> tuple[str, str, str]:
    """Why each answer is what it is, from the graph."""
    one_x, shape = p["horizontal"] == "once", p["shape"]
    across = (
        "no horizontal line meets it more than once"
        if one_x
        else "a horizontal line can meet it more than once"
    )
    kind = (
        f"No vertical line meets the graph more than once, and {across}."
        if p["vertical"] == "once"
        else "A vertical line can meet the graph more than once: one $x$ has more than "
        "one $y$."
    )
    inverse = (
        "The inverse swaps $x$ and $y$, so its vertical lines are this graph's "
        f"horizontal ones, and {across}."
    )
    if shape in ("horizontal", "vertical"):
        way = {
            "horizontal": "$y$ stays the same.",
            "vertical": "$x$ stays the same.",
        }[shape]
    elif p["way"] == "neither":
        way = "From left to right it goes up in one part and down in another."
    else:
        turn = "up" if p["way"] == "increasing" else "down"
        where = "each branch goes" if shape == "hyperbola" else "it goes"
        way = f"From left to right {where} {turn} all the way."
    return kind, inverse, way


@registers(function_kind)
def template_function_kind(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Three taps about a drawn graph. The memo gives each answer, a mark each, and the
    line test or the direction that decides it."""
    way = "As $x$ increases, $y$ is:"
    if params["shape"] == "hyperbola":
        way = "On each branch, as $x$ increases, $y$ is:"
    taps = Taps.of(
        params,
        function_kind.verifier_spec,
        leads=["The graph shows:", "Its inverse is:", way],
    )
    lines = []
    for answer, reason in zip(taps.memo_lines(), _reasons(params), strict=True):
        lines.append(answer)
        if detail == "full":
            lines.append(MemoLine(reason, prose=True))
    return ProblemCard(
        instruction=(
            "A graph is drawn below. Where it reaches the edge of the figure, it "
            "carries on in the same way."
        ),
        display_math="",
        worked_steps=lines,
        graph_svg=function_kind_svg(params),
        response=taps,
    )
