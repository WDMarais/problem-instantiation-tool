"""
Statistics — ``cumulative_skew_missing`` (2025 Nov P2 2): two data sets.

First, a cumulative frequency table of times t (in minutes) in five classes of
width w, 0 < t ≤ w up to 0 < t ≤ 5w. Four questions:

    total      how many people in all            the last running total
    between    how many took more than a and     the running total at b less the
               up to b minutes                   one at a
    histogram  draw a histogram                  the frequencies are the
                                                 differences of the running
                                                 totals; bars with no gaps
    skew       the skewness of the data          the mean (from midpoints) against
                                                 the median (interpolated): above
                                                 it positively skewed, below it
                                                 negatively, on it symmetric

Then n quiz scores, n − 1 of them listed and their mean stated:

    outside    how many scores lie outside one   (Σ + x)/n = x̄ gives the missing
               σ of the mean                     score x; σ on the calculator;
                                                 count the scores outside
                                                 (x̄ − σ; x̄ + σ)

**The draw.** w is 10, 15 or 20 minutes. The shape is drawn first: tailing to the
right or to the left twice as often each as symmetric. A right tail has its
largest class first or second, rising to it and then strictly falling, each class
at least 1; a left tail is a right one mirrored; a symmetric one is a mirror
image, rising to the middle class. A skewed draw whose mean is within w/20 of its
median (too close to call the shape by it) is redrawn. a and b are class
boundaries, a = w, 2w or 3w and b two or three classes above it, at most 5w.

n from 8 to 11 scores, each a whole number from 2 to 25, their sum a multiple of n
so the mean is whole (redrawn otherwise), at least three different scores; the
withheld one is at a random place. A score within 0,05 of x̄ ± σ (where a 2-dp σ
could move it across) is redrawn. The count outside may be 0.

Engine-graded: the total, the count between, the skew, the missing score, σ and
the count outside (six marks). The subtraction, the histogram (three), the mean
equation and the interval are marked by hand.

Anchor: 2025 Nov P2 Q2 (12).
"""

from __future__ import annotations

import random

import sympy

from content.steps import stats
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

CONTEXTS = (
    "patients waited at a clinic on one day",
    "learners spent on a homework task",
    "commuters spent travelling to work one morning",
)
SHAPES = ("right", "right", "left", "left", "symmetric")


