"""
``kelvin_to_celsius`` (Cambridge 0625 2026 May/June P42 2(b)(ii), 1 mark): the
air around a balloon is at T K; asked, the temperature in °C.

The method: θ = T − 273.

**Marks**: the temperature (B1), exact, engine-graded.

**The draw.** The source's setting only (``BALLOON``): T is a whole number of
kelvin, 180 to 330 (the source: 228 K), the air's temperature from the cold of
the upper atmosphere to a hot day. Nothing is rejected. The same family over
other settings is ``celsius_from_kelvin``; this one is the paper slot's.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence

import sympy

from content.settings import Grid, Setting, pick
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# the source's setting: the air around a balloon high up
BALLOON = Setting("balloon", {"kelvin": Grid(180, 330)}, {"kelvin": "K"})


def gen_in(settings: Sequence[Setting]) -> Callable[[random.Random], dict]:
    """The generator over ``settings``: a setting, its temperature in kelvin,
    then θ = T − 273."""

    def _gen(rng: random.Random) -> dict:
        setting = pick(settings, rng)
        kelvin = setting.draw(rng)["kelvin"]
        return {
            "setting": setting.name,
            "kelvin": kelvin,
            "celsius": sympy.Integer(kelvin - 273),
        }

    return _gen


kelvin_to_celsius = Problem(
    id="kelvin_to_celsius",
    type_id="kelvin_to_celsius",
    name="A temperature in kelvin, in degrees Celsius",
    artifact_type="practice",
    problem_spec=gen_in([BALLOON]),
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
