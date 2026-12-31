"""In-scope predicate (F1) for ``content.problems.field_lines_draw``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.field_lines_draw import field_lines_draw
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# the field points away from the positive plate
_AWAY_FROM = {"top": "down", "bottom": "up", "left": "right", "right": "left"}


@in_scope_of(field_lines_draw)
def field_lines_draw_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: two parallel plates, one positive and one negative. The tutee
    draws four field lines with their direction. In scope when the positive plate
    is one of the four sides and the memo has two points, a mark each: the even
    pattern, and an arrow away from the positive plate."""
    positive = instance.params.get("positive")
    if positive not in _AWAY_FROM:
        return [f"no plate at {positive!r}"]
    groups = instance.params.get("points") or []
    if [(len(g["points"]), g["cap"]) for g in groups] != [(1, 1), (1, 1)]:
        return [f"two points, a mark each, got {groups}"]
    pattern, arrow = (g["points"][0].lower() for g in groups)
    problems = []
    if "four" not in pattern or "evenly spaced" not in pattern:
        problems.append(f"point 1 doesn't give the pattern: {pattern!r}")
    said = [w for w in _AWAY_FROM.values() if w in arrow.split("(")[-1].split(")")[0]]
    if said != [_AWAY_FROM[positive]]:
        problems.append(f"the {positive} plate is positive, but the arrow is {said}")
    return problems
