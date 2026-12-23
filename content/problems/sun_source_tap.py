"""
``sun_source_tap`` (0625 2026 May/June P42 10(b)): pick, from four energy
resources, the one whose main source of energy is (or is not) the Sun.

The method is one recall: radiation from the Sun is the main source of energy
for every resource except geothermal, nuclear and tidal (the 0625 syllabus
(2026-2028) 1.7.3 supplement 4). The draw is the question, the source's "not
the Sun" or its mirror, "the Sun", and the four resources offered: for "not",
one of the three among three that come from the Sun; for "the Sun", one that
does among the three that don't. Every draw is well posed. One mark.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

NOT_SUN = ("geothermal", "nuclear fuel", "tides")
SUN = (
    "wind",
    "waves",
    "hydroelectric (water behind a dam)",
    "fossil fuels",
    "biofuels",
    "solar cells",
)
# (key): the question's words
ASKS = {
    "not_sun": "does not have the Sun as its main source of energy",
    "sun": "has the Sun as its main source of energy",
}


def _gen(rng: random.Random) -> dict:
    key = rng.choice(sorted(ASKS))
    if key == "not_sun":
        answer = rng.choice(NOT_SUN)
        options = [answer, *rng.sample(SUN, 3)]
    else:
        answer = rng.choice(SUN)
        options = [answer, *NOT_SUN]
    rng.shuffle(options)
    return {"ask": key, "blanks": [{"options": options, "accepted": [answer]}]}


sun_source_tap = Problem(
    id="sun_source_tap",
    type_id="sun_source_tap",
    name="Pick the energy resource that does, or does not, come from the Sun",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "choices", "marks_possible": 1},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="10(b)", marks=1
    ),
)
