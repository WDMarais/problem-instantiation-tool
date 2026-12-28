"""
``square_multiple_least`` (Cambridge 0580 2025 Specimen P1 3, 2 marks): asked, the
smallest number that is both a multiple of k and a square number.

The method: write k as a product of primes; a square has every prime an even number
of times, so multiply k by each prime it has an odd number of times.

**Marks**: the number (B2), exact, engine-graded. The source's B1 for any other
square or any other multiple of k is given by hand.

**The draw.** k is a whole number from 2 to 60 (the source: 12) whose answer is at
most 900 = 30²: no calculator, so the consumer is multiplication by hand. A k that
is itself a square is kept as it comes (6 of the 41): k is then the answer, and the
memo says so.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

LARGEST_K = 60
LARGEST_SQUARE = 900


def least_square(k: int) -> int:
    """The least square that is a multiple of ``k``: k times each prime it has an
    odd number of times."""
    n = k
    for prime, power in sympy.factorint(k).items():
        if power % 2:
            n *= prime
    return n


KS = tuple(k for k in range(2, LARGEST_K + 1) if least_square(k) <= LARGEST_SQUARE)


def _gen(rng: random.Random) -> dict:
    k = rng.choice(KS)
    return {"k": k, "square": least_square(k)}


square_multiple_least = Problem(
    id="square_multiple_least",
    type_id="square_multiple_least",
    name="The smallest square number that is a multiple of k",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 2,
            "param_key": "square",
            "require_exact_form": True,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P1", question="3", marks=2
    ),
)
