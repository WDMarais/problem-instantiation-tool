"""
``linear_both_sides`` (Cambridge 0580 2025 Specimen P1 12(b), 2 marks): solve
``ax + b = cx + d``.

The method: collect the x terms on the left and the numbers on the right,
``(a - c)x = d - b``, then divide.

**Marks**: the engine grades x for both: a correct Cambridge answer implies the
source's M1 for the collected line.

**The draw.** a is 3 to 9 and c is 1 to a - 2, so there is always a division left to
do; b and d are +-1 to +-15 (the source: 6, 2, -5 and 13). The answer is a fraction
about two times in three (the source: 9/2); whole answers, and 0 where b = d, are
well-posed and kept.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem


def _signed(rng: random.Random, top: int) -> int:
    return rng.choice([-1, 1]) * rng.randint(1, top)


def _gen(rng: random.Random) -> dict:
    a = rng.randint(3, 9)
    c = rng.randint(1, a - 2)
    b, d = _signed(rng, 15), _signed(rng, 15)
    return {"a": a, "b": b, "c": c, "d": d, "answer": sympy.Rational(d - b, a - c)}


linear_both_sides = Problem(
    id="linear_both_sides",
    type_id="linear_both_sides",
    name="Solve a linear equation with x on both sides",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "symbolic_equality", "marks_possible": 2, "pad": "number"},
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P1", question="12(b)", marks=2
    ),
)
