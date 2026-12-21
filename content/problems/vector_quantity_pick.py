"""
``vector_quantity_pick`` (0625 2026 May/June P42 1(b)(ii)): a list of six physical
quantities is printed; the student picks every vector among them.

The method is one recall per quantity: has it a direction? The draw takes three
vectors and three scalars from the syllabus's own lists (the source's shape: three
of six), in a shuffled order. Every draw is well posed; nothing is rejected.

Marked as the source marks it: B2 for the three, B1 for two, and a wrong pick
cancels a right one (the list rule), so picking all six earns nothing.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# the 0625 syllabus (2026-2028) 1.1, supplement 5 and 6: its lists, in its words
VECTORS = (
    "force",
    "weight",
    "velocity",
    "acceleration",
    "momentum",
    "electric field strength",
    "gravitational field strength",
)
SCALARS = ("distance", "speed", "time", "mass", "energy", "temperature")


def _gen(rng: random.Random) -> dict:
    vectors = rng.sample(VECTORS, 3)
    options = vectors + rng.sample(SCALARS, 3)
    rng.shuffle(options)
    return {"blanks": [{"options": options, "accepted": vectors, "multi": True}]}


vector_quantity_pick = Problem(
    id="vector_quantity_pick",
    type_id="vector_quantity_pick",
    name="Pick every vector quantity from a list",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "choices", "marks_possible": 2, "thresholds": [2, 3]},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="1(b)(ii)", marks=2
    ),
)
