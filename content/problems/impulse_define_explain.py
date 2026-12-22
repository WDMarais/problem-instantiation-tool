"""
``impulse_define_explain`` (0625 2026 May/June P42 4(a)): define impulse in
words.

One mark, for either of two points (one group of two, any one): the force
multiplied by the time for which it acts, or the change of momentum it causes.
The two say the same quantity two ways (impulse = FΔt = Δ(mv)), and a student
who gives either has defined it. The points are ours, written from the 0625
syllabus (2026-2028) 1.6 supplement 2.

A definition has nothing to draw: every seed gives the same item.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

POINTS = [
    {
        "points": [
            "The force multiplied by the time for which the force acts.",
            "The change of momentum that the force causes.",
        ],
        "cap": 1,
    }
]


def _gen(rng: random.Random) -> dict:
    return {"points": POINTS}


impulse_define_explain = Problem(
    id="impulse_define_explain",
    type_id="impulse_define_explain",
    name="Define impulse in words",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "points", "marks_possible": 1},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="4(a)", marks=1
    ),
)
