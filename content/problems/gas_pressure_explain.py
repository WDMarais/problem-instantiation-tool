"""
``gas_pressure_explain`` (0625 2026 May/June P42 2(b)(i)): a gas is sealed in a
container; the student explains, in terms of particles, how it exerts a
pressure on the container's walls.

Three marks in the source's shape, two groups: any two of three points (the
particles move fast in random directions; they collide with the walls; pressure
is force per unit area) for two marks, and a mark of its own for each collision
exerting a force on the wall, the particle's momentum changing as it bounces
back. The points are ours, written from the 0625 syllabus (2026-2028) 2.1.2
core 3 and supplement 7.

The draw is the setting, anchored on the source's helium balloon. Every
setting is well posed.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# (key): the gas, what holds it, that thing as "the …", and the walls as a
# point names them
SETTINGS = {
    "balloon": (
        "helium",
        "a party balloon",
        "the balloon",
        "the inside of the balloon",
    ),
    "tyre": ("air", "a bicycle tyre", "the tyre", "the inside of the tyre"),
    "football": ("air", "a football", "the ball", "the inside of the ball"),
    "syringe": ("air", "a syringe", "the syringe", "the plunger and the barrel"),
    "cylinder": (
        "carbon dioxide",
        "a steel gas cylinder",
        "the cylinder",
        "the cylinder's walls",
    ),
}


def points_for(gas: str, walls: str) -> list[dict]:
    """The marking points: any two of the first three, and the force at the
    walls for a mark of its own."""
    return [
        {
            "points": [
                f"The {gas} particles move fast, in random directions.",
                f"The particles collide with {walls}.",
                "Pressure is force per unit area.",
            ],
            "cap": 2,
        },
        {
            "points": [
                f"Each collision exerts a force on {walls}: the particle's momentum "
                "changes as it bounces back."
            ],
            "cap": 1,
        },
    ]


def _gen(rng: random.Random) -> dict:
    key = rng.choice(sorted(SETTINGS))
    gas, _, _, walls = SETTINGS[key]
    return {"setting": key, "points": points_for(gas, walls)}


gas_pressure_explain = Problem(
    id="gas_pressure_explain",
    type_id="gas_pressure_explain",
    name="Explain gas pressure in terms of particles",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "points", "marks_possible": 3},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="2(b)(i)", marks=3
    ),
)
