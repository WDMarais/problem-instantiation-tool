"""
``rocket_resultant_acceleration`` (Cambridge 0625 2026 May/June P42 2(a)(ii), 3
marks): a rocket of mass m kg (in standard form) leaves the ground with a force
F N from its engines; asked, its initial acceleration. g = 9.8 N/kg, as the
paper prints it.

The method: the resultant force is the engines' force less the weight,
F − mg; then a = (F − mg) / m.

**Accuracy.** The resultant force is exact (a whole number of newtons); the
acceleration is ``rounded_equality`` to 2 sf, as the mark scheme answers.

**Marks**, all engine-graded: the resultant force (C1), then the acceleration
(A3 less that C1, so 2), carried forward from the student's own resultant force
(ecf) and ``implies_earlier``: a correct acceleration earns all three.

**The draw.** m is 1.0 × 10⁴ to 9.9 × 10⁴ kg and F 1.0 × 10⁵ to 9.9 × 10⁵ N,
each to 2 sf (the source: 1.5 × 10⁴ kg and 1.9 × 10⁵ N). A force no greater than
the weight does not lift the rocket off the ground, which makes the question
ill-posed: those draws are rejected. Everything else is kept, a slow lift-off
included.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

G = sympy.Rational(98, 10)  # N/kg, as the paper prints it
MASS_HUNDREDS = range(100, 991, 10)  # 1.0 × 10⁴ … 9.9 × 10⁴ kg, in hundreds of kg
FORCE_TEN_THOUSANDS = range(10, 100)  # 1.0 × 10⁵ … 9.9 × 10⁵ N


def answers(m: int, force: int) -> dict:
    """The exact resultant force (N) and acceleration (m/s²)."""
    resultant = force - G * m
    return {"resultant": resultant, "a": resultant / m}


def _gen(rng: random.Random) -> dict:
    while True:
        m = rng.choice(MASS_HUNDREDS) * 100
        force = rng.choice(FORCE_TEN_THOUSANDS) * 10_000
        if force > G * m:  # it lifts off
            return {"m": m, "force": force} | answers(m, force)


rocket_resultant_acceleration = Problem(
    id="rocket_resultant_acceleration",
    type_id="rocket_resultant_acceleration",
    name="A rocket's acceleration from its force and weight",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "resultant",
        },
        {
            "kind": "rounded_equality",
            "accept": "rounds_to",
            "marks_possible": 2,
            "param_key": "a",
            "sf": 2,
            "depends_on": [0],
            "symbolic_expr": "step0_result / m",
            "implies_earlier": True,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0625 2026 May/June P42", question="2(a)(ii)", marks=3
    ),
)
