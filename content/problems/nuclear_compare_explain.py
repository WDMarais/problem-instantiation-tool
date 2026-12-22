"""
``nuclear_compare_explain`` (0625 2026 May/June P42 10(a)(iii)): give one advantage
and one disadvantage of generating electricity from nuclear fuel, compared with
another resource.

Two marks: one for an advantage, one for a disadvantage (the source's two B1),
each a group of which any one point earns its mark. The points are ours, written
from the 0625 syllabus (2026-2028) 1.7.3 core 2 (renewability, availability,
reliability, scale and environmental impact). The advantages: it is reliable,
day and night in any weather, and it gives a large output from a small area. The
disadvantages: long-lived radioactive waste, the danger of a leak in an
accident, and a fuel that is not renewable.

The draw is the resource compared with: the source's solar cells, or wind
turbines, the other resource that depends on the weather. Every draw is well
posed.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# (key): the rival as the question names it, what it needs, and that need as
# the subject of a sentence
RIVALS = {
    "solar": ("solar cells", "sunlight", "sunlight"),
    "wind": ("wind turbines", "wind", "the wind"),
}


def points_for(rival: str, need: str, the_need: str) -> list[dict]:
    """The two groups, an advantage and a disadvantage, any one point of each
    for its mark, compared with *rival*."""
    return [
        {
            "points": [
                "Advantage: it is reliable: it generates all the time, day and "
                f"night and in any weather, while {rival} need {need}.",
                "Advantage: it gives a large output of power from a small area of "
                "land.",
            ],
            "cap": 1,
        },
        {
            "points": [
                "Disadvantage: it makes radioactive waste, which stays dangerous for "
                "a very long time and must be stored safely.",
                "Disadvantage: an accident could leak radioactive material into the "
                "surroundings.",
                "Disadvantage: its fuel is not renewable: the uranium will run out, "
                f"while {the_need} will not.",
            ],
            "cap": 1,
        },
    ]


def _gen(rng: random.Random) -> dict:
    key = rng.choice(sorted(RIVALS))
    return {"rival": key, "points": points_for(*RIVALS[key])}


nuclear_compare_explain = Problem(
    id="nuclear_compare_explain",
    type_id="nuclear_compare_explain",
    name="An advantage and a disadvantage of nuclear power against another resource",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "points", "marks_possible": 2},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="10(a)(iii)", marks=2
    ),
)
