"""
``hubble_recession_speed`` (Cambridge 0625 2026 May/June P42 11(c)(ii), 2 marks):
a galaxy d light-years away (in standard form), and the Hubble constant
H₀ = 2.2 × 10⁻¹⁸ per second; asked, the galaxy's speed away from the Earth, in m/s.

The method: the distance in metres, d × 9.5 × 10¹⁵ m, then v = H₀d.

**The light-year.** The source expects 1 light-year = 9.5 × 10¹⁵ m from memory
(the mark scheme's substitution uses it). The card prints it, so every student
works from the same number and the answer has one value: a harmless extra.

**Accuracy.** The speed is ``rounded_equality`` to 2 sf, as the mark scheme
answers.

**Marks**, engine-graded as one step: the formula or substitution (C1) and the
answer (A2); a correct answer earns both.

**The draw.** d is 1.0 × 10⁶ to 9.9 × 10⁹ light-years to 2 sf (the source:
1.6 × 10⁸): from the nearest large galaxies to some of the farthest seen, every
speed below light's. H₀ is the syllabus's value, 2.2 × 10⁻¹⁸ per second. Nothing
is rejected.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

H0 = sympy.Rational(22, 10) * sympy.Rational(1, 10**18)  # per second
LIGHT_YEAR = sympy.Rational(95, 10) * 10**15  # m
MANTISSA_TENTHS = range(10, 100)  # 1.0 … 9.9
EXPONENTS = (6, 7, 8, 9)


def _gen(rng: random.Random) -> dict:
    mantissa = sympy.Rational(rng.choice(MANTISSA_TENTHS), 10)
    exponent = rng.choice(EXPONENTS)
    d = mantissa * 10**exponent
    metres = d * LIGHT_YEAR
    return {
        "mantissa": mantissa,
        "exponent": exponent,
        "metres": metres,
        "speed": H0 * metres,
    }


hubble_recession_speed = Problem(
    id="hubble_recession_speed",
    type_id="hubble_recession_speed",
    name="A galaxy's recession speed by Hubble's law",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "rounded_equality",
            "accept": "rounds_to",
            "marks_possible": 2,
            "param_key": "speed",
            "sf": 2,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0625 2026 May/June P42", question="11(c)(ii)", marks=2
    ),
)
