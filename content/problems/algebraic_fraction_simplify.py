"""
``algebraic_fraction_simplify`` (Cambridge 0580 2025 Specimen P4 21): a fraction
``(a p² + a c p) / (b p² − b r²)`` with c = ±r; simplify it.

The method: factorise the top by its common factor, ``a p (p + c)``; factorise the
bottom by its common factor and then the difference of two squares,
``b (p + r)(p − r)``; cancel the bracket they share, leaving ``a p / (b (p − c))``.
A mark for each factorisation and one for the answer, as the source has it.

The draw keeps the source's shape: a common number on top and on the bottom (a is
2 to 9, b is 2 to 6), so the bottom needs it out before the difference of squares.
r is 1 to 9. The source's top bracket is (p − r); c's sign is drawn, so the bracket
that cancels is either one. a and b sharing a factor is a well-posed coincidence,
kept at its natural rate: the memo cancels the number too. The letter is one of
four.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

LETTERS = ("a", "p", "t", "x")


def _gen(rng: random.Random) -> dict:
    letter = rng.choice(LETTERS)
    a = rng.randint(2, 9)
    b = rng.randint(2, 6)
    r = rng.randint(1, 9)
    c = rng.choice([-1, 1]) * r
    v = sympy.Symbol(letter)
    return {
        "letter": letter,
        "a": a,
        "b": b,
        "r": r,
        "c": c,
        "num_factored": a * v * (v + c),
        "den_factored": b * (v + r) * (v - r),
        "answer": a * v / (b * (v - c)),
    }


algebraic_fraction_simplify = Problem(
    id="algebraic_fraction_simplify",
    type_id="algebraic_fraction_simplify",
    name="Simplify an algebraic fraction by factorising top and bottom",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        # B1 each factorisation; "factorised" turns away the line copied back
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "num_factored",
            "answer_form": "factorised",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "den_factored",
            "answer_form": "factorised",
        },
        # A1 the answer, the common bracket cancelled; correct, it implies both B1s
        # (Cambridge: a correct answer earns full marks)
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer",
            "answer_form": "lowest_terms",
            "implies_earlier": True,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="21", marks=3
    ),
)
