"""
``light_year_define_explain`` (0625 2026 May/June P42 11(c)(i)): define a
light-year in words.

One mark, for one point: the distance light travels through space (a vacuum) in
one year. The point is ours, written from the 0625 syllabus (2026-2028) 6.2.1
core 1(d). What it tests is that a light-year is a distance, not a time.

A definition has nothing to draw: every seed gives the same item.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

POINTS = [
    {
        "points": [
            "The distance that light travels through space (a vacuum) in one year.",
        ],
        "cap": 1,
    }
]


def _gen(rng: random.Random) -> dict:
    return {"points": POINTS}


light_year_define_explain = Problem(
    id="light_year_define_explain",
    type_id="light_year_define_explain",
    name="Define a light-year in words",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "points", "marks_possible": 1},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="11(c)(i)", marks=1
    ),
)
