"""
``water_heater_explain`` (0625 2026 May/June P42 3(b)): an electric water heater
works at the same power as before, but the water now leaves it hotter (or
cooler); the student suggests one reason.

Either of two points earns the one mark (the source's B1, "any one of"): the
water coming in is at a different temperature, or a different mass of water
flows through each minute. The points are ours, written from the 0625 syllabus
(2026-2028) 2.2.2 supplement 3 (ΔE = mcΔθ): the same energy each minute gives a
larger rise to a smaller mass, and the same rise from a warmer start ends
warmer.

The draw is the heater (the source's electric shower, or a kitchen's instant
hot-water tap) and which way the water's temperature changed. The source asks
only "hotter"; "cooler" is the same reasoning run backwards, and a student who
can do one should do both. Every draw is well posed.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# (key): the heater, as the question first names it and then refers back to it
HEATERS = {
    "shower": ("an electric shower", "the shower"),
    "tap": ("an instant hot-water tap at a kitchen sink", "the tap"),
}

# (key): how the two points run for water that now leaves hotter or cooler: the
# water coming in, the flow rate, the mass through each second, the rise
DIRECTIONS = {
    "hotter": ("warmer", "lower", "less", "smaller", "bigger"),
    "cooler": ("colder", "higher", "more", "larger", "smaller"),
}


def points_for(direction: str) -> list[dict]:
    """The two marking points, either one for the mark, for water that now leaves
    *direction* ('hotter' or 'cooler')."""
    inlet, rate, amount, mass, rise = DIRECTIONS[direction]
    return [
        {
            "points": [
                f"The water coming in is {inlet} than before, so the same rise in "
                f"temperature leaves it {direction}.",
                f"A {rate} flow rate: {amount} water passes through each second, "
                f"so the same energy heats a {mass} mass, by a {rise} rise.",
            ],
            "cap": 1,
        }
    ]


def _gen(rng: random.Random) -> dict:
    heater = rng.choice(sorted(HEATERS))
    direction = rng.choice(sorted(DIRECTIONS))
    return {"heater": heater, "direction": direction, "points": points_for(direction)}


water_heater_explain = Problem(
    id="water_heater_explain",
    type_id="water_heater_explain",
    name="Suggest why a water heater at the same power gives hotter or cooler water",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "points", "marks_possible": 1},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="3(b)", marks=1
    ),
)
