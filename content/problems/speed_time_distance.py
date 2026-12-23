"""
``speed_time_distance`` (practice on Cambridge 0625 2026 May/June P42 1(a)(ii), 2
marks): a speed-time graph whose first part is a straight line from rest to the
point (t s, v m/s); asked, the distance travelled from time 0 to t.

``vt_graph_distance`` over more settings than the source's: the same generator,
template, graph and marks, the magnitudes of t and v going with what moves. The
paper slot keeps ``vt_graph_distance`` (the source's setting only).

The method: the distance is the area under the graph, here a triangle,
½ × t × v. No setting needs a conversion: every speed is in m/s and every time
in s.

**Accuracy and marks** as ``vt_graph_distance``: ``rounded_equality`` to 2 sf by
0625's rule, one step of 2 marks (C1 and A2).

**The draw.** A setting, uniformly (the user, 2026-12-21), then t and v from its
grids, whole numbers; each range is the situation's real one, a steady rise
standing in for the first seconds of the real one:

- road (the source's): a car, bus or train, 5 to 30 m/s in 5 to 30 s;
- cyclist: 4 to 10 m/s in 5 to 25 s (an average of about 0.2 to 2 m/s²; traffic
  studies measure 0.2 to 0.5 m/s² for commuters, design guides up to 1.2);
- sprinter: 7 to 11 m/s in 3 to 6 s (radar studies of sprinters: about 9.5 m/s
  reached at 5 s, elite top speeds near 12 m/s);
- cheetah: 15 to 25 m/s in 2 to 5 s (collar studies of wild hunts: top speeds
  near 26 m/s and the highest accelerations measured in a land mammal);
- aircraft: 60 to 85 m/s in 25 to 45 s on the runway (airliners rotate at about
  140 to 160 knots, 70 to 80 m/s; the roll time is an estimate from those).

The rest of the graph, after the marked point, goes with the setting too
(``SHAPES``): a further speed-up to a top speed, a level stretch and a stop, each
drawn in percent of t and v, so no two graphs share a shape. It is never asked
about: reading only the part the question needs is the point. The aircraft's
graph ends at lift-off, still speeding up. The paper's family draws none of this
and keeps the source's shape.

Nothing is rejected.
"""

from __future__ import annotations

from content.problems.vt_graph_distance import ROAD, VEHICLES, gen_in
from content.problems.vt_graph_distance import vt_graph_distance as _source
from content.settings import Grid, Setting
from problem_instantiation_tool.schemas import Problem


def _speeds(name: str, t: tuple[int, int], v: tuple[int, int]) -> Setting:
    return Setting(name, {"t": Grid(*t), "v": Grid(*v)}, {"t": "s", "v": "m/s"})


CYCLIST = _speeds("cyclist", (5, 25), (4, 10))
SPRINTER = _speeds("sprinter", (3, 6), (7, 11))
CHEETAH = _speeds("cheetah", (2, 5), (15, 25))
AIRCRAFT = _speeds("aircraft", (25, 45), (60, 85))
SETTINGS = (ROAD, CYCLIST, SPRINTER, CHEETAH, AIRCRAFT)

# what moves in each setting: the card's noun
MOVERS = {
    "road": VEHICLES,
    "cyclist": ("cyclist",),
    "sprinter": ("sprinter",),
    "cheetah": ("cheetah",),
    "aircraft": ("aircraft",),
}


def _shape(rise, top, hold, stop) -> dict[str, Grid]:
    return {
        "rise": Grid(*rise),
        "top": Grid(*top),
        "hold": Grid(*hold),
        "stop": Grid(*stop),
    }


# the rest of each journey, in percent of t and v (``draw_shape``): its look
# goes with what moves, and only the straight first part is asked about
SHAPES = {
    # pulls away, eases up to a cruising speed, then stops (the source's shape
    # is 60, 130, 70, 70)
    "road": _shape((30, 90, 10), (110, 140, 5), (30, 120, 10), (40, 100, 10)),
    # a gentle speed-up, a long cruise, then braking
    "cyclist": _shape((20, 60, 10), (105, 120, 5), (60, 200, 10), (30, 80, 10)),
    # on to top speed, held through the race, a slow run-down past the line
    "sprinter": _shape((20, 60, 10), (105, 125, 5), (50, 150, 10), (60, 150, 10)),
    # a short burst to its peak, barely held, then a hard stop
    "cheetah": _shape((10, 40, 10), (105, 115, 5), (0, 30, 10), (30, 80, 10)),
    # still speeding up when the graph ends, at lift-off
    "aircraft": _shape((30, 60, 10), (110, 130, 5), (0, 0), (0, 0)),
}


speed_time_distance = Problem(
    id="speed_time_distance",
    type_id="speed_time_distance",
    name="Distance under a speed-time graph, in several settings",
    artifact_type="practice",
    problem_spec=gen_in(SETTINGS, MOVERS, SHAPES),
    verifier_spec=_source.verifier_spec,
    corpus_anchor=_source.corpus_anchor,
)
