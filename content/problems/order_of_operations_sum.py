"""
``order_of_operations_sum`` (Cambridge 0580 2025 Specimen P1 11(a), 1 mark): work out
a + b × c.

The method: multiply first, then add.

**Marks**: the value (B1), exact, engine-graded.

**The draw.** a, b and c are single digits from 2 to 9 (the source: 7, 9, 3). From 2,
because a 1 in the product leaves nothing to multiply. Working left to right gives
(a + b) × c, which differs from the answer by a(c − 1), so it is never right by
accident. Nothing is rejected.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

DIGITS = range(2, 10)


def _gen(rng: random.Random) -> dict:
    a, b, c = (rng.choice(DIGITS) for _ in range(3))
    return {"a": a, "b": b, "c": c, "product": b * c, "value": a + b * c}


order_of_operations_sum = Problem(
    id="order_of_operations_sum",
    type_id="order_of_operations_sum",
    name="Order of operations: a + b × c",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "value",
            "require_exact_form": True,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P1", question="11(a)", marks=1
    ),
)
