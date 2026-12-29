"""
Sequences & series: ``series_to_sigma``: write a series, given by its first three terms
and its last, in sigma notation starting at n = 1.

The reverse of evaluating a Σ (2024 November P1 2.1.2 asks it of the added terms of an
arithmetic series; ``arithmetic_series`` marks that one by hand, as a Σ has more than
one right form). Here the lower limit is printed, n = 1, which leaves one right general
term and one right upper limit, so both are graded: Tₙ (2) and the upper limit (1).

Arithmetic and geometric series come equally often and the question doesn't say which:
telling them apart is the first step.

**The method.** d or r from the terms; the general term; the general term set equal to
the last term gives how many terms there are, which is the upper limit.

**The draw.** Arithmetic: a from −20 to 20, d from ±1 to ±10 (as
``arithmetic_sequence``), 8 to 40 terms. Geometric: the first term ±1 to ±6 with ratio
±2 or ±3, or a shrinking series from ``_shrinking_term``; 5 to 10 terms, the last term
at most 100 000 either way. Nothing else is rejected.
"""

from __future__ import annotations

import random

from content.problems.geometric_sequence import _A_RANGE, _R_RANGE, _shrinking_term
from content.steps import sequences
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import Problem

OPS = sequences.OPS
_ID = "series_to_sigma"
_LAST_MAX = 100_000
_D = [d for d in range(-10, 11) if d != 0]


def _gen(rng: random.Random) -> dict:
    if rng.random() < 0.5:
        a, d, n = rng.randint(-20, 20), rng.choice(_D), rng.randint(8, 40)
        return drawn("arithmetic", [a, a + d, a + 2 * d], a + (n - 1) * d)
    while True:
        n = rng.randint(5, 10)
        if rng.random() < 0.5:
            a, r = rng.choice(_A_RANGE), rng.choice(_R_RANGE)
        else:
            a, r, _ = _shrinking_term(rng, n)
        last = sequences.geo_term(a, r, n)
        if max(abs(a), abs(last)) <= _LAST_MAX:
            return drawn(
                "geometric", [sequences.geo_term(a, r, k) for k in (1, 2, 3)], last
            )


def _asks(kind: str, r: dict) -> tuple[Ask, ...]:
    """The one ask, each move's results read from ``r`` by name."""
    if kind == "arithmetic":
        moves = (
            Move("common_difference", {"terms": "terms"}, {"d": r.get("d")}),
            Move("arith_general_term", {"a": "a", "d": "d"}, {"T_n": r.get("T_n")}),
            Move(
                "which_term",
                {"general_term": "T_n", "value": "last"},
                {"upper": r.get("upper")},
            ),
        )
    else:
        moves = (
            Move("ratio_of", {"first": "a", "second": "t2"}, {"r": r.get("r")}),
            Move("geo_general_term", {"a": "a", "r": "r"}, {"T_n": r.get("T_n")}),
            Move("geo_power", {"a": "a", "value": "last"}, {"power": r.get("power")}),
            Move(
                "geo_which_term",
                {"r": "r", "power": "power"},
                {"upper": r.get("upper")},
            ),
        )
    return (Ask("sigma", moves, answers=("T_n", "upper")),)


def drawn(kind: str, terms: list, last) -> dict:
    """The params for a series with these first three terms and this last term, its
    answers worked out by the model's own moves."""
    p = {"kind": kind, "terms": tuple(terms), "last": last}
    return {**p, **replay(ProblemModel(_ID, _givens(p), _asks(kind, {})), OPS)}


def _givens(p: dict) -> dict:
    t = p["terms"]
    return {"terms": t, "a": t[0], "t2": t[1], "last": p["last"]}


def model(p: dict) -> ProblemModel:
    """The series' first terms and last term, then its Σ from n = 1."""
    return ProblemModel(_ID, _givens(p), _asks(p["kind"], p))


SCENARIOS = {
    "arithmetic": drawn("arithmetic", [3, 7, 11], 83),
    "geometric": drawn("geometric", [2, 6, 18], 1458),
}


series_to_sigma = Problem(
    id=_ID,
    type_id=_ID,
    name="Write a series in sigma notation",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {"kind": "symbolic_equality", "marks_possible": 2, "param_key": "T_n"},
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "upper",
            "pad": "number",
        },
    ],
)
