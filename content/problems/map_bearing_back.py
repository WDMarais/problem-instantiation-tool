"""
``map_bearing_back`` (Cambridge 0580 2025 Specimen P4 5, 4 marks): a map, drawn
to true size, of two villages P and Q with a north line at each, and its scale
(1 cm to so many km), in words and as a scale bar. Asked, (a) the actual distance
PQ, (b) the bearing of Q from P, measured, and (c) the bearing of P from Q,
worked out.

The method: (a) measure PQ in centimetres and multiply by the scale; (b) put a
protractor's centre on P, zero on the north line, and read clockwise to PQ; (c)
the two bearings of a line differ by 180°, so the back bearing is (b) + 180°.

**Accuracy**, as the source's memo: the distance within a millimetre of
measuring either way (± 0.1 cm, so ± 0.1 × the scale in km, a ``tolerance_key``
since it moves with the scale), and both bearings within 1°. All three are
``numeric_equality``.

**Marks**, all engine-graded: the distance (B1), the bearing (B1) and the back
bearing (B2). The source follows (c) through from the student's own (b); the
engine marks (c) against the drawn bearing, so a student whose (b) is off but
whose (c) adds 180° to it can be given B2 by hand (the memo says so).

**The draw.** The scale is a whole number of kilometres to the centimetre, 1 to
10 (the source: 3). PQ on the map is a whole number of millimetres, 6.0 to
11.0 cm (the source: 11 cm): at least 6 cm so a protractor reads against a
clear line, at most 11 cm so the map, its north lines and scale bar fit across
a printed page. The bearing is whole degrees, 091° to 170°, so Q lies below and
to the right of P, as the source's (119°); at most 170° so the line back from Q
stays 10° clear of Q's own north line, where it is read. Nothing is rejected.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

SCALES = range(1, 11)  # km to the cm
MAP_MM = range(60, 111)  # PQ on the map, 6.0 … 11.0 cm
BEARINGS = range(91, 171)  # Q from P, degrees


def answers(scale: int, map_mm: int, bearing: int) -> dict:
    """The exact answers, and the distance's band (a millimetre of measuring)."""
    return {
        "distance": sympy.Rational(map_mm, 10) * scale,
        "distance_tolerance": sympy.Rational(scale, 10),
        "back": bearing + 180,
    }


def _gen(rng: random.Random) -> dict:
    drawn = {
        "scale": rng.choice(SCALES),
        "map_mm": rng.choice(MAP_MM),
        "bearing": rng.choice(BEARINGS),
    }
    return drawn | answers(**drawn)


map_bearing_back = Problem(
    id="map_bearing_back",
    type_id="map_bearing_back",
    name="Map: an actual distance, a measured bearing and its back bearing",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "distance",
            "tolerance_key": "distance_tolerance",
            "part": "distance",
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "bearing",
            "tolerance": 1,
            "part": "bearing",
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 2,
            "param_key": "back",
            "tolerance": 1,
            "part": "back",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="5", marks=4
    ),
)
