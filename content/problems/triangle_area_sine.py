"""
``triangle_area_sine`` (Cambridge 0580 2025 Specimen P4 17, 2 marks): a triangle
drawn with two sides, a cm and b cm, and the angle x° between them; its area is
given, and sin x is asked.

The method: the area rule, ½ab sin x = area, rearranged for sin x = 2·area / ab.

**Accuracy.** sin x is ``rounded_equality`` to 3 sf, Cambridge's default; the
value is exact (a fraction) and sometimes exact to 3 sf (0.5).

**Marks**, all engine-graded as one step: the area rule set up (M1) and sin x
(A1); a correct sin x earns both.

**The draw.** The sides are whole centimetres, 5 to 20 each (the source: 13 and
18); they may be equal. The area is a whole number of cm² from 1 up to ½ab, the
most a triangle with those sides can have, so 0 < sin x ≤ 1 (the source: 50).
sin x = 1 (a right angle) is well-posed and kept at its natural rate. The figure
is not to scale, so no area is too small to draw; nothing is rejected.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

SIDES = range(5, 21)


def answers(a: int, b: int, area: int) -> dict:
    """The exact answer: sin x = 2·area / ab."""
    return {"sin_x": sympy.Rational(2 * area, a * b)}


def _gen(rng: random.Random) -> dict:
    a, b = rng.choice(SIDES), rng.choice(SIDES)
    area = rng.randint(1, a * b // 2)
    return {"a": a, "b": b, "area": area} | answers(a, b, area)


triangle_area_sine = Problem(
    id="triangle_area_sine",
    type_id="triangle_area_sine",
    name="Area of a triangle: sin of the included angle from the area",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "rounded_equality",
            "marks_possible": 2,
            "param_key": "sin_x",
            "sf": 3,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="17", marks=2
    ),
)
