"""
``speed_time_decelerate`` (Cambridge 0580 2025 Specimen P4 9): a speed-time graph
of part of a journey, a constant speed ``v`` m/s for ``t1`` seconds and then a
constant deceleration to rest at ``t2`` seconds; (a) the deceleration, (b) the
total distance.

The method: (a) the deceleration is the gradient's size on the sloping part,
``v / (t2 - t1)``; (b) the distance is the area under the graph, a rectangle
``v * t1`` and a triangle ``(t2 - t1) * v / 2``. The source's (b) is M1 for an area
and A1 for the total; the engine takes the rectangle as the method step, and a
correct total earns its M1 with it (Cambridge's full marks for a correct answer).

The draw: ``v`` is an integer 4 to 20 m/s, ``t1`` 5 to 20 s and the slowing-down
time ``t2 - t1`` 2 to 8 s. The deceleration is a fraction at its natural rate (the
source's is 8/3), given exactly; a decimal to 3 sf passes the verifier's decimal
fallback. ``v * (t2 - t1)`` is kept even so the distance is a whole number of
metres, as in the source: a half would bring decimals into the family, which is
the user's call. The vehicle is one of four.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

SPEEDS = range(4, 21)
CRUISE = range(5, 21)
SLOWING = range(2, 9)
VEHICLES = ("car", "bus", "train", "motorbike")


def _gen(rng: random.Random) -> dict:
    while True:
        v = rng.choice(SPEEDS)
        t1 = rng.choice(CRUISE)
        slow = rng.choice(SLOWING)
        if v * slow % 2 == 0:  # a whole distance, as in the source
            break
    cruise = v * t1
    return {
        "v": v,
        "t1": t1,
        "t2": t1 + slow,
        "vehicle": rng.choice(VEHICLES),
        "decel": sympy.Rational(v, slow),
        "cruise": sympy.Integer(cruise),
        "slowing": sympy.Integer(v * slow // 2),
        "distance": sympy.Integer(cruise + v * slow // 2),
    }


speed_time_decelerate = Problem(
    id="speed_time_decelerate",
    type_id="speed_time_decelerate",
    name="Read a deceleration and a distance off a speed-time graph",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "decel",
            "part": "decel",
        },
        {
            # M1: an area, the rectangle under the constant speed
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "cruise",
            "part": "distance",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "distance",
            "part": "distance",
            "implies_earlier": True,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="9", marks=3
    ),
)
