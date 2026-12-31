"""
``speed_time_journey`` (Cambridge 0625 2026 May/June P42 1(a), 5 marks): one
speed-time graph of a journey, with points A to E, and two parts about it:

    motion    the motion between A and B, C and D, D and E   a mark each
    distance  the distance from time 0 to t                  ½ × t × v

**The graph**, the source's: a straight rise from rest, A on it and B at its end,
(t s, v m/s), the only numbers printed; a curve easing up to C; a level stretch to
D; and a slowing to rest at E.

**The draw.** t, v and the vehicle as ``vt_graph_distance``; how long the later
sections last and how high the top is, as the road journeys of
``speed_time_distance``; and how the last section bends: the source's
(steepening), straight, or flattening. So A to B is always a constant acceleration
and C to D a constant speed, as in the source, and D to E is one of three. The
families that vary the rest are ``speed_time_motion_tap`` (any journey) and
``speed_time_distance``. Nothing is rejected.

**Marks.** motion: picked from four motions a row, as ``speed_time_motion_tap``.
distance: ``rounded_equality`` to 2 sf (the source's 126 m is marked 130), the area
or its substitution (C1) and the answer (A2) as one step.
"""

from __future__ import annotations

import random

import sympy

from content.problems.speed_time_distance import SHAPES
from content.problems.speed_time_motion_tap import motion_of, options_for
from content.problems.vt_graph_distance import ROAD, VEHICLES, answers, draw_shape
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

ASKED = (0, 2, 3)  # the sections asked about: A to B, C to D, D to E
STOP_SHAPES = ("steepening", "straight", "flattening")


def segments_of(t: int, v: int, shape: dict, stop_shape: str) -> list[dict]:
    """The journey's four sections, as ``speed_time_motion_tap`` has them, from
    the percentages of t and v in ``shape`` (``draw_shape``)."""

    def of(percent: int, whole: int) -> sympy.Rational:
        return sympy.Rational(percent * whole, 100)

    top = of(shape["top"], v)
    ends = [
        (t, v, "straight"),
        (of(shape["rise"], t), top, "flattening"),
        (of(shape["hold"], t), top, "straight"),
        (of(shape["stop"], t), 0, stop_shape),
    ]
    segments, t0, v0 = [], 0, 0
    for lasts, v1, bend in ends:
        segments.append({"t0": t0, "t1": t0 + lasts, "v0": v0, "v1": v1, "shape": bend})
        t0, v0 = t0 + lasts, v1
    return segments


def _gen(rng: random.Random) -> dict:
    given = ROAD.draw(rng)
    t, v = given["t"], given["v"]
    vehicle = rng.choice(VEHICLES)
    shape = draw_shape(SHAPES["road"], rng)
    segments = segments_of(t, v, shape, rng.choice(STOP_SHAPES))
    motions = [motion_of(segments[i]) for i in ASKED]
    return {
        "vehicle": vehicle,
        "t": t,
        "v": v,
        "segments": segments,
        "blanks": [{"options": options_for(m), "accepted": [m]} for m in motions],
    } | answers(t, v)


speed_time_journey = Problem(
    id="speed_time_journey",
    type_id="speed_time_journey",
    name="A speed-time graph: describe the motion, then find a distance",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "choices",
            "marks_possible": 3,
            "param_key": "blanks",
            "part": "motion",
        },
        {
            "kind": "rounded_equality",
            "accept": "rounds_to",
            "marks_possible": 2,
            "param_key": "distance",
            "sf": 2,
            "part": "distance",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0625 2026 May/June P42", question="1(a)", marks=5
    ),
)
