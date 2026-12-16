"""
``linear_function_range`` (Cambridge 0580 2025 Specimen P4 4): a linear function
``f(x) = ax + b`` and a domain of three integers; find the range.

The method: the range of a function on a finite domain is the set of its images,
so substitute each value of the domain and collect the results. The answer is a
set, marked whole: the source gives B2 for all three and B1 for two, so the step
takes one mark off per value wrong or missing.

The draw: ``a`` is a nonzero integer in [-9, 9] (zero would make f constant, not the
source's linear function; a negative gradient reverses the order, at its natural
rate), ``b`` an integer in [-10, 10], and the domain three distinct integers in
[-5, 5]. Since a is nonzero the three images are distinct, so the range always has
three values.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

GRADIENTS = [a for a in range(-9, 10) if a != 0]
INTERCEPTS = range(-10, 11)
DOMAIN_VALUES = range(-5, 6)


def _gen(rng: random.Random) -> dict:
    a = rng.choice(GRADIENTS)
    b = rng.choice(INTERCEPTS)
    domain = tuple(sorted(rng.sample(DOMAIN_VALUES, 3)))
    images = tuple(a * x + b for x in domain)
    return {
        "a": a,
        "b": b,
        "domain": domain,
        "images": images,
        "answer": frozenset(sympy.Integer(y) for y in images),
    }


linear_function_range = Problem(
    id="linear_function_range",
    type_id="linear_function_range",
    name="Find the range of a linear function on a finite domain",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "set_equality",
            "marks_possible": 2,
            "param_key": "answer",
            # the source's B1 for two of the three: one mark off per error
            "set_partial": "mark_off_per_error",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="4", marks=2
    ),
)
