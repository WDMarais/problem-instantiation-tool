"""
``factorise_common_factor`` (Cambridge 0580 2025 Specimen P1 12(a), 1 mark): factorise
``ax + b``, two terms with a common factor.

The method: the highest common factor of the two numbers goes outside the bracket.

**Marks**: B1, engine-graded as a ``common_factor`` step: the factor and the bracket
are read apart. A smaller common factor taken out leaves one in the bracket, and earns
nothing.

**The draw.** The factor is 2 to 9 (the source: 3); in the bracket ``px + q``, p is 1 to
6 and q is +-1 to +-9 (the source: 3 and 4) with no common factor, or the bracket would
still have one to take out.
"""

from __future__ import annotations

import math
import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

X = sympy.Symbol("x")
BRACKETS = tuple(
    (p, sign * q)
    for p in range(1, 7)
    for q in range(1, 10)
    for sign in (1, -1)
    if math.gcd(p, q) == 1
)


def _gen(rng: random.Random) -> dict:
    factor, (p, q) = rng.randint(2, 9), rng.choice(BRACKETS)
    return {
        "a": factor * p,
        "b": factor * q,
        "factor": factor,
        "p": p,
        "q": q,
        "answer": (factor, p * X + q),
    }


factorise_common_factor = Problem(
    id="factorise_common_factor",
    type_id="factorise_common_factor",
    name="Factorise two terms: take out the common factor",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "common_factor", "marks_possible": 1},
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P1", question="12(a)", marks=1
    ),
)
