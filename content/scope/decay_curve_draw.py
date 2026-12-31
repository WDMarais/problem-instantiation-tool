"""In-scope predicate (F1) for ``content.problems.decay_curve_draw``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

import re

from content.problems.decay_curve_draw import decay_curve_draw
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


def _numbers(text: str) -> list[float]:
    """The numbers a point prints, each in its own ``$…$``."""
    return [float(m.replace(r"\,", "")) for m in re.findall(r"\$([^$]+)\$", text)]


@in_scope_of(decay_curve_draw)
def decay_curve_draw_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a starting mass, a half-life and the end of the time axis. In
    scope when all three are positive, two half-lives fit on the axis, and the
    memo's three points, a mark each, give the start, the axis never reached, and
    pairs that each lie on the curve (mass times two per half-life passed is the
    start)."""
    p = instance.params
    mass, half_life, span = p.get("mass"), p.get("half_life"), p.get("span")
    if not all(isinstance(v, int) and v > 0 for v in (mass, half_life, span)):
        return [f"not positive whole numbers: {mass!r}, {half_life!r}, {span!r}"]
    problems = []
    if span <= 2 * half_life:
        problems.append(f"two half-lives of {half_life} don't fit in {span}")
    groups = p.get("points") or []
    if [(g.get("cap"), len(g.get("points", ()))) for g in groups] != [(1, 1)] * 3:
        return [*problems, "not three points of one mark each"]
    start, axis, pair = (str(g["points"][0]) for g in groups)
    if _numbers(start) != [mass]:
        problems.append(f"the first point doesn't start at {mass}: {start!r}")
    if "never reaches the time axis" not in axis:
        problems.append(f"the second point isn't about the time axis: {axis!r}")
    values = _numbers(pair)
    if len(values) != 4:
        return [*problems, f"the third point isn't two pairs: {pair!r}"]
    for left, years in (values[:2], values[2:]):
        if abs(left * 2 ** (years / half_life) - mass) > 1e-9:
            problems.append(f"{left} at {years} years is not on the curve")
    return problems
