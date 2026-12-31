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


def curve_reasons(instance: ProblemInstance) -> list[str]:
    """What is wrong with a decay curve's givens and points, in any setting: the
    starting amount, half-life and end of the time axis are positive, two half-lives
    fit on the axis, and the memo's three points, a mark each, give the start, the
    axis never reached, and pairs that each lie on the curve (what is left times two
    per half-life passed is the start)."""
    p = instance.params
    try:
        amount, half_life, span = (float(p[k]) for k in ("amount", "half_life", "span"))
    except (KeyError, TypeError) as exc:
        return [f"a given is missing or not a number: {exc}"]
    if min(amount, half_life, span) <= 0:
        return [f"not positive: {amount}, {half_life}, {span}"]
    problems = []
    if span <= 2 * half_life:
        problems.append(f"two half-lives of {half_life} don't fit in {span}")
    groups = p.get("points") or []
    if [(g.get("cap"), len(g.get("points", ()))) for g in groups] != [(1, 1)] * 3:
        return [*problems, "not three points of one mark each"]
    start, axis, pair = (str(g["points"][0]) for g in groups)
    if _numbers(start) != [amount]:
        problems.append(f"the first point doesn't start at {amount}: {start!r}")
    if "never reaches the time axis" not in axis:
        problems.append(f"the second point isn't about the time axis: {axis!r}")
    values = _numbers(pair)
    if len(values) != 4:
        return [*problems, f"the third point isn't two pairs: {pair!r}"]
    for left, time in (values[:2], values[2:]):
        if abs(left * 2 ** (time / half_life) - amount) > 1e-9:
            problems.append(f"{left} at {time} is not on the curve")
    return problems


@in_scope_of(decay_curve_draw)
def decay_curve_draw_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a tree's mass of carbon-14, its half-life and the end of the time
    axis. In scope when the curve is well posed (``curve_reasons``) and the setting
    is the source's, with carbon-14's half-life."""
    p = instance.params
    problems = curve_reasons(instance)
    if (p.get("setting"), p.get("half_life")) != ("tree", 5700):
        problems.append(f"not carbon-14 in a tree: {p.get('setting')!r}")
    return problems
