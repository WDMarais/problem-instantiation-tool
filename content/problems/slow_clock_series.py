"""
Sequences and series — ``slow_clock_series``: a geometric series built from words,
two clocks (NSC P1 geometric-series-in-context question).

Two clocks are set to the same time. Clock A keeps time; clock B's minute hand,
in the first b-minute interval, moves a fraction f of what clock A's does, and in
each later interval a fraction r of what it moved in the interval before. The
parts:

- **time**: what clock B shows when clock A has run D minutes. D/b intervals
  (n), a = f·b, the ratio r, Sₙ, and the start time plus Sₙ to the nearest
  minute;
- **ever**: whether clock B ever shows a later time T, left to run: Sₙ < S∞ =
  a/(1 − r) for every n, so it does exactly when T is less than S∞ minutes after
  the start.

a is kept to one decimal place, as the source's is, and Sₙ is kept 0,05 or more
from a half minute, so the time rounds without a judgement call. T is a whole
minute past the time the first part answers, so the question is about the future.
Half the draws are yes: the stem is redrawn until a whole minute fits strictly
between that time and S∞, which favours ratios near 1. The others are no: T is
one or two whole minutes past both S∞ and that time, never on S∞ (a limit the
clock does not reach is a subtlety the source does not ask).
"""

from __future__ import annotations

import math
import random

import sympy

from content.steps import sequences
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

FRACTIONS = {
    sympy.Rational(1, 2): "half",
    sympy.Rational(1, 3): "a third",
    sympy.Rational(2, 3): "two thirds",
    sympy.Rational(1, 4): "a quarter",
    sympy.Rational(3, 4): "three quarters",
    sympy.Rational(1, 5): "a fifth",
    sympy.Rational(2, 5): "two fifths",
    sympy.Rational(3, 5): "three fifths",
    sympy.Rational(4, 5): "four fifths",
}
INTERVALS = (2, 3, 4, 5, 6, 10, 12, 15)  # b, minutes
DURATIONS = (30, 40, 45, 60, 75, 90, 120)  # D, minutes
N_MIN, N_MAX = 6, 24


def clock(minutes: int) -> str:
    """Minutes after midnight as a clock prints them: ``9:05``, ``13:40``."""
    return f"{minutes // 60}:{minutes % 60:02d}"


def partial_sum(a: sympy.Rational, r: sympy.Rational, n: int) -> sympy.Rational:
    return a * (1 - r**n) / (1 - r)


def _round_half_up(x: sympy.Rational) -> int:
    return int(math.floor(x + sympy.Rational(1, 2)))


def _clear_of_half(s: sympy.Rational) -> bool:
    return abs(s - math.floor(s) - sympy.Rational(1, 2)) >= sympy.Rational(1, 20)


def _ahead(s_n: sympy.Rational, s_inf: sympy.Rational) -> list[int]:
    """Whole minutes after the start that clock B has yet to show at the end of
    the first part, and will: past Sₙ rounded, short of S∞."""
    return [
        k for k in range(_round_half_up(s_n) + 1, int(math.ceil(s_inf))) if k < s_inf
    ]


def _gen(rng: random.Random) -> dict:
    ever = rng.choice(("yes", "no"))
    while True:
        b = rng.choice(INTERVALS)
        d = rng.choice([d for d in DURATIONS if d % b == 0])
        n = d // b
        f = rng.choice(list(FRACTIONS))
        a = f * b
        r = rng.choice(list(FRACTIONS))
        s_n, s_inf = partial_sum(a, r, n), a / (1 - r)
        if not (N_MIN <= n <= N_MAX and (10 * a).is_integer and _clear_of_half(s_n)):
            continue
        if ever == "no" or _ahead(s_n, s_inf):
            break
    start = 60 * rng.randint(7, 11) + 5 * rng.randint(0, 11)
    if ever == "yes":
        k = rng.choice(_ahead(s_n, s_inf))
    else:
        k = max(int(math.floor(s_inf)), _round_half_up(s_n)) + rng.randint(1, 2)
    return {
        "b": b,
        "duration": d,
        "f": f,
        "start": clock(start),
        "end": clock(start + d),
        "n": n,
        "a": a,
        "r": r,
        "s_n": s_n,
        "time": clock(start + _round_half_up(s_n)),
        "target_minutes": k,
        "target": clock(start + k),
        "s_inf": s_inf,
        "ever": ever,
    }


def _step(kind: str, key: str, part: str, **extra) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part, **extra}


slow_clock_series = Problem(
    id="slow_clock_series",
    type_id="slow_clock_series",
    name="Geometric series from words: a slowing clock, the time it shows, whether "
    "it ever reaches a later one",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("numeric_equality", "n", "time"),
        _step("symbolic_equality", "a", "time"),
        _step("symbolic_equality", "r", "time"),
        _step("symbolic_equality", "s_n", "time"),
        _step("exact_equality", "time", "time", normalize=["whitespace"]),
        _step("symbolic_equality", "s_inf", "ever"),
        _step("exact_equality", "ever", "ever", normalize=["whitespace"]),
    ],
    corpus_anchor=CorpusAnchor(
        paper="2026 May/June P1",
        question="3",  # 3.1 and 3.2, one series
        marks=7,
    ),
)


# The problem model: givens as the stem and the parts print them (the clock
# readings, b, and the two fractions), one ask per part, moves naming ops in
# content.steps.sequences. The generator is unchanged; the model reads its
# results from the stored params, and the tests replay them.

OPS = sequences.OPS


def model(p: dict) -> ProblemModel:
    """The time part: n, a and r from the words, Sₙ, then the clock reading.
    The ever part: S∞, how far off the asked-for reading is, and whether the
    sums get there."""
    a_r = (
        Move("first_interval", {"fraction": "f", "b": "b"}, {"a": p["a"]}),
        Move("as_ratio", {"fraction": "each_after"}, {"r": p["r"]}),
    )
    return ProblemModel(
        problem_id=slow_clock_series.id,
        givens={
            "start": p["start"],
            "end": p["end"],
            "b": p["b"],
            "f": p["f"],
            "each_after": p["r"],
            "target": p["target"],
        },
        asks=(
            Ask(
                "time",
                (
                    Move(
                        "minutes_between",
                        {"start": "start", "end": "end"},
                        {"duration": p["duration"]},
                    ),
                    Move(
                        "count_intervals",
                        {"duration": "duration", "b": "b"},
                        {"n": p["n"]},
                    ),
                    *a_r,
                    Move("geo_sum", {"a": "a", "r": "r", "k": "n"}, {"s_n": p["s_n"]}),
                    Move(
                        "clock_after",
                        {"start": "start", "minutes": "s_n"},
                        {"time": p["time"]},
                    ),
                ),
                answers=("n", "a", "r", "s_n", "time"),
            ),
            Ask(
                "ever",
                (
                    *a_r,
                    Move("geo_inf", {"a": "a", "r": "r"}, {"s_inf": p["s_inf"]}),
                    Move(
                        "minutes_between",
                        {"start": "start", "end": "target"},
                        {"target_minutes": p["target_minutes"]},
                    ),
                    Move(
                        "reaches",
                        {"limit": "s_inf", "minutes": "target_minutes"},
                        {"ever": p["ever"]},
                    ),
                ),
                answers=("s_inf", "ever"),
            ),
        ),
    )
