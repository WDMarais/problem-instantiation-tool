"""
``bounds_greatest_speed`` (Cambridge 0580 2025 Specimen P4 23, 3 marks): a walk's
distance, to the nearest 100 m, and its time, to the nearest minute; asked, the
greatest possible average speed in km/h.

The method: the greatest speed is the greatest distance over the least time, so
the upper bound of the distance (d + 0.05 km) over the lower bound of the time
(t − 0.5 minutes, divided by 60 for hours).

**Accuracy.** The speed is ``rounded_equality`` to 3 sf, Cambridge's default; it
is exact (a fraction) and sometimes exact to 3 sf (the source's 3.6). The upper
bound of the distance is exact.

**Marks**, all engine-graded: the upper bound of the distance (B1; the source
gives it for either bound, and the engine asks for the distance's), then the
speed (M1 and A1 as one step, ``implies_earlier``: a correct speed earns the B1).

**The draw.** The distance is 2.0 to 15.0 km to 1 decimal place (the source:
7.9 km); the time is a whole number of minutes for a walking pace of 3 to 6 km/h,
so k tenths of a kilometre take k to 2k minutes (the source: 133 minutes). The
pace keeps the walk a walk; nothing is rejected.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

DISTANCE_TENTHS = range(20, 151)  # 2.0 … 15.0 km


def answers(distance: sympy.Rational, minutes: int) -> dict:
    """The exact answers: the upper bound of the distance (km), the lower bound
    of the time (minutes) and the greatest average speed (km/h)."""
    distance_upper = distance + sympy.Rational(1, 20)
    minutes_lower = minutes - sympy.Rational(1, 2)
    return {
        "distance_upper": distance_upper,
        "minutes_lower": minutes_lower,
        "speed": distance_upper / (minutes_lower / 60),
    }


def _gen(rng: random.Random) -> dict:
    tenths = rng.choice(DISTANCE_TENTHS)
    distance = sympy.Rational(tenths, 10)
    minutes = rng.choice(range(tenths, 2 * tenths + 1))
    return {"distance": distance, "minutes": minutes} | answers(distance, minutes)


bounds_greatest_speed = Problem(
    id="bounds_greatest_speed",
    type_id="bounds_greatest_speed",
    name="Bounds: the greatest possible average speed",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "distance_upper",
        },
        {
            "kind": "rounded_equality",
            "marks_possible": 2,
            "param_key": "speed",
            "sf": 3,
            "implies_earlier": True,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="23", marks=3
    ),
)
