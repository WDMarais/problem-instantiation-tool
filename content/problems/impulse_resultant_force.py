"""
``impulse_resultant_force`` (Cambridge 0625 2026 May/June P42 4(b)(i), 2 marks):
a student of mass m kg lands at v m/s and comes to rest t s after touching the
ground; asked, the resultant force on the student.

The method: the force is the change of momentum over the time,
F = Δp / t = mv / t.

**Accuracy.** The force is ``rounded_equality`` to 2 sf, as the mark scheme
answers.

**Marks**, engine-graded as one step: the formula or substitution (C1) and the
answer (A2); a correct answer earns both.

**The draw.** m is 40 to 90 kg in whole kilograms, v 1.0 to 9.9 m/s to 2 sf and t
0.10 to 0.99 s to 2 sf (the source: 55 kg, 4.6 m/s, 0.95 s): a landing from a
jump. Nothing is rejected.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

MASSES = range(40, 91)
SPEED_TENTHS = range(10, 100)  # 1.0 … 9.9 m/s
TIME_HUNDREDTHS = range(10, 100)  # 0.10 … 0.99 s


def _gen(rng: random.Random) -> dict:
    m = rng.choice(MASSES)
    v = sympy.Rational(rng.choice(SPEED_TENTHS), 10)
    t = sympy.Rational(rng.choice(TIME_HUNDREDTHS), 100)
    return {"m": m, "v": v, "t": t, "force": m * v / t}


impulse_resultant_force = Problem(
    id="impulse_resultant_force",
    type_id="impulse_resultant_force",
    name="The force from a change of momentum and its time",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "rounded_equality",
            "accept": "rounds_to",
            "marks_possible": 2,
            "param_key": "force",
            "sf": 2,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0625 2026 May/June P42", question="4(b)(i)", marks=2
    ),
)
