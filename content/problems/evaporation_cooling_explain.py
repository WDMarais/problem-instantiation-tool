"""
``evaporation_cooling_explain`` (0625 2026 May/June P42 5(a)): a liquid evaporates
from something it touches, which cools; the student explains why, in terms of
particles.

The explanation is a chain of three points, each worth its own mark (the source's
three B1s): the more energetic particles escape from the liquid's surface; those
left behind have a lower average kinetic energy, so the liquid is cooler; thermal
energy then flows into it from the warmer thing it touches. The points are ours,
written from the 0625 syllabus (2026-2028) 2.2.3: core 4 and 5, supplement 8.

The draw is the setting: which liquid, on what. Every setting is well posed.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# (key): the liquid, where it is (as a sentence places it), and the thing it
# cools, as "the …" further on
SETTINGS = {
    "sweat": ("sweat", "on a runner's skin", "the skin"),
    "cloth": ("water", "in a wet cloth wrapped round a bottle", "the bottle"),
    "pot": ("water", "on the outside of an unglazed clay pot", "the pot"),
    "spirit": ("surgical spirit", "on the back of a hand", "the hand"),
}


def points_for(liquid: str, thing: str) -> list[dict]:
    """The three marking points for *liquid* evaporating from *thing*, a mark
    each."""
    return [
        {
            "points": [
                f"The more energetic particles of the {liquid} escape from its surface."
            ],
            "cap": 1,
        },
        {
            "points": [
                "The particles left behind have a lower average kinetic energy, so "
                f"the {liquid} is at a lower temperature."
            ],
            "cap": 1,
        },
        {
            "points": [
                f"Thermal energy flows from {thing}, now the warmer, into the {liquid}."
            ],
            "cap": 1,
        },
    ]


def _gen(rng: random.Random) -> dict:
    key = rng.choice(sorted(SETTINGS))
    liquid, _, thing = SETTINGS[key]
    return {"setting": key, "points": points_for(liquid, thing)}


evaporation_cooling_explain = Problem(
    id="evaporation_cooling_explain",
    type_id="evaporation_cooling_explain",
    name="Explain cooling by evaporation in terms of particles",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "points", "marks_possible": 3},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="5(a)", marks=3
    ),
)
