"""
``speed_time_motion_tap`` (0625 2026 May/June P42 1(a)(i)): a speed-time graph
of a journey through points A to E; for three of its four sections, pick the
motion the graph shows.

The method is reading the graph's shape (the 0625 syllabus (2026-2028) 1.2 core
5 and supplement 10): flat is constant speed (or at rest, on the axis), a
straight slope is constant acceleration or deceleration, and a curve that
steepens or flattens is an acceleration or deceleration that increases or
decreases. A mark a section, as in the source.

The draw is the journey: it starts at rest, and each section's motion is drawn
from those its speed allows (nothing slows from rest), with whole-number speeds
up to 24 m/s and times of 3 to 10 s. A change of speed is at least 4 m/s, so
that a curve's bend shows on the graph. Three of the four sections are asked,
in order. Each row offers four motions: the right one and its near neighbours
(the same direction, constant, increasing or decreasing, and the opposite
direction), in a fixed order, as a key. Every draw is well posed.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

LETTERS = "ABCDE"
VEHICLES = ("car", "cyclist", "train", "bus")
TOP_SPEED = 24  # m/s
MIN_CHANGE = 4  # m/s, for a visible bend
DURATIONS = range(3, 11)  # s

# the motions in the key's order; each changing motion is (direction, shape)
MOTIONS = (
    "at rest",
    "constant speed",
    "constant acceleration",
    "increasing acceleration",
    "decreasing acceleration",
    "constant deceleration",
    "increasing deceleration",
    "decreasing deceleration",
)
_CHANGING = {
    ("up", "straight"): "constant acceleration",
    ("up", "steepening"): "increasing acceleration",
    ("up", "flattening"): "decreasing acceleration",
    ("down", "straight"): "constant deceleration",
    ("down", "steepening"): "increasing deceleration",
    ("down", "flattening"): "decreasing deceleration",
}
_SHAPES = ("straight", "steepening", "flattening")


def motion_of(seg: dict) -> str:
    """The motion a section shows, from its speeds and its shape."""
    if seg["v0"] == seg["v1"]:
        return "at rest" if seg["v0"] == 0 else "constant speed"
    return _CHANGING["up" if seg["v1"] > seg["v0"] else "down", seg["shape"]]


def options_for(motion: str) -> list[str]:
    """The four motions offered for a section showing *motion*, in key order."""
    if motion in ("at rest", "constant speed"):
        near = {
            "at rest",
            "constant speed",
            "constant acceleration",
            "constant deceleration",
        }
    else:
        direction, shape = next(k for k, m in _CHANGING.items() if m == motion)
        other = "down" if direction == "up" else "up"
        near = {_CHANGING[direction, s] for s in _SHAPES} | {_CHANGING[other, shape]}
    return [m for m in MOTIONS if m in near]


def _section(rng: random.Random, v: int) -> tuple[int, str]:
    """The next section's end speed and shape, from speed *v*."""
    kinds = ["flat"]
    if v + MIN_CHANGE <= TOP_SPEED:
        kinds.append("up")
    if v >= MIN_CHANGE:
        kinds.append("down")
    kind = rng.choice(kinds)
    if kind == "flat":
        return v, "straight"
    if kind == "up":
        return rng.randint(v + MIN_CHANGE, TOP_SPEED), rng.choice(_SHAPES)
    return rng.randint(0, v - MIN_CHANGE), rng.choice(_SHAPES)


def _gen(rng: random.Random) -> dict:
    segments, t, v = [], 0, 0
    for _ in range(4):
        # a lettered point marks a change of motion, so neighbours differ
        while True:
            v1, shape = _section(rng, v)
            seg = {"t0": t, "t1": 0, "v0": v, "v1": v1, "shape": shape}
            if not segments or motion_of(seg) != motion_of(segments[-1]):
                break
        t1 = t + rng.choice(DURATIONS)
        seg["t1"] = t1
        segments.append(seg)
        t, v = t1, v1
    asked = sorted(rng.sample(range(4), 3))
    blanks = []
    for i in asked:
        motion = motion_of(segments[i])
        blanks.append({"options": options_for(motion), "accepted": [motion]})
    return {
        "vehicle": rng.choice(VEHICLES),
        "segments": segments,
        "asked": asked,
        "blanks": blanks,
    }


speed_time_motion_tap = Problem(
    id="speed_time_motion_tap",
    type_id="speed_time_motion_tap",
    name="Pick the motion each section of a speed-time graph shows",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "choices", "marks_possible": 3},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="1(a)(i)", marks=3
    ),
)
