"""
``principal_focus_explain`` (0625 2026 May/June P42 6(a)): define the principal
focus of a converging lens.

Two marks, in the source's shape: the full definition earns both, and the rays
converging to a point after the lens earns one on its own. So the memo has two
points worth a mark each, and the second (which rays: those parallel to the
principal axis) counts only with the first, since "rays parallel to the axis"
says nothing about the focus until they meet. The points are ours, written from
the 0625 syllabus (2026-2028) 3.2.3 core 1 and 2.

A definition has nothing to draw: every seed gives the same item. The paper slot
keeps the source's converging lens; the diverging lens's principal focus (where
the rays appear to come from) is the same operation on another shape, so it would
be a separate family.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

POINTS = [
    {
        "points": [
            "After passing through the lens, the rays converge to (meet at) a single "
            "point on the principal axis."
        ],
        "cap": 1,
    },
    {
        "points": [
            {
                "text": "The rays are those travelling parallel to the principal axis "
                "before they reach the lens.",
                "needs": 0,
            }
        ],
        "cap": 1,
    },
]


def _gen(rng: random.Random) -> dict:
    return {"lens": "converging", "points": POINTS}


principal_focus_explain = Problem(
    id="principal_focus_explain",
    type_id="principal_focus_explain",
    name="Define the principal focus of a converging lens",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "points", "marks_possible": 2},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="6(a)", marks=2
    ),
)
