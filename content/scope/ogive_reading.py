"""In-scope predicates (F1) for the problems in
``content.problems.ogive_reading``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

from content.problems.ogive_reading import ogive_reading
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance


@in_scope_of(ogive_reading)
def ogive_reading_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: an ogive (its plotted points) of n waiting times, the shortest
    and longest wait, and a threshold T. The tutee reads the median and the
    quartiles across, the count at or over T up, and draws the box plot. In scope
    when every reading is within the grading slack of a ruler's reading between
    the plotted points, T is not a plotted time, and the given extremes lie
    outside the box — checked independently of the generator."""
    p = instance.params
    pts = [(float(x), float(c)) for x, c in p["ogive_points"]]
    n = pts[-1][1]
    reasons = []
    if pts[0] != (0.0, 0.0) or any(
        b[0] <= a[0] or b[1] <= a[1] for a, b in zip(pts, pts[1:])
    ):
        reasons.append("the ogive does not start at the origin and rise")
        return reasons

    def across(y):
        for (x0, c0), (x1, c1) in zip(pts, pts[1:]):
            if c0 <= y <= c1:
                return x0 + (y - c0) * (x1 - x0) / (c1 - c0)
        raise ValueError(y)

    def up(x):
        for (x0, c0), (x1, c1) in zip(pts, pts[1:]):
            if x0 <= x <= x1:
                return c0 + (x - x0) * (c1 - c0) / (x1 - x0)
        raise ValueError(x)

    for key, share in (("q1", 0.25), ("median", 0.5), ("q3", 0.75)):
        if abs(float(p[key]) - across(share * n)) > 1:
            reasons.append(f"{key} {p[key]} is not near the ruler's reading")
    if not p["q1"] < p["median"] < p["q3"]:
        reasons.append("the quartiles are out of order")
    if abs(float(p["iqr"]) - (float(p["q3"]) - float(p["q1"]))) > 1e-6:
        reasons.append(f"the IQR {p['iqr']} is not Q3 - Q1")
    t = p["threshold"]
    if t in [x for x, _ in pts] or not 0 < t < pts[-1][0]:
        reasons.append(f"T = {t} is not a reading between plotted times")
    elif abs(p["count"] - (n - up(t))) > 1:
        reasons.append(f"{p['count']} is not about {n - up(t):.1f} at or over T")
    if Fraction(str(p["pct"])) * p["n"] != 100 * p["count"]:
        reasons.append(f"{p['pct']}% is not {p['count']} of {p['n']}")
    if not 0 < p["shortest"] <= pts[1][0] or p["shortest"] >= p["q1"]:
        reasons.append(f"the shortest wait {p['shortest']} is not below Q1")
    if not pts[-2][0] < p["longest"] <= pts[-1][0] or p["longest"] <= p["q3"]:
        reasons.append(f"the longest wait {p['longest']} is not above Q3")
    return reasons