def _right_tail(rng: random.Random) -> list[int]:
    peak = rng.randint(14, 35)
    if rng.random() < 0.5:
        return [peak, *sorted(rng.sample(range(1, peak), 4), reverse=True)]
    first = rng.randint(max(2, peak // 3), peak - 2)
    return [first, peak, *sorted(rng.sample(range(1, peak), 3), reverse=True)]


def _freqs(rng: random.Random, shape: str, w: int) -> list[int]:
    bounds = [w * i for i in range(6)]
    while True:
        if shape == "symmetric":
            a, b, c = sorted(rng.sample(range(2, 30), 3))
            return [a, b, c, b, a]
        f = _right_tail(rng)
        if shape == "left":
            f = f[::-1]
        gap = stats.grouped_mean(bounds, f) - stats.grouped_median(bounds, f)
        if abs(gap) >= sympy.Rational(w, 20):
            return f


def _scores(rng: random.Random) -> tuple[list[int], int]:
    while True:
        n = rng.randint(8, 11)
        scores = [rng.randint(2, 25) for _ in range(n)]
        if sum(scores) % n or len(set(scores)) < 3:
            continue
        centre = stats.mean(scores)
        sd = sympy.sqrt(stats.variance(scores, centre))
        edges = (centre - sd, centre + sd)
        if all(abs(x - e) >= 0.05 for x in scores for e in edges):
            return scores, rng.randrange(n)


def _gen(rng: random.Random) -> dict:
    w = rng.choice((10, 15, 20))
    shape = rng.choice(SHAPES)
    freqs = _freqs(rng, shape, w)
    bounds = [w * i for i in range(6)]
    cum = stats.cumulative(freqs)
    lo = w * rng.randint(1, 3)
    hi = lo + w * rng.choice([k for k in (2, 3) if lo + w * k <= 5 * w])
    scores, gap = _scores(rng)
    shown = scores[:gap] + scores[gap + 1 :]
    n = len(scores)
    centre = stats.mean(scores)
    var = stats.variance(scores, centre)
    return {
        "context": rng.choice(CONTEXTS),
        "width": w,
        "bounds": bounds,
        "uppers": bounds[1:],
        "cum": cum,
        "total": cum[-1],
        "between_lo": lo,
        "between_hi": hi,
        "between": stats.count_between(bounds[1:], cum, lo, hi),
        "freqs": freqs,
        "skew": stats.grouped_skew(bounds, freqs),
        "n_scores": n,
        "mean_given": int(centre),
        "shown": shown,
        "missing": stats.missing_value(shown, n, int(centre)),
        "scores": [*shown, stats.missing_value(shown, n, int(centre))],
        "variance": var,  # exact rational
        "sd": stats.calculator_sd(var),
        "direction": "outside",
        "outside": stats.count_beyond(scores, centre, var, "outside"),
    }


cumulative_skew_missing = Problem(
    id="cumulative_skew_missing",
    type_id="cumulative_skew_missing",
    name="Cumulative table: n, a count between, histogram, skew; a missing score, "
    "the count outside σ",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "total",
            "part": "total",
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "between",
            "part": "between",
        },
        {
            "kind": "exact_equality",
            "marks_possible": 1,
            "param_key": "skew",
            "part": "skew",
            "normalize": ["whitespace"],
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "missing",
            "part": "outside",
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "sd",
            "part": "outside",
            "tolerance": 0.01,
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "outside",
            "part": "outside",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2025 Nov P2", question="2", marks=12),
)


OPS = stats.OPS


def model(p: dict) -> ProblemModel:
    """n off the last running total, a count between two boundaries, the
    frequencies and the skew they show; then the missing score from the mean, σ,
    and the scores outside one σ."""
    return ProblemModel(
        problem_id=cumulative_skew_missing.id,
        givens={
            "bounds": p["bounds"],
            "uppers": p["uppers"],
            "cum": p["cum"],
            "between_lo": p["between_lo"],
            "between_hi": p["between_hi"],
            "shown": p["shown"],
            "n_scores": p["n_scores"],
            "mean_given": p["mean_given"],
            "direction": p["direction"],
        },
        asks=(
            Ask(
                "total",
                (Move("largest", {"values": "cum"}, {"total": p["total"]}),),
                answers=("total",),
            ),
            Ask(
                "between",
                (
                    Move(
                        "count_between",
                        {
                            "uppers": "uppers",
                            "cum": "cum",
                            "lo": "between_lo",
                            "hi": "between_hi",
                        },
                        {"between": p["between"]},
                    ),
                ),
                answers=("between",),
            ),
            Ask(
                "histogram",
                (Move("frequencies", {"cum": "cum"}, {"freqs": p["freqs"]}),),
                answers=(),
            ),
            Ask(
                "skew",
                (
                    Move(
                        "grouped_skew",
                        {"bounds": "bounds", "freqs": "freqs"},
                        {"skew": p["skew"]},
                    ),
                ),
                answers=("skew",),
            ),
            Ask(
                "outside",
                (
                    Move(
                        "missing_value",
                        {"known": "shown", "n": "n_scores", "mean": "mean_given"},
                        {"missing": p["missing"]},
                    ),
                    Move(
                        "include",
                        {"values": "shown", "value": "missing"},
                        {"scores": p["scores"]},
                    ),
                    Move(
                        "variance",
                        {"data": "scores", "centre": "mean_given"},
                        {"variance": p["variance"]},
                    ),
                    Move("calculator_sd", {"var": "variance"}, {"sd": p["sd"]}),
                    Move(
                        "count_beyond",
                        {
                            "data": "scores",
                            "centre": "mean_given",
                            "var": "variance",
                            "direction": "direction",
                        },
                        {"outside": p["outside"]},
                    ),
                ),
                answers=("missing", "sd", "outside"),
            ),
        ),
    )
