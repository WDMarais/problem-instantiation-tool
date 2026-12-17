"""
``quadrilateral_two_triangles`` (Cambridge 0580 2025 Specimen P4 13, 9 marks): a
quadrilateral ABCD made of two triangles on the diagonal AC. ABC has its right
angle at B, with AB and BC given; ACD has AD and the angle DAC given, with D on
the far side of AC from B. Three parts on the one stem:

    angle     angle BAC                                                       (2)
    diagonal  BD                                                              (4)
    distance  the shortest distance from D to AC                              (3)

The method: (a) tan BAC = BC / AB; (b) angle BAD = DAC + BAC, then the cosine rule
in triangle ABD for BD² and BD; (c) the shortest distance is the perpendicular
from D to AC, AD sin DAC.

**Accuracy.** None of the three answers is exact in general, and Cambridge's rule
decides the form (0580's front page: 3 significant figures, angles in degrees to
1 decimal place). Each answer step is ``rounded_equality``, holding the exact value
and grading it as the mark scheme does: the rounded value, or a value one figure
further either side of the truth (49.4 or 49.39 to 49.40). An exact form typed
(a surd, a fraction) is the true value and passes.

**Marks**, all engine-graded, with Cambridge's "a correct answer earns full marks"
through ``implies_earlier``:

    angle     tan BAC as BC / AB (M1); the angle to 1 dp (A1)
    diagonal  angle BAD to 1 dp (B1); BD², 3 sf (M2: the cosine rule evaluated,
              the source's alternative route gives a mark for BD² itself); BD,
              3 sf (A1)
    distance  the distance, 3 sf (M2 and A1 as one step: the method has no
              number of its own to check before the answer)

The source's B1 is "62 + their (a)", a follow-through; the engine checks the
angle against the true BAC, so a wrong (a) loses the B1 here too.

**The draw.** AB, BC and AD are whole centimetres from 5 to 20, the angle DAC a
whole number of degrees from 20 to 80 (the source: 12, 14, 15 and 62°). Angle BAD
is then under 170°, so ABCD is a quadrilateral with BD across it; the corner at C
may be reflex, at its natural rate. Coincidences (AB = BC, an exact distance at
DAC = 30°) stay at their natural rate.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

SIDES = range(5, 21)
ANGLES = range(20, 81)


def _deg(x: sympy.Expr) -> sympy.Expr:
    """``x`` degrees in radians, exactly."""
    return x * sympy.pi / 180


def answers(ab: int, bc: int, ad: int, dac: int) -> dict:
    """The exact answers for a draw: tan BAC, BAC and BAD in degrees, BD², BD and
    the distance from D to AC."""
    tan_bac = sympy.Rational(bc, ab)
    bac = sympy.atan(tan_bac) * 180 / sympy.pi
    bad = bac + dac
    bd2 = ab**2 + ad**2 - 2 * ab * ad * sympy.cos(_deg(bad))
    return {
        "tan_bac": tan_bac,
        "bac": bac,
        "bad": bad,
        "bd2": bd2,
        "bd": sympy.sqrt(bd2),
        "distance": ad * sympy.sin(_deg(sympy.Integer(dac))),
    }


def _gen(rng: random.Random) -> dict:
    ab, bc, ad = (rng.choice(SIDES) for _ in range(3))
    dac = rng.choice(ANGLES)
    return {"ab": ab, "bc": bc, "ad": ad, "dac": dac} | answers(ab, bc, ad, dac)


def _step(key: str, part: str, marks: int = 1, **extra) -> dict:
    kind = "rounded_equality" if {"sf", "dp"} & set(extra) else "symbolic_equality"
    return {
        "kind": kind,
        "marks_possible": marks,
        "param_key": key,
        "part": part,
    } | extra


quadrilateral_two_triangles = Problem(
    id="quadrilateral_two_triangles",
    type_id="quadrilateral_two_triangles",
    name="Two triangles on a diagonal: an angle, the other diagonal, a distance",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("tan_bac", "angle"),
        _step("bac", "angle", dp=1, implies_earlier=True),
        _step("bad", "diagonal", dp=1),
        _step("bd2", "diagonal", 2, sf=3),
        _step("bd", "diagonal", sf=3, implies_earlier=True),
        _step("distance", "distance", 3, sf=3),
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="13", marks=9
    ),
)
