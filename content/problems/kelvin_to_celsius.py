"""
``kelvin_to_celsius`` (Cambridge 0625 2026 May/June P42 2(b)(ii), 1 mark): the
air around a balloon is at T K; asked, the temperature in °C.

The method: θ = T − 273.

**Marks**: the temperature (B1), exact, engine-graded.

**The draw.** T is a whole number of kelvin, 180 to 330 (the source: 228 K): the
air's temperature from the cold of the upper atmosphere to a hot day. Nothing is
rejected.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

KELVIN = range(180, 331)


def _gen(rng: random.Random) -> dict:
    kelvin = rng.choice(KELVIN)
    return {"kelvin": kelvin, "celsius": sympy.Integer(kelvin - 273)}


kelvin_to_celsius = Problem(
    id="kelvin_to_celsius",
    type_id="kelvin_to_celsius",
    name="A temperature in kelvin, in degrees Celsius",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "celsius",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0625 2026 May/June P42", question="2(b)(ii)", marks=1
    ),
)
