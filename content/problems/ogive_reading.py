"""
Statistics — ``ogive_reading`` (2024 Nov P2 2.1–2.5): an ogive is printed, the
waiting times (in minutes) of n patients at a clinic, and everything is read off
it. Five questions:

    median  the median waiting time                 read across at n/2
    q1      the lower quartile                      read across at n/4
    iqr     the interquartile range                 Q₃ at 3n/4, then Q₃ − Q₁
    box     the box-and-whisker diagram, given      drawn (hand-marked); the memo
            the shortest and longest waits          draws it
    pct     the percentage who waited T minutes     read up at T, n minus that,
            or longer                               as a percentage of n

**The method.** A quartile or the median is read *across*: from the cumulative
frequency at that share of n to the curve, then down to the time. The count at or
above T is read *up*: from T to the curve, across to the cumulative frequency
(those who waited less than T), and taken from n.

**The draw.** Classes 20 minutes wide from 0, six or seven of them (the time axis
to 120 or 140), each with a frequency from 1 to 20 (so the curve rises across
every class), n from 50 to 80. The printed curve is the monotone cubic through the
plotted points (as on ``grouped_ogive``), so every reading is taken off the same
curve the student sees; T is a class midpoint, so the count at it is a reading and
not a plotted total. The shortest wait lies in the first class and the longest in
the last. Redrawn when it is ill-posed:

- a reading off the curve more than 1 minute from the reading off straight lines
  between the points (or, at T, more than half a patient), so a student who joins
  the points with a ruler still lands inside the tolerance;
- the shortest wait not below Q₁ or the longest not above Q₃, read to the minute
  (no box between whiskers).

**Grading.** The readings are graded to within 2 minutes (the source reads to the
minute off a printed graph), the IQR to within 4 (two readings' slack), and the
count to within 1 (the source's memo accepts the two neighbouring readings); the
percentage to within 2 points, which is one patient at n = 50 and is why n starts
there. The box is marked by hand. Six of the eight marks are engine-graded.

Anchor: 2024 Nov P2 Q2.1–2.5 (8).
"""

from __future__ import annotations

import random

from content.steps import stats
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

WIDTH = 20  # minutes per class
SHARES = {"q1": 0.25, "median": 0.5, "q3": 0.75}


def linear_read(points, y: float) -> float:
    """The x where straight lines between the ogive's points reach y."""
    for (x0, c0), (x1, c1) in zip(points, points[1:]):
        if c1 >= y:
            return x0 + (y - c0) / (c1 - c0) * (x1 - x0)
    raise ValueError(f"{y} is past the last point")


def linear_y(points, x: float) -> float:
    """The cumulative frequency straight lines between the ogive's points give at
    x."""
    for (x0, c0), (x1, c1) in zip(points, points[1:]):
        if x0 <= x <= x1:
            return c0 + (x - x0) / (x1 - x0) * (c1 - c0)
    raise ValueError(f"{x} is outside the ogive")


def _table(rng: random.Random):
    """Frequencies whose curve reads within the tolerance of a ruler's."""
    while True:
        k = rng.randint(6, 7)
        freqs = [rng.randint(1, 20) for _ in range(k)]
        n = sum(freqs)
        if not 50 <= n <= 80:
            continue
        bounds = [WIDTH * i for i in range(k + 1)]
        points = stats.ogive_points(bounds, stats.cumulative(freqs))
        # the stored (1 dp) readings, against a ruler's
        if any(
            abs(stats.ogive_read(points, s) - linear_read(points, s * n)) > 1
            for s in SHARES.values()
        ):
            continue
        return bounds, freqs, points


def _gen(rng: random.Random) -> dict:
    while True:
        bounds, freqs, points = _table(rng)
        n = points[-1][1]
        mids = [b + WIDTH // 2 for b in bounds[:-1]]
        ts = [
            t
            for t in mids
            if abs(stats.ogive_read_y(points, t) - linear_y(points, t)) <= 0.5
        ]
        if not ts:
            continue
        q1, med, q3 = (stats.ogive_read(points, SHARES[k]) for k in SHARES)
        shortest = rng.randint(1, bounds[1])
        longest = rng.randint(bounds[-2] + 1, bounds[-1])
        if shortest >= stats.whole(q1) or longest <= stats.whole(q3):
            continue
        t = rng.choice(ts)
        below_t = stats.ogive_read_y(points, t)
        count = stats.whole(n - below_t)
        return {
            "bounds": bounds,
            "freqs": freqs,
            "n": n,
            "ogive_points": points,
            "shortest": shortest,
            "longest": longest,
            "threshold": t,
            "q1_share": SHARES["q1"],
            "median_share": SHARES["median"],
            "q3_share": SHARES["q3"],
            "median": med,
            "q1": q1,
            "q3": q3,
            "iqr": q3 - q1,
            "below_threshold": below_t,
            "at_or_above": n - below_t,
            "count": count,
            "pct": stats.percent(count, n),
        }


ogive_reading = Problem(
    id="ogive_reading",
    type_id="statistics",
    name="Median, quartiles, a box plot and a percentage read off an ogive",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "median",
            "part": "median",
            "tolerance": 2,
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "q1",
            "part": "q1",
            "tolerance": 2,
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "q3",
            "part": "iqr",
            "tolerance": 2,
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "iqr",
            "part": "iqr",
            "tolerance": 4,
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "count",
            "part": "pct",
            "tolerance": 1,
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "pct",
            "part": "pct",
            "tolerance": 2,
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2024 Nov P2", question="2.1", marks=8),
)


OPS = stats.OPS


def model(p: dict) -> ProblemModel:
    """The median and Q₁ read across at their share of n; Q₃ the same, then the
    IQR; and the count at or above T read up at T and taken from n, then as a
    percentage of n. The box plot is drawn, so it asks nothing graded."""
    pts = "ogive_points"

    def across(name: str) -> Move:
        return Move(
            "ogive_read", {"points": pts, "share": f"{name}_share"}, {name: p[name]}
        )

    return ProblemModel(
        problem_id=ogive_reading.id,
        givens={
            "ogive_points": p["ogive_points"],
            "n": p["n"],
            "threshold": p["threshold"],
            "q1_share": p["q1_share"],
            "median_share": p["median_share"],
            "q3_share": p["q3_share"],
        },
        asks=(
            Ask("median", (across("median"),), answers=("median",)),
            Ask("q1", (across("q1"),), answers=("q1",)),
            Ask(
                "iqr",
                (
                    across("q3"),
                    Move("difference", {"a": "q3", "b": "q1"}, {"iqr": p["iqr"]}),
                ),
                answers=("q3", "iqr"),
            ),
            Ask(
                "pct",
                (
                    Move(
                        "ogive_read_y",
                        {"points": pts, "at": "threshold"},
                        {"below_threshold": p["below_threshold"]},
                    ),
                    Move(
                        "difference",
                        {"a": "n", "b": "below_threshold"},
                        {"at_or_above": p["at_or_above"]},
                    ),
                    Move("whole", {"value": "at_or_above"}, {"count": p["count"]}),
                    Move("percent", {"part": "count", "total": "n"}, {"pct": p["pct"]}),
                ),
                answers=("count", "pct"),
            ),
        ),
    )
