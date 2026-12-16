"""
``monomial_quotient_indices`` (Cambridge 0580 2025 Specimen P4 3): a quotient of two
monomials in two letters, ``(x^a y^b) ÷ (x^c y^d)``; simplify it.

The method: dividing powers of one base subtracts the indices, letter by letter, so
the answer is ``x^(a-c) y^(b-d)``. Each letter's index is a mark (the source gives
one for either index right), so the verifier has two steps, x's index then y's.

The draw keeps the source's configuration: positive indices on top, and below one
negative index (so subtracting it adds) and one positive index smaller than the one
above it (so that letter stays, with a positive index). Which letter carries the
negative index is drawn. Top indices are 2 to 9; the negative index is -1 to -5.
An index of 1 left over is printed as the bare letter, at its natural rate. The
letters are one of four pairs.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

LETTERS = (("a", "b"), ("m", "n"), ("p", "q"), ("x", "y"))


def _gen(rng: random.Random) -> dict:
    first, second = rng.choice(LETTERS)
    top = [rng.randint(2, 9), rng.randint(2, 9)]
    negative = rng.randrange(2)  # which letter's index below is negative
    below = [0, 0]
    below[negative] = rng.randint(-5, -1)
    below[1 - negative] = rng.randint(1, top[1 - negative] - 1)
    x_index = top[0] - below[0]
    y_index = top[1] - below[1]
    x, y = sympy.symbols(f"{first} {second}", positive=True)
    return {
        "letters": (first, second),
        "top": tuple(top),
        "below": tuple(below),
        "x_index": sympy.Integer(x_index),
        "y_index": sympy.Integer(y_index),
        "answer": x**x_index * y**y_index,
    }


monomial_quotient_indices = Problem(
    id="monomial_quotient_indices",
    type_id="monomial_quotient_indices",
    name="Divide two monomials by the laws of indices",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        # one mark per letter's index: the source's B1 for either index right
        {"kind": "symbolic_equality", "marks_possible": 1, "param_key": "x_index"},
        {"kind": "symbolic_equality", "marks_possible": 1, "param_key": "y_index"},
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="3", marks=2
    ),
)
