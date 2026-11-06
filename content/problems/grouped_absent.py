"""
Statistics — ``grouped_absent`` (2023 Nov P2 2): a grouped frequency table, the
number of books each learner in a grade read in a term, in five classes
``0 ≤ x < 2`` … ``8 ≤ x < 10``. Four questions:

    cumulative  the cumulative frequency column      running totals
    n           how many learners were asked          the last running total
    below       how many read fewer than b books      the running total of the
                                                      class that ends at b
    k           k learners were absent; half read in  midpoints, Σfx, then
                one class and half in another, and   (Σfx + ½k·m₁ + ½k·m₂) / (n + k)
                with them the estimated mean is M.    = M, solved for k
                How many were absent?

**The method** for k: half of k at each of two midpoints adds k times their
average to Σfx, so the equation is (Σfx + k·c) / (n + k) = M with c the average,
and k = (M·n − Σfx) / (c − M).

**The draw.** Each frequency 1 to 20; b an inside boundary (2, 4, 6 or 8); the
two classes the absentees split between, any two; k even (half each way must be a
whole number of learners), 2 to 20; and M a whole number, as the source's is.
Draws whose M isn't whole are redrawn (about 37 in 38, cheap), as is M equal to c,
where k cancels and any k would do.

Engine-graded: the column (two halves, a mark each), n, the count below b, and k
(five marks). Setting up the mean equation and solving it are marked by hand.

Anchor: 2023 Nov P2 Q2 (8).
"""

from __future__ import annotations

import random

import sympy

from content.steps import stats
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

WIDTH = 2
CLASSES = 5


def interval_label(lo: int, hi: int) -> str:
    """The table's class label, '4 ≤ x < 6'."""
    return f"{lo} ≤ x < {hi}"


def _gen(rng: random.Random) -> dict:
    lowers = [WIDTH * i for i in range(CLASSES)]
    uppers = [lo + WIDTH for lo in lowers]
    mids = [lo + WIDTH // 2 for lo in lowers]
    while True:
        freqs = [rng.randint(1, 20) for _ in range(CLASSES)]
        a, b = sorted(rng.sample(range(CLASSES), 2))
        k = rng.randrange(2, 21, 2)
        n = sum(freqs)
        sum_fx = sum(f * m for f, m in zip(freqs, mids))
        c = stats.split_midpoint(mids[a], mids[b])
        mean = (sum_fx + c * k) / (n + k)
        if mean.is_integer and mean != c:
            break
    cum = stats.cumulative(freqs)
    first, last = stats.halves(cum)
    at = rng.choice(uppers[:-1])
    return {
        "labels": [interval_label(lo, hi) for lo, hi in zip(lowers, uppers)],
        "uppers": uppers,
        "midpoints": mids,
        "freqs": freqs,
        "cum": cum,
        "cum_first": first,
        "cum_last": last,
        "n": n,
        "below_at": at,
        "below": stats.count_below(uppers, cum, at),
        "split": (a, b),
        "mid_a": mids[a],
        "mid_b": mids[b],
        "mean_given": int(mean),
        "sum_fx": sum_fx,
        "split_mid": c,
        "k": sympy.Integer(k),
    }


grouped_absent = Problem(
    id="grouped_absent",
    type_id="statistics",
    name="Cumulative frequency, counts off it, and absentees split across two classes",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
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
            "param_key": "n",
            "part": "n",
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "below",
            "part": "below",
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "k",
            "part": "k",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2023 Nov P2", question="2", marks=8),
)


OPS = stats.OPS


def model(p: dict) -> ProblemModel:
    """The running totals in two halves; n, the last of them; the count below b,
    the total of the class ending there; and k from the mean with the absentees
    counted at the average of their two classes' midpoints."""
    return ProblemModel(
        problem_id=grouped_absent.id,
        givens={
            "uppers": p["uppers"],
            "midpoints": p["midpoints"],
            "freqs": p["freqs"],
            "below_at": p["below_at"],
            "mid_a": p["mid_a"],
            "mid_b": p["mid_b"],
            "mean_given": p["mean_given"],
        },
        asks=(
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
                "n",
                (Move("total", {"values": "freqs"}, {"n": p["n"]}),),
                answers=("n",),
            ),
            Ask(
                "below",
                (
                    Move(
                        "count_below",
                        {"uppers": "uppers", "cum": "cum", "at": "below_at"},
                        {"below": p["below"]},
                    ),
                ),
                answers=("below",),
            ),
            Ask(
                "k",
                (
                    Move(
                        "known_sum_fx",
                        {"mids": "midpoints", "freqs": "freqs"},
                        {"sum_fx": p["sum_fx"]},
                    ),
                    Move(
                        "split_midpoint",
                        {"mid_a": "mid_a", "mid_b": "mid_b"},
                        {"split_mid": p["split_mid"]},
                    ),
                    Move(
                        "frequency_from_mean",
                        {
                            "sum_f": "n",
                            "sum_fx": "sum_fx",
                            "at": "split_mid",
                            "mean": "mean_given",
                        },
                        {"k": p["k"]},
                    ),
                ),
                answers=("k",),
            ),
        ),
    )
