"""
Steps for telling what kind of relation a graph shows, as an op catalogue (``OPS``).

A graph is a tuple of arcs, the runs it splits into where it turns or breaks. An arc is
``{"x": Interval, "y": Interval, "way": way}``: the x- and y-values it runs over, and
whether it goes ``"up"`` or ``"down"`` from left to right, or is ``"flat"`` or
``"upright"``. On one arc that goes up or down each x has one y and each y one x, so a
vertical or horizontal line meets the graph twice only where two arcs share values.
"""

from __future__ import annotations

from itertools import combinations

from problem_instantiation_tool.model import Op

# the most often a line across the graph meets it
ONCE, MORE = "once", "more than once"


def _share(arcs: tuple, axis: str) -> bool:
    """Whether two arcs run over some of the same values (one shared end is a turning
    point, not two points)."""
    return any((a[axis] & b[axis]).measure > 0 for a, b in combinations(arcs, 2))


def vertical_line_test(arcs: tuple) -> str:
    """The most often a vertical line meets the graph."""
    twice = _share(arcs, "x") or any(a["way"] == "upright" for a in arcs)
    return MORE if twice else ONCE


def horizontal_line_test(arcs: tuple) -> str:
    """The most often a horizontal line meets the graph."""
    twice = _share(arcs, "y") or any(a["way"] == "flat" for a in arcs)
    return MORE if twice else ONCE


def kind_of(vertical: str, horizontal: str) -> str:
    """What the two line tests make of the graph."""
    if vertical == MORE:
        return "not a function"
    return f"a {'one-to-one' if horizontal == ONCE else 'many-to-one'} function"


def inverse_kind(horizontal: str) -> str:
    """Swapping x and y turns horizontal lines into vertical ones, so the inverse passes
    the vertical line test when the graph passes the horizontal one."""
    return "a function" if horizontal == ONCE else "not a function"


def direction(arcs: tuple) -> str:
    """Whether every arc goes the same way from left to right."""
    ways = {a["way"] for a in arcs}
    return {("up",): "increasing", ("down",): "decreasing"}.get(tuple(ways), "neither")


OPS: dict[str, Op] = {
    "vertical_line_test": lambda arcs: (vertical_line_test(arcs),),
    "horizontal_line_test": lambda arcs: (horizontal_line_test(arcs),),
    "kind_of": lambda vertical, horizontal: (kind_of(vertical, horizontal),),
    "inverse_kind": lambda horizontal: (inverse_kind(horizontal),),
    "direction": lambda arcs: (direction(arcs),),
}
