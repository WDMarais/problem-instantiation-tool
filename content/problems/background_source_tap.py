"""
``background_source_tap`` (0625 2026 May/June P42 9(c)): pick the significant
source of background radiation from four, the other three sources of no ionising
radiation at all.

The method is one recall: the significant sources are radon gas in the air,
rocks and buildings, food and drink, and cosmic rays (the 0625 syllabus
(2026-2028) 5.2.1 core 2). The source asks for one, any of the four; here one of
them is offered, among three everyday things that give out only non-ionising
radiation (radio waves, microwaves, infrared) or none, which is the confusion
the item is for. The draw is the source offered, the three others and their
order. Every draw is well posed. One mark.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

SOURCES = (
    "radon gas in the air",
    "rocks and buildings",
    "food and drink",
    "cosmic rays",
)
NOT_SOURCES = (
    "mobile phones",
    "microwave ovens",
    "Wi-Fi routers",
    "radio masts",
    "infrared heaters",
    "overhead power lines",
)


def _gen(rng: random.Random) -> dict:
    source = rng.choice(SOURCES)
    options = [source, *rng.sample(NOT_SOURCES, 3)]
    rng.shuffle(options)
    return {"blanks": [{"options": options, "accepted": [source]}]}


background_source_tap = Problem(
    id="background_source_tap",
    type_id="background_source_tap",
    name="Pick the source of background radiation",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "choices", "marks_possible": 1},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="9(c)", marks=1
    ),
)
