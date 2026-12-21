"""
``vt_graph_distance`` (Cambridge 0625 2026 May/June P42 1(a)(ii), 2 marks): a
speed-time graph of a journey whose first part is a straight line from rest to
the point (t s, v m/s); asked, the distance travelled from time 0 to t.

The method: the distance is the area under the graph, here a triangle,
½ × t × v.

**Accuracy.** The distance is ``rounded_equality`` to 2 sf, as the mark scheme
answers (its 126 m is marked 130); the exact value passes too.

**Marks**, engine-graded as one step: the area or its substitution (C1) and the
answer (A2); a correct answer earns both.

**The draw.** t and v are whole numbers, 5 to 30 s and 5 to 30 m/s (the source:
18 s and 14 m/s), the speeds a road vehicle reaches; the vehicle is one of
three. Nothing is rejected: every triangle has an area.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

TIMES = range(5, 31)
SPEEDS = range(5, 31)
VEHICLES = ("car", "bus", "train")


def answers(t: int, v: int) -> dict:
    """The exact distance, ½tv metres."""
    return {"distance": sympy.Rational(t * v, 2)}


def _gen(rng: random.Random) -> dict:
    t, v = rng.choice(TIMES), rng.choice(SPEEDS)
    return {"t": t, "v": v, "vehicle": rng.choice(VEHICLES)} | answers(t, v)


vt_graph_distance = Problem(
    id="vt_graph_distance",
    type_id="vt_graph_distance",
    name="Distance from the area under a speed-time graph",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "rounded_equality",
            "accept": "rounds_to",
            "marks_possible": 2,
            "param_key": "distance",
            "sf": 2,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0625 2026 May/June P42", question="1(a)(ii)", marks=2
    ),
)
