"""
``evaporation_rate_explain`` (0625 2026 May/June P42 5(b)): something wet dries
in the air; the student states two changes that would make it dry faster.

Any two of four points earn the two marks (the source's B2, "any two of"): a
higher temperature, a larger surface exposed to the air, more air moving over the
surface, and drier air. The points are ours, written from the 0625 syllabus
(2026-2028) 2.2.3 supplement 7 (temperature, surface area, air movement); the
fourth, humidity, is the same physics (fewer water particles in the air to return
to the liquid) and is kept because a student who names it has the point.

The question asks for the direction of each change ("faster"), a step past the
source's bare factor: naming the factor is the recall, knowing which way it acts
is the understanding.

The draw is the setting: what is drying, and how its surface would be spread out.
Every setting is well posed.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# (key): what is drying, where, and how to give it more surface, as a point
# phrases it
SETTINGS = {
    "washing": (
        "a shirt",
        "hanging on a washing line",
        "hang the shirt open and flat, not folded",
    ),
    "puddle": (
        "a puddle",
        "on a playground",
        "sweep the water out into a thinner, wider layer",
    ),
    "floor": (
        "a mopped floor",
        "in a kitchen",
        "wipe the water out thinly instead of leaving pools",
    ),
    "towel": (
        "a wet towel",
        "on a chair",
        "spread the towel out instead of leaving it bunched up",
    ),
}


def points_for(spread: str) -> list[dict]:
    """The four marking points, any two for the two marks; *spread* says how to
    give the setting's water more surface."""
    return [
        {
            "points": [
                "A higher temperature: a warmer day, or sunshine on it.",
                f"A larger surface area of water exposed to the air: {spread}.",
                "More air moving over the surface: a breeze or a fan.",
                "Drier air (lower humidity) around it.",
            ],
            "cap": 2,
        }
    ]


def _gen(rng: random.Random) -> dict:
    key = rng.choice(sorted(SETTINGS))
    return {"setting": key, "points": points_for(SETTINGS[key][2])}


evaporation_rate_explain = Problem(
    id="evaporation_rate_explain",
    type_id="evaporation_rate_explain",
    name="State two changes that make a liquid evaporate faster",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "points", "marks_possible": 2},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="5(b)", marks=2
    ),
)
