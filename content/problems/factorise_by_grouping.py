"""
``factorise_by_grouping`` (Cambridge 0580 2025 Specimen P4 10): four terms
``px + pq + sxy + sqy``, printed in that order; factorise them.

The method: group the terms in pairs, take out each pair's common factor
(``p(x + q) + sy(x + q)``), then the shared bracket: ``(x + q)(p + sy)``. The first
mark is for the shared bracket showing up, the second for the product.

The draw keeps the source's four-term shape. p is 2 to 6; s is ±1 to ±6, so the
second pair's factor is ``y``, ``-y`` or a multiple; q is ±1 to ±6. p and s share
no factor, or the whole expression would have one too and the product would not be
complete: that draw is ill-posed for "factorise completely", so it is redrawn.
"""

from __future__ import annotations

import math
import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

X, Y = sympy.symbols("x y")


def _gen(rng: random.Random) -> dict:
    while True:
        p = rng.randint(2, 6)
        s = rng.choice([-1, 1]) * rng.randint(1, 6)
        if math.gcd(p, s) == 1:
            break
    q = rng.choice([-1, 1]) * rng.randint(1, 6)
    return {
        "p": p,
        "q": q,
        "s": s,
        "bracket": X + q,
        "answer": (X + q) * (p + s * Y),
    }


factorise_by_grouping = Problem(
    id="factorise_by_grouping",
    type_id="factorise_by_grouping",
    name="Factorise four terms by grouping",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        # M1: the bracket the two pairs share, once each pair's factor is out
        {"kind": "symbolic_equality", "marks_possible": 1, "param_key": "bracket"},
        # A1: the product; the four terms copied back are equal to it but not it.
        # Correct, it implies the M1 (Cambridge: a correct answer earns full marks)
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer",
            "answer_form": "factorised",
            "implies_earlier": True,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="10", marks=2
    ),
)
