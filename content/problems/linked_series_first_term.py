"""
Sequences & series — ``linked_series_first_term`` (2023 November P1 3.2): an
arithmetic and a geometric sequence share an unknown first term a; a relation
between the arithmetic Sₙ and the geometric S∞ fixes it.

Printed: the geometric ratio r, the arithmetic difference d, the number of terms
N, and how far S_N is above (or below) S∞. Asked: a.

The method: S_N = N/2[2a + (N − 1)d] = Na + N(N − 1)d/2 and S∞ = a/(1 − r), both
in terms of a; set S_N = S∞ + gap, clear the fraction, and solve the linear
equation. Graded: S_N and S∞ as expressions in a, and a. The equation and the
cleared line are marked by hand (the source's memo gives a mark to each of its
five lines).

**The method is the model.** The generator draws r, d, N and a, works the gap out
from them, then replays ``model()``'s moves through ``content.steps.sequences``.

**The draw.** r = num/den with den from 2 to 5 and 0 < |r| < 1, either sign (the
source's is 1/3). d from −5 to 6, not 0 (the source's is 3). N from 10 to 30 (the
source's is 22). a from −12 to 12, not 0 (the source's is 2), but only an a that
makes S∞ whole: the printed gap is then a whole number, as the source's 734 is,
rather than a new kind of number. The gap may come out negative ("less than") or
zero ("equal to"); both are well-posed and kept. Nothing is rejected.
"""

from __future__ import annotations

import random
from collections import defaultdict

import sympy

from content.steps import sequences
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = sequences.OPS
_ID = "linked_series_first_term"


def _asks(r) -> tuple[Ask, ...]:
    """The one ask, each move's results read from ``r`` by name (``None`` for each
    while the generator replays them)."""
    return (
        Ask(
            "first_term",
            (
                Move("arith_sum_of_first", {"d": "d", "k": "N"}, {"S_N": r["S_N"]}),
                Move("geo_inf_of_first", {"r": "r"}, {"S_inf": r["S_inf"]}),
                Move(
                    "solve_first_term",
                    {"left": "S_N", "right": "S_inf", "gap": "gap"},
                    {"a": r["a"]},
                ),
            ),
            answers=("S_N", "S_inf", "a"),
        ),
    )


def _givens(p: dict) -> dict:
    """What the card prints."""
    return {k: p[k] for k in ("r", "d", "N", "gap")}


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model."""
    return ProblemModel(problem_id=_ID, givens=_givens(params), asks=_asks(params))


def _gen(rng: random.Random) -> dict:
    den = rng.randint(2, 5)
    r = sympy.Rational(rng.choice([x for x in range(1 - den, den) if x != 0]), den)
    d = rng.choice([x for x in range(-5, 7) if x != 0])
    big_n = rng.randint(10, 30)
    a = rng.choice([x for x in range(-12, 13) if x and (x / (1 - r)).is_integer])
    s_n = big_n * (2 * a + (big_n - 1) * d) // 2
    drawn = {
        "r": r,
        "d": d,
        "N": big_n,
        "gap": sequences._whole(s_n - a / (1 - r)),
    }
    blank = ProblemModel(_ID, _givens(drawn), _asks(defaultdict(lambda: None)))
    return {**drawn, **replay(blank, OPS)}


def _step(key: str, **extra) -> dict:
    return {"kind": "symbolic_equality", "marks_possible": 1, "param_key": key, **extra}


linked_series_first_term = Problem(
    id=_ID,
    type_id=_ID,
    name="An arithmetic and a geometric series with one first term: find it",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("S_N", pad="expression", asks="the arithmetic sum, in terms of $a$"),
        _step("S_inf", pad="expression", asks="the sum to infinity, in terms of $a$"),
        _step("a", pad="number", asks="$a$"),
    ],
    corpus_anchor=CorpusAnchor(paper="2023 November P1", question="3.2", marks=5),
)
