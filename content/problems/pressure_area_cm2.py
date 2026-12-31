"""
``pressure_area_cm2`` (Cambridge 0625 2026 May/June P42 4(b)(iii), 2 marks): a
student of weight W N stands with an area of A cm² in contact with the ground;
asked, the pressure on the ground and its unit.

The method: p = F / A, in N/cm² as the givens come; or the area in square metres
first, A × 10⁻⁴ m², for pascals.

**The answer** is a number with a unit picked from a list (the verifier's
``quantity``), right in any unit of pressure offered: the source's mark scheme takes
1.4 N/cm² and 1.4 × 10⁴ Pa or N/m². The number is to 2 sf, judged in the unit picked.

**Marks**, engine-graded as one step: both for a right number with its unit (A2);
one for the right figures with the wrong unit, no unit or the wrong power of ten,
which only the right formula gives (C1; the scheme takes an area out by a power of
ten there).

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


# the units offered: pressures, and the near misses of a force and a force per length
UNITS = ("Pa", "kPa", "N/m²", "N/cm²", "N", "N/cm")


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
            "kind": "quantity",
            "accept": "rounds_to",
            "marks_possible": 2,
            "figures_marks": 1,
            "param_key": "pressure",
            "unit": "Pa",
            "units": UNITS,
            "sf": 2,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0625 2026 May/June P42", question="4(b)(iii)", marks=2
    ),
)
