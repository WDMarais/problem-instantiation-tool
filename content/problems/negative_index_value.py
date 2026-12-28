"""
``negative_index_value`` (Cambridge 0580 2025 Specimen P1 11(c), 2 marks): work out
b⁻ⁿ.

The method: b⁻ⁿ = 1/bⁿ, then the power.

**Marks**: the value (B2), engine-graded and exact: a fraction, or a decimal that
equals it (0.01 for 1/100; 0.11 for 1/9 is wrong). The source's B1 for 1 over a
wrong number, or for bⁿ itself, is given by hand.

**The draw.** b is 2 to 10 and n is 1 to 4 (the source: 10 and 2) with bⁿ at most
1000: no calculator, so the consumer is multiplication by hand. Nothing else is
rejected.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

LARGEST_POWER = 1000
DRAWS = tuple(
    (b, n) for b in range(2, 11) for n in range(1, 5) if b**n <= LARGEST_POWER
)


def _gen(rng: random.Random) -> dict:
    b, n = rng.choice(DRAWS)
    return {"b": b, "n": n, "power": b**n, "value": sympy.Rational(1, b**n)}


negative_index_value = Problem(
    id="negative_index_value",
    type_id="negative_index_value",
    name="The value of a power with a negative index",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 2,
            "param_key": "value",
            "require_exact_form": True,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P1", question="11(c)", marks=2
    ),
)
