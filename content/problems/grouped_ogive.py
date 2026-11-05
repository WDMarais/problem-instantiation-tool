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

from content.steps import stats
from content.steps.stats import monotone_cubic, read_x
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem


def interval_label(lo: int, hi: int) -> str:
    """The table's class label, '50 < x ≤ 60'."""
    return f"{lo} < x ≤ {hi}"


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


OPS = stats.OPS


def model(p: dict) -> ProblemModel:
    """The modal class, the running totals marked in two halves, and the median
    read off the curve through the ogive's points at n / 2."""
    return ProblemModel(
        problem_id=grouped_ogive.id,
        givens={"bounds": p["bounds"], "labels": p["labels"], "freqs": p["freqs"]},
        asks=(
            Ask(
                "modal",
                (
                    Move(
                        "modal_class",
                        {"labels": "labels", "freqs": "freqs"},
                        {"modal_class": p["modal_class"]},
                    ),
                ),
                answers=("modal_class",),
            ),
            Ask(
                "cumulative",
                (
                    Move("cumulative", {"freqs": "freqs"}, {"cum": p["cum"]}),
                    Move(
                        "halves",
                        {"values": "cum"},
                        {"cum_first": p["cum_first"], "cum_last": p["cum_last"]},
                    ),
                ),
                answers=("cum_first", "cum_last"),
            ),
            Ask(
                "median",
                (
                    Move(
                        "ogive_points",
                        {"bounds": "bounds", "cum": "cum"},
                        {"ogive_points": p["ogive_points"]},
                    ),
                    Move(
                        "ogive_median",
                        {"points": "ogive_points"},
                        {"median": p["median"]},
                    ),
                ),
                answers=("median",),
            ),
        ),
    )
