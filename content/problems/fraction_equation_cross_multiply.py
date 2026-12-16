"""
``fraction_equation_cross_multiply`` (Cambridge 0580 2025 Specimen P4 18): a letter
fraction set equal to a number fraction, ``a y / (b y + c) = p / q``; solve.

The method: multiply both sides by both denominators, ``q · a y = p (b y + c)``;
expand to a linear equation, ``qa y = pb y + pc``; collect, ``(qa − pb) y = pc``;
divide. The answer is ``y = pc / (qa − pb)``, a fraction as often as not (the
source's is −1/2). The engine grades y for all three marks: a correct Cambridge
answer earns the question's full marks, so it implies the source's B2 for the linear
line ("or better"; M1 for the cross-multiplied one).

The draw keeps the source's shape: a and b are 2 to 9, c is ±1 to ±9, and p/q is a
proper fraction in lowest terms with q from 2 to 9. Rejected: qa = pb, where the
letter cancels and there is no solution. The answer can never be the excluded
value −c/b (that would need qa = 0). a, b and c sharing a factor, and an answer
that comes out whole, are well-posed and kept. The letter is one of four.
"""

from __future__ import annotations

import math
import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

LETTERS = ("p", "t", "x", "y")


def _gen(rng: random.Random) -> dict:
    letter = rng.choice(LETTERS)
    while True:
        a = rng.randint(2, 9)
        b = rng.randint(2, 9)
        c = rng.choice([-1, 1]) * rng.randint(1, 9)
        q = rng.randint(2, 9)
        p = rng.randint(1, q - 1)
        if math.gcd(p, q) != 1 or q * a == p * b:
            continue
        return {
            "letter": letter,
            "a": a,
            "b": b,
            "c": c,
            "p": p,
            "q": q,
            "answer": sympy.Rational(p * c, q * a - p * b),
        }


fraction_equation_cross_multiply = Problem(
    id="fraction_equation_cross_multiply",
    type_id="fraction_equation_cross_multiply",
    name="Solve a letter fraction equal to a number fraction by cross-multiplying",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        # the value, for all three marks: a correct Cambridge answer implies the
        # B2 linear line (or the M1 cross-multiplied one)
        {
            "kind": "symbolic_equality",
            "marks_possible": 3,
            "param_key": "answer",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="18", marks=3
    ),
)
