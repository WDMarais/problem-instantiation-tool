"""In-scope predicates (F1) for the problems in
``content.problems.poster_margins``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.poster_margins import poster_margins
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(poster_margins)
def poster_margins_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a printed rectangle ABCD of area P cm² with AD = x cm, a cm from
    the left and right edges of the page and b cm from the top and bottom, AD across
    or down the page. The tutee shows the page's area as a function of x and finds
    the x that minimises it. In scope when P, a and b are positive whole numbers and
    AD runs across or down: the page's area is (x + 2h)(P/x + 2v) for h the margin
    at AD's ends, least at x = √(hP/v), which is then real and positive (asked to
    one decimal place when it is not whole) — checked independently of the
    generator."""
    g = instance.params
    area, a, b, direction = g["area"], g["a"], g["b"], g["direction"]
    if not all(isinstance(n, int) and n > 0 for n in (area, a, b)):
        return [f"area {area} and margins {a}, {b} are not positive whole numbers"]
    if direction not in ("across", "down"):
        return [f"AD runs {direction!r}, not across or down"]
    return []
