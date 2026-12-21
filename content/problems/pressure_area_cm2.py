"""
``pressure_area_cm2`` (Cambridge 0625 2026 May/June P42 4(b)(iii), 2 marks): a
student of weight W N stands with an area of A cm² in contact with the ground;
asked, the pressure on the ground, in pascals.

The method: the area in square metres, A × 10⁻⁴ m², then p = F / A.

**Accuracy.** The pressure is ``rounded_equality`` to 2 sf, as the mark scheme
answers.

**The source's unit.** The source asks for the pressure and its unit, and its
mark scheme takes 1.4 N/cm² as well as 1.4 × 10⁴ Pa. Units are printed, not
checked, so the number alone could not say which unit was meant: the card asks
for pascals (the cm² to m² conversion), and the paper's slot is a stand-in.

**Marks**, engine-graded as one step: the formula or substitution (C1) and the
answer (A2); a correct answer earns both.

**The draw.** A is 150 to 600 cm² and W 300 to 900 N, in whole numbers (the
source: 380 cm² and 530 N): the soles of a person's shoes and a person's weight.
Nothing is rejected.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

AREAS = range(150, 601)  # cm²
WEIGHTS = range(300, 901)  # N


def _gen(rng: random.Random) -> dict:
    area, weight = rng.choice(AREAS), rng.choice(WEIGHTS)
    area_m2 = sympy.Rational(area, 10_000)
    return {
        "area": area,
        "weight": weight,
        "area_m2": area_m2,
        "pressure": weight / area_m2,
    }


pressure_area_cm2 = Problem(
    id="pressure_area_cm2",
    type_id="pressure_area_cm2",
    name="Pressure from a force over an area in square centimetres",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "rounded_equality",
            "accept": "rounds_to",
            "marks_possible": 2,
            "param_key": "pressure",
            "sf": 2,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0625 2026 May/June P42", question="4(b)(iii)", marks=2
    ),
)
