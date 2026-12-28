"""
``linear_formula_subject`` (Cambridge 0580 2025 Specimen P1 19, 2 marks): a formula
``w = at + b``; make t the subject.

The method: undo b, then divide the whole side by a: ``t = (w - b)/a``.

**Marks**: the engine grades the expression for both: a correct Cambridge answer
implies the source's M1 for the first step. Any equal form counts.

**The draw.** a is 2 to 9 and b is +-1 to +-9 (the source: 7 and -5). The two letters
are different, from a pool without those that read as a number or a constant.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

LETTERS = ("a", "b", "c", "d", "h", "k", "m", "n", "p", "r", "t", "v", "w", "x", "y")


def _gen(rng: random.Random) -> dict:
    whole, subject = rng.sample(LETTERS, 2)
    a, b = rng.randint(2, 9), rng.choice([-1, 1]) * rng.randint(1, 9)
    return {
        "whole": whole,
        "subject": subject,
        "a": a,
        "b": b,
        "answer": (sympy.Symbol(whole) - b) / a,
    }


linear_formula_subject = Problem(
    id="linear_formula_subject",
    type_id="linear_formula_subject",
    name="Make a letter the subject of a linear formula",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={
        "kind": "symbolic_equality",
        "marks_possible": 2,
        "pad": "expression",
    },
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P1", question="19", marks=2
    ),
)
