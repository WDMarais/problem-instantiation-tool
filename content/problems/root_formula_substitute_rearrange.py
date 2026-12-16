"""
``root_formula_substitute_rearrange`` (Cambridge 0580 2025 Specimen P4 15): a formula
``y = √(k u² x)``. (a) Find y for given u and x; (b) make x the subject.

The method: (a) substitute and take the root, ``y = √(k · u² · x)``; (b) square both
sides, ``y² = k u² x``, and divide by ``k u²``, ``x = y² / (k u²)``. The engine
grades (a)'s value for both its marks (the source's B2; its B1 for u² is a partial
the verifier cannot see) and (b)'s expression for both of its: a correct Cambridge
answer earns full marks, so it implies the M1 for the squared line.

The draw: the source's k is 1; ours is 1 to 5, so (b)'s answer is not the same on
every card (past the source, on purpose: the point is clearing a root and a
product, not one formula). The three letters are drawn from a pool, distinct; y
stands for the subject of the formula, u for the squared letter and x for the one
(b) asks for. u is 2 to 12 and x is drawn from 2 to 400 among the values that make
k·x a perfect square, so (a)'s answer is whole: a surd answer would bring a new kind
of number in. Nothing is rejected.
"""

from __future__ import annotations

import math
import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

LETTERS = ("a", "b", "h", "m", "n", "p", "r", "s", "t", "u", "v", "w", "x", "y")


def _gen(rng: random.Random) -> dict:
    y, u, x = rng.sample(LETTERS, 3)
    k = rng.randint(1, 5)
    u_val = rng.randint(2, 12)
    x_val = rng.choice([n for n in range(2, 401) if math.isqrt(k * n) ** 2 == k * n])
    Y, U = sympy.Symbol(y), sympy.Symbol(u)
    return {
        "y": y,
        "u": u,
        "x": x,
        "k": k,
        "u_val": u_val,
        "x_val": x_val,
        "answer_value": u_val * math.isqrt(k * x_val),
        "answer_subject": Y**2 / (k * U**2),
    }


root_formula_substitute_rearrange = Problem(
    id="root_formula_substitute_rearrange",
    type_id="root_formula_substitute_rearrange",
    name="Substitute into y = sqrt(k u^2 x), then make x the subject",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        # (a) B2 the value
        {
            "kind": "symbolic_equality",
            "marks_possible": 2,
            "param_key": "answer_value",
            "part": "value",
        },
        # (b) the expression, for both marks: correct, it implies the M1 squared line
        {
            "kind": "symbolic_equality",
            "marks_possible": 2,
            "param_key": "answer_subject",
            "part": "subject",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="15", marks=4
    ),
)
