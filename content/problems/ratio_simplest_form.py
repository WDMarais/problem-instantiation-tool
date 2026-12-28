"""
``ratio_simplest_form`` (Cambridge 0580 2025 Specimen P1 6, 1 mark): a ratio of two
whole numbers to write in its simplest form.

The method: divide both numbers by their highest common factor (or by any common
factors in turn, until none is left).

**Marks**: B1, engine-graded as a ``ratio`` step. Only the lowest terms count: an
equal ratio not fully cancelled earns nothing, and neither do the numbers the other
way round.

**The draw.** The answer p : q has p and q from 1 to 9 with no common factor (the
source: 3 : 4), either one the larger, and both are multiplied by a common factor
from 4 to 40 (the source: 30), so the numbers run from 4 to 360. That factor has no
prime but 2, 3 and 5: on a non-calculator paper the student finds it by the
divisibility tests, not by trying 37. An equal pair (p = q = 1) is kept at its
natural rate.
"""

from __future__ import annotations

import math
import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

PAIRS = tuple((p, q) for p in range(1, 10) for q in range(1, 10) if math.gcd(p, q) == 1)
FACTORS = (4, 5, 6, 8, 9, 10, 12, 15, 16, 18, 20, 24, 25, 27, 30, 32, 36, 40)


def _gen(rng: random.Random) -> dict:
    (p, q), factor = rng.choice(PAIRS), rng.choice(FACTORS)
    return {"first": p * factor, "second": q * factor, "simplest": (p, q)}


ratio_simplest_form = Problem(
    id="ratio_simplest_form",
    type_id="ratio_simplest_form",
    name="A ratio in its simplest form",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "ratio", "marks_possible": 1, "param_key": "simplest"},
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P1", question="6", marks=1
    ),
)
