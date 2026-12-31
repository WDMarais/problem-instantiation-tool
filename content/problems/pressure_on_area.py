"""
``pressure_on_area`` (practice on Cambridge 0625 2026 May/June P42 4(b)(iii), 2
marks): something of weight W N (or a push of F N) acts on an area A, given in the
setting's own unit (cm², m² or mm²); asked, the pressure, in pascals.

``pressure_area_cm2`` over more settings than the source's: the same generator,
template and marks, the givens' magnitudes and the area's unit going with the
setting. The paper slot keeps ``pressure_area_cm2`` (the source's setting only).

The method: the area in square metres where it is given in cm² or mm² (A × 10⁻⁴
or A × 10⁻⁶ m²; none where it is in m²), then p = F / A.

**Accuracy and marks** as ``pressure_area_cm2``: ``rounded_equality`` to 2 sf by
0625's rule, one step of 2 marks (C1 and A2).

**The draw.** A setting, uniformly (the user, 2026-12-21), then each given from
its grid; each range is the situation's real one:

- shoes (the source's): 300 to 900 N on 150 to 600 cm², whole numbers;
- skis: a skier of 500 to 1000 N (steps of 10) on 0.25 to 0.40 m² of ski (two skis
  of about 1.7 m by 9 cm);
- car tyres: a car of 8000 to 20 000 N (a mass of 0.8 to 2 t; steps of 100) on
  600 to 1000 cm² of tyre (four contact patches of 150 to 250 cm², tyre makers'
  figures; steps of 10);
- elephant: 30 000 to 60 000 N (3 to 6 t; steps of 1000) on 0.30 to 0.60 m² of
  four feet (from measured contact areas: a front foot of about 950 cm² at
  3.3 t, larger in the heaviest);
- drawing pin: a thumb's push of 10 to 50 N on a point of 0.010 to 0.050 mm²
  (the textbook point is 0.01 mm²; steps of 0.001).

The weight and the area are drawn independently, so a draw may pair a light car
with its largest tyres; the pressure stays within a factor of two or so of a
real one.

Nothing is rejected.
"""

from __future__ import annotations

from content.problems.pressure_area_cm2 import SHOES, gen_in, pressure_area_cm2
from content.settings import Grid, Setting
from problem_instantiation_tool.schemas import Problem

SKIS = Setting(
    "skis",
    {"area": Grid("0.25", "0.40", "0.01"), "weight": Grid(500, 1000, 10)},
    {"area": "m²", "weight": "N"},
)
CAR_TYRES = Setting(
    "car tyres",
    {"area": Grid(600, 1000, 10), "weight": Grid(8000, 20_000, 100)},
    {"area": "cm²", "weight": "N"},
)
ELEPHANT = Setting(
    "elephant",
    {"area": Grid("0.30", "0.60", "0.01"), "weight": Grid(30_000, 60_000, 1000)},
    {"area": "m²", "weight": "N"},
)
DRAWING_PIN = Setting(
    "drawing pin",
    {"area": Grid("0.010", "0.050", "0.001"), "weight": Grid(10, 50)},
    {"area": "mm²", "weight": "N"},
)
SETTINGS = (SHOES, SKIS, CAR_TYRES, ELEPHANT, DRAWING_PIN)


pressure_on_area = Problem(
    id="pressure_on_area",
    type_id="pressure_on_area",
    name="Pressure from a force on an area, in several settings",
    artifact_type="practice",
    problem_spec=gen_in(SETTINGS),
    verifier_spec=[  # in pascals, so the number alone
        {
            "kind": "rounded_equality",
            "accept": "rounds_to",
            "marks_possible": 2,
            "param_key": "pressure",
            "sf": 2,
        },
    ],
    corpus_anchor=pressure_area_cm2.corpus_anchor,
)
