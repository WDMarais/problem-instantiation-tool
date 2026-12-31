"""
``field_lines_draw`` (0625 2026 May/June P42 8(a)(ii)): draw the electric field
between two parallel, oppositely charged plates.

The source's configuration: two plates with their charges marked, and four field
lines to draw. The draw is which plate is positive, for plates one above the other
(the source's) or side by side, so the field points up, down, left or right. Every
draw is well posed.

Two marks, in the source's shape: the pattern (four even lines from plate to plate),
and the direction (positive to negative), each on its own.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

LINES = 4
# the positive plate: which way the field points, in words
DIRECTIONS = {
    "top": "down",
    "bottom": "up",
    "left": "to the right",
    "right": "to the left",
}


def points_for(positive: str) -> list[dict]:
    """The memo's points: the pattern, then the direction."""
    return [
        {
            "points": [
                "Four straight lines, evenly spaced and at right angles to the "
                "plates, each touching both plates."
            ],
            "cap": 1,
        },
        {
            "points": [
                "An arrow on at least one line, pointing from the positive plate to "
                f"the negative plate ({DIRECTIONS[positive]}), and no arrow pointing "
                "the other way."
            ],
            "cap": 1,
        },
    ]


def _gen(rng: random.Random) -> dict:
    positive = rng.choice(sorted(DIRECTIONS))
    return {"positive": positive, "points": points_for(positive)}


field_lines_draw = Problem(
    id="field_lines_draw",
    type_id="field_lines_draw",
    name="Draw the electric field between two charged plates",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "points", "marks_possible": 2},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="8(a)(ii)", marks=2
    ),
)
