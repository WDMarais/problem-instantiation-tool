"""
Sequences & series — ``geo_sigma_upper_limit`` (2023 November P1 3.1): a
geometric series from its first three terms, its general term, then a Σ of the
same series set equal to a total and solved for its upper limit.

Printed: the terms a, ar, ar². Asked:

- **general_term**: Tₙ = a·r^(n − 1), the ratio read off the terms;
- **sigma_limit**: k in Σ_{p=1}^{k} c·rᵖ = S, where c = a/r, so the summand is
  the stem's series written another way. Putting p = 1, 2 in gives a and ar;
  Sₖ = a(rᵏ − 1)/(r − 1) = S makes rᵏ the subject, and k is read off as a power.

Graded: Tₙ; the Σ's first term, rᵏ and k, with the substitution into Sₖ marked by
hand (the source's memo gives a mark to each of the four lines).

**The method is the model.** The generator draws a, r and k, then replays
``model()``'s moves through ``content.steps.sequences`` for every answer.

**The draw.** a from 1 to 10 (the source's is 3), r from 2 to 5 (the source's is
2), whole and positive as every paper's Σ-for-k has them. k from 6 to 20 (the
source's is 15): fewer terms can be added by hand. S must fit a ten-digit
calculator display, since rᵏ is found by dividing it out exactly; k's range is cut
at that bound for the larger a and r. c = a/r is a fraction when r does not
divide a, as the source's 3/2 is. Nothing is rejected.
"""

from __future__ import annotations

import random
from collections import defaultdict

import sympy

from content.steps import sequences
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = sequences.OPS
_ID = "geo_sigma_upper_limit"

# the largest total a ten-digit calculator shows exactly
DISPLAY_LIMIT = 10**10 - 1


def _asks(r) -> tuple[Ask, ...]:
    """The asks, each move's results read from ``r`` by name (``None`` for each
    while the generator replays them)."""
    return (
        Ask(
            "general_term",
            (
                Move(
                    "ratio_of", {"first": "t1", "second": "t2"}, {"ratio": r["ratio"]}
                ),
                Move("geo_general_term", {"a": "t1", "r": "ratio"}, {"T_n": r["T_n"]}),
            ),
            answers=("T_n",),
        ),
        Ask(
            "sigma_limit",
            (
                Move(
                    "sigma_term",
                    {"coefficient": "c", "base": "base", "p": 1},
                    {"s_first": r["s_first"]},
                ),
                Move(
                    "sigma_term",
                    {"coefficient": "c", "base": "base", "p": 2},
                    {"s_second": r["s_second"]},
                ),
                Move(
                    "ratio_of",
                    {"first": "s_first", "second": "s_second"},
                    {"s_ratio": r["s_ratio"]},
                ),
                Move(
                    "geo_sum_power",
                    {"a": "s_first", "r": "s_ratio", "total": "S"},
                    {"power": r["power"]},
                ),
                Move("exponent_of", {"r": "s_ratio", "power": "power"}, {"k": r["k"]}),
            ),
            answers=("s_first", "power", "k"),
        ),
    )


def _givens(p: dict) -> dict:
    """What the card prints."""
    return {k: p[k] for k in ("t1", "t2", "t3", "c", "base", "S")}


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model. One ask per part."""
    return ProblemModel(problem_id=_ID, givens=_givens(params), asks=_asks(params))


def _gen(rng: random.Random) -> dict:
    a = rng.randint(1, 10)
    r = rng.randint(2, 5)
    fits = [k for k in range(6, 21) if a * (r**k - 1) // (r - 1) <= DISPLAY_LIMIT]
    k = rng.choice(fits)
    drawn = {
        "t1": a,
        "t2": a * r,
        "t3": a * r * r,
        "c": sequences._whole(sympy.Rational(a, r)),
        "base": r,
        "S": a * (r**k - 1) // (r - 1),
    }
    blank = ProblemModel(_ID, _givens(drawn), _asks(defaultdict(lambda: None)))
    return {**drawn, **replay(blank, OPS)}


def _step(key: str, part: str) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": 1,
        "param_key": key,
        "part": part,
    }


geo_sigma_upper_limit = Problem(
    id=_ID,
    type_id=_ID,
    name="Geometric series: the general term, then a Σ solved for its upper limit",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("T_n", "general_term"),
        _step("s_first", "sigma_limit"),
        _step("power", "sigma_limit"),
        _step("k", "sigma_limit"),
    ],
    corpus_anchor=CorpusAnchor(paper="2023 November P1", question="3.1", marks=5),
)
