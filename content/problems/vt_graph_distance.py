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

**The draw.** The source's setting only (``ROAD``): t and v are whole numbers,
5 to 30 s and 5 to 30 m/s (the source: 18 s and 14 m/s), the speeds a road
vehicle reaches; the vehicle is one of three. Nothing is rejected: every
triangle has an area. The same family over other settings is
``speed_time_distance``; ``speed_time_journey``, the paper slot's, asks it with the
source's other part on the same graph.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Mapping, Sequence

import sympy

from content.settings import Grid, Setting, pick
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# the source's setting: a road vehicle pulling away
ROAD = Setting("road", {"t": Grid(5, 30), "v": Grid(5, 30)}, {"t": "s", "v": "m/s"})
VEHICLES = ("car", "bus", "train")


def draw_shape(grids: Mapping[str, Grid], rng: random.Random) -> dict:
    """The journey after the asked part, each in whole percent: a further
    speed-up lasting ``rise`` % of t to a top speed of ``top`` % of v, a level
    stretch of ``hold`` % of t, then a stop to rest over ``stop`` % of t (0: the
    graph ends still moving). The speed-up eases in no steeper than the straight
    part, so the top is held to at most 100 + rise / 2 (its starting slope,
    2(top − 100) / rise of v / t, at most 1)."""
    rise = grids["rise"].draw(rng)
    top_grid = grids["top"]
    cap = min(int(top_grid.hi), 100 + rise // 2)
    top = Grid(
        top_grid.lo, cap - (cap - int(top_grid.lo)) % int(top_grid.step), top_grid.step
    ).draw(rng)
    return {
        "rise": rise,
        "top": top,
        "hold": grids["hold"].draw(rng),
        "stop": grids["stop"].draw(rng),
    }


def answers(t: int, v: int) -> dict:
    """The exact distance, ½tv metres."""
    return {"distance": sympy.Rational(t * v, 2)}


def gen_in(
    settings: Sequence[Setting],
    movers: Mapping[str, Sequence[str]],
    shapes: Mapping[str, Mapping[str, Grid]] | None = None,
) -> Callable[[random.Random], dict]:
    """The generator over ``settings``: a setting, its t and v, then what moves
    (``vehicle``, whatever it is), one of ``movers[setting]``; a setting with
    one mover takes nothing more from the rng. With ``shapes``, then the rest of
    the graph's journey (``draw_shape``); without, nothing more is drawn and the
    graph keeps the source's shape."""

    def _gen(rng: random.Random) -> dict:
        setting = pick(settings, rng)
        given = setting.draw(rng)
        names = movers[setting.name]
        vehicle = names[0] if len(names) == 1 else rng.choice(names)
        t, v = given["t"], given["v"]
        shape = draw_shape(shapes[setting.name], rng) if shapes else {}
        return (
            {"setting": setting.name, "t": t, "v": v, "vehicle": vehicle}
            | shape
            | answers(t, v)
        )

    return _gen


vt_graph_distance = Problem(
    id="vt_graph_distance",
    type_id="vt_graph_distance",
    name="Distance from the area under a speed-time graph",
    artifact_type="practice",
    problem_spec=gen_in([ROAD], {"road": VEHICLES}),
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
