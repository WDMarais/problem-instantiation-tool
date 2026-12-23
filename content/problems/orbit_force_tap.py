"""
``orbit_force_tap`` (0625 2026 May/June P42 2(a)(i)): something moves in a
circular orbit; pick the direction of the force on it, from four.

The method is one recall: motion in a circle needs a force perpendicular to the
motion, towards the centre of the circle (the 0625 syllabus (2026-2028) 1.5.1
supplement 12); in an orbit it is the gravitational pull of the body at the
centre. The four options are the four directions a student might reach for:
towards the centre, away from it, along the motion, against it. The draw is the
orbit (the source's satellite round the Earth, the Moon, the Earth round the
Sun, the International Space Station) and the order of the options. Every draw
is well posed. One mark.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# (key): what orbits, and what it orbits
ORBITS = {
    "satellite": ("A satellite", "the Earth"),
    "moon": ("The Moon", "the Earth"),
    "earth": ("The Earth", "the Sun"),
    "iss": ("The International Space Station", "the Earth"),
}
ANSWER = "towards the centre of the orbit"
OPTIONS = (
    ANSWER,
    "away from the centre of the orbit",
    "in the direction it is moving",
    "opposite to the direction it is moving",
)


def _gen(rng: random.Random) -> dict:
    key = rng.choice(sorted(ORBITS))
    options = list(OPTIONS)
    rng.shuffle(options)
    return {"orbit": key, "blanks": [{"options": options, "accepted": [ANSWER]}]}


orbit_force_tap = Problem(
    id="orbit_force_tap",
    type_id="orbit_force_tap",
    name="Pick the direction of the force on something in a circular orbit",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "choices", "marks_possible": 1},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="2(a)(i)", marks=1
    ),
)
