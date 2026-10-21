"""
Statistics — ``grouped_ogive``: a grouped frequency table of marks (as a %), its
modal class, the cumulative frequency column, the ogive and the median read off
it (NSC P2 statistics, the frequency-table question whole).

The parts:

- **modal**: the class with the largest frequency (unique by construction);
- **cumulative**: the running totals, marked in two halves as on the memo (the
  first half of the column, then the rest);
- **ogive**: drawn — grounded at (lowest boundary; 0), plotted at the upper
  boundaries, joined smoothly. Hand-marked; the memo shows the curve;
- **median**: read off the ogive at n/2.

The curve is a monotone cubic (Fritsch–Carlson) through the plotted points, so
it is smooth, never dips, and passes through every point. The median is read
off that same curve, so the memo's reading lines meet the drawn curve; it is
graded with a tolerance of 2, since a student reads it off their own hand-drawn
curve. A table whose curve reading strays more than 1 from the reading off
straight lines between the points is redrawn (about 1 in 14), so a student who
joins the points with a ruler still lands inside the tolerance.

Classes are 10 wide inside 0–100. Every frequency is at least 1, so the curve
rises across every class, and the modal class is unique.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem


def interval_label(lo: int, hi: int) -> str:
    """The table's class label, '50 < x ≤ 60'."""
    return f"{lo} < x ≤ {hi}"


def monotone_cubic(points: list[tuple[float, float]]):
    """f(x) through `points` (x strictly increasing, y non-decreasing): the
    Fritsch–Carlson monotone cubic Hermite interpolant. Raises ValueError outside
    [x₀; xₙ]."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    n = len(points)
    h = [xs[k + 1] - xs[k] for k in range(n - 1)]
    d = [(ys[k + 1] - ys[k]) / h[k] for k in range(n - 1)]
    m = [d[0]] + [
        (d[k - 1] + d[k]) / 2 if d[k - 1] * d[k] > 0 else 0.0 for k in range(1, n - 1)
    ]
    m.append(d[-1])
    for k in range(n - 1):
        if d[k] == 0:
            m[k] = m[k + 1] = 0.0
            continue
        a, b = m[k] / d[k], m[k + 1] / d[k]
        s = a * a + b * b
        if s > 9:
            tau = 3 / s**0.5
            m[k], m[k + 1] = tau * a * d[k], tau * b * d[k]

    def f(x: float) -> float:
        if not xs[0] <= x <= xs[-1]:
            raise ValueError(f"{x} is outside the ogive's [{xs[0]}; {xs[-1]}]")
        k = max(i for i in range(n - 1) if xs[i] <= x) if x < xs[-1] else n - 2
        t = (x - xs[k]) / h[k]
        h00 = 2 * t**3 - 3 * t**2 + 1
        h10 = t**3 - 2 * t**2 + t
        h01 = -2 * t**3 + 3 * t**2
        h11 = t**3 - t**2
        return h00 * ys[k] + h10 * h[k] * m[k] + h01 * ys[k + 1] + h11 * h[k] * m[k + 1]

    return f


def read_x(f, y: float, lo: float, hi: float) -> float:
    """The x where the increasing curve f reaches y, by bisection on [lo; hi]."""
    if not f(lo) <= y <= f(hi):
        raise ValueError(f"{y} is not between f({lo}) and f({hi})")
    for _ in range(60):
        mid = (lo + hi) / 2
        if f(mid) < y:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def linear_median(bounds: list[int], cum: list[int]) -> float:
    """The median read off the ogive's points joined by straight lines."""
    half = cum[-1] / 2
    prev = 0
    for a, b, c in zip(bounds, bounds[1:], cum):
        if c >= half:
            return a + (half - prev) / (c - prev) * (b - a)
        prev = c
    raise ValueError(f"n/2 = {half} is past the last class")


def _gen(rng: random.Random) -> dict:
    n_classes = rng.randint(6, 8)
    lo = rng.choice([b for b in (0, 10, 20, 30) if b + 10 * n_classes <= 100])
    bounds = [lo + 10 * i for i in range(n_classes + 1)]
    while True:
        freqs = [rng.randint(1, 25) for _ in range(n_classes)]
        if freqs.count(max(freqs)) != 1:
            continue
        cum = []
        total = 0
        for f in freqs:
            total += f
            cum.append(total)
        points = [(bounds[0], 0)] + list(zip(bounds[1:], cum))
        curve = monotone_cubic(points)
        median = read_x(curve, total / 2, bounds[0], bounds[-1])
        # a reading off straight lines must land inside the grading tolerance too
        if abs(median - linear_median(bounds, cum)) <= 1:
            break
    half = n_classes // 2
    modal = freqs.index(max(freqs))
    return {
        "bounds": bounds,
        "labels": [interval_label(a, b) for a, b in zip(bounds, bounds[1:])],
        "freqs": freqs,
        "n": total,
        "cum": cum,
        "cum_first": tuple(cum[:half]),
        "cum_last": tuple(cum[half:]),
        "modal_class": interval_label(bounds[modal], bounds[modal + 1]),
        "ogive_points": points,
        "median": round(median, 1),
    }


grouped_ogive = Problem(
    id="grouped_ogive",
    type_id="statistics",
    name="Modal class, cumulative frequency, ogive and median of grouped marks",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "exact_equality",
            "marks_possible": 1,
            "param_key": "modal_class",
            "part": "modal",
            "normalize": ["whitespace"],
        },
        {
            "kind": "set_equality",
            "marks_possible": 1,
            "param_key": "cum_first",
            "part": "cumulative",
        },
        {
            "kind": "set_equality",
            "marks_possible": 1,
            "param_key": "cum_last",
            "part": "cumulative",
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "median",
            "part": "median",
            "tolerance": 2,
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2026 May/June P2", question="2.1", marks=7),
)
