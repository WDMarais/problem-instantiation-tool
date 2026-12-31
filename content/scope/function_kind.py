"""In-scope predicate (F1) for ``content.problems.function_kind``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.function_kind import function_kind
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

_ONE = ("a one-to-one function", "a function")
_MANY = ("a many-to-one function", "not a function")
# shape → what it is, whether its inverse is a function, and which way it goes the right
# way up and the right way round (+1 rises, −1 falls, 0 neither)
_KNOWN = {
    "line": (*_ONE, 1),
    "half_parabola": (*_ONE, 1),
    "exponential": (*_ONE, 1),
    "logarithm": (*_ONE, 1),
    "cubic_no_turn": (*_ONE, 1),
    "hyperbola": (*_ONE, -1),  # on each branch
    "parabola": (*_MANY, 0),
    "cubic_turns": (*_MANY, 0),
    "horizontal": (*_MANY, 0),
    "sideways_parabola": ("not a function", "a function", 0),
    "vertical": ("not a function", "a function", 0),
    "circle": ("not a function", "not a function", 0),
}
_WAY = {1: "increasing", -1: "decreasing", 0: "neither"}


@in_scope_of(function_kind)
def function_kind_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a known shape about (h; k), perhaps turned over, and three blanks. In
    scope when it sits inside the figure, a straight line is not drawn over an axis, and
    each blank offers different options and accepts the one that is true of the shape.
    """
    p = instance.params
    shape, h, k = p["shape"], p["h"], p["k"]
    if shape not in _KNOWN:
        return [f"no shape {shape}"]
    reasons = []
    if max(abs(h), abs(k)) > 2 or {abs(p["up"]), abs(p["right"])} != {1}:
        reasons.append("the shape is off the figure or stretched")
    if (shape == "vertical" and h == 0) or (shape == "horizontal" and k == 0):
        reasons.append("the line is drawn over an axis")
    kind, inverse, way = _KNOWN[shape]
    if (p["up"] < 0) != (p["right"] < 0):  # turned over one way, not both
        way = -way
    want = [kind, inverse, _WAY[way]]
    if [b["accepted"] for b in p["blanks"]] != [[w] for w in want]:
        reasons.append(f"the blanks do not accept {want}")
    for blank in p["blanks"]:
        if len(set(blank["options"])) != len(blank["options"]) or blank.get("multi"):
            reasons.append("a blank is not a choice of one")
    return reasons
