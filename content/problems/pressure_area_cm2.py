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

**The draw.** The source's setting only (``SHOES``): A is 150 to 600 cm² and W
300 to 900 N, in whole numbers (the source: 380 cm² and 530 N), the soles of a
person's shoes and a person's weight. Nothing is rejected. The same family over
other settings is ``pressure_on_area``; this one is the paper slot's.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence

import sympy

from content.settings import Grid, Setting, pick
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# a square metre in each unit an area may be given in
TO_M2 = {"m²": 1, "cm²": sympy.Rational(1, 10**4), "mm²": sympy.Rational(1, 10**6)}

# the source's setting: a student's weight (N) on the soles of their shoes (cm²)
SHOES = Setting(
    "shoes",
    {"area": Grid(150, 600), "weight": Grid(300, 900)},
    {"area": "cm²", "weight": "N"},
)


def gen_in(settings: Sequence[Setting]) -> Callable[[random.Random], dict]:
    """The generator over ``settings``: a setting, its area and force (named
    ``weight`` whatever pushes), the area in m², then p = F / A."""

    def _gen(rng: random.Random) -> dict:
        setting = pick(settings, rng)
        given = setting.draw(rng)
        area_m2 = given["area"] * TO_M2[setting.units["area"]]
        return {
            "setting": setting.name,
            "area": given["area"],
            "weight": given["weight"],
            "area_m2": area_m2,
            "pressure": given["weight"] / area_m2,
        }

    return _gen


pressure_area_cm2 = Problem(
    id="pressure_area_cm2",
    type_id="pressure_area_cm2",
    name="Pressure from a force over an area in square centimetres",
    artifact_type="practice",
    problem_spec=gen_in([SHOES]),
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
