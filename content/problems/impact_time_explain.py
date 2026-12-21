"""
``impact_time_explain`` (0625 2026 May/June P42 4(b)(ii)): something that makes a
moving body take longer to stop (bent knees, an airbag, a crumple zone) lowers
the force on it; the student explains how, in terms of force, momentum and time.

Three points, a mark each, in the source's shape: the stop takes longer; the
change of momentum is the same either way; so the force, the change of momentum
divided by the time, is smaller. The last counts only with the second (the
source's A1 rests on its M1): a smaller force follows from a longer time only
because the change of momentum is fixed. The points are ours, written from the
0625 syllabus (2026-2028) 1.6 supplement 2 and 4.

The draw is the setting, anchored on the source's landing with bent knees.
Every setting is well posed.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# (key): what happens, the thing that cushions it, what stops, and where the
# force lands
SETTINGS = {
    "knees": (
        "A student jumps down from a wall and lands with bent knees",
        "bending the knees",
        "the student",
        "on the student's legs",
    ),
    "airbag": (
        "In a crash, a driver's head hits an inflated airbag",
        "the airbag",
        "the driver's head",
        "on the driver's head",
    ),
    "crumple": (
        "In a crash, the front of a car crumples as it hits a wall",
        "the crumple zone",
        "the car and the people in it",
        "on the people in the car",
    ),
    "catch": (
        "A fielder catches a fast cricket ball, drawing the hands back as it "
        "lands in them",
        "drawing the hands back",
        "the ball",
        "on the fielder's hands",
    ),
    "mat": (
        "A gymnast lands on a thick, soft mat",
        "the soft mat",
        "the gymnast",
        "on the gymnast",
    ),
    "helmet": (
        "A cyclist falls and their helmet hits the road",
        "the foam lining of the helmet",
        "the cyclist's head",
        "on the cyclist's head",
    ),
}


def points_for(cushion: str, stopper: str, on: str) -> list[dict]:
    """The three marking points, a mark each; the third counts only with the
    second."""
    return [
        {
            "points": [
                f"{cushion[0].upper()}{cushion[1:]} makes {stopper} take longer to "
                "stop: the time of the impact is longer."
            ],
            "cap": 1,
        },
        {
            "points": [
                f"The change of momentum of {stopper} is the same either way, from "
                "the same speed to rest."
            ],
            "cap": 1,
        },
        {
            "points": [
                {
                    "text": "Force is the change of momentum divided by the time, so "
                    f"the force {on} is smaller.",
                    "needs": 1,
                }
            ],
            "cap": 1,
        },
    ]


def _gen(rng: random.Random) -> dict:
    key = rng.choice(sorted(SETTINGS))
    _, cushion, stopper, on = SETTINGS[key]
    return {"setting": key, "points": points_for(cushion, stopper, on)}


impact_time_explain = Problem(
    id="impact_time_explain",
    type_id="impact_time_explain",
    name="Explain how a longer impact time lowers the force",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "points", "marks_possible": 3},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="4(b)(ii)", marks=3
    ),
)
