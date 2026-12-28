"""
``negative_minus_negative`` (Cambridge 0580 2025 Specimen P1 11(b), 1 mark): work out
−m − (−n).

The method: subtracting −n is adding n.

**Marks**: the value (B1), exact, engine-graded.

**The draw.** m and n are whole numbers from 1 to 20 (the source: 6 and 12), so the
answer can have either sign. m = n, answer 0, is kept at its natural rate (1 in 20).
Nothing is rejected.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

SIZES = range(1, 21)


def _gen(rng: random.Random) -> dict:
    m, n = rng.choice(SIZES), rng.choice(SIZES)
    return {"m": m, "n": n, "value": n - m}


negative_minus_negative = Problem(
    id="negative_minus_negative",
    type_id="negative_minus_negative",
    name="Subtract a negative number from a negative number",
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
        paper="Cambridge 0580 2025 Specimen P1", question="11(b)", marks=1
    ),
)
