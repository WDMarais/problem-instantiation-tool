"""
Probability, counting — ``line_order_gap_arrangement`` (2025 November P1 11.3,
2 + 4 marks).

n competitors finish a race with no ties; two of them are named, A and B. Asked,
in the source's order:

    block      the finishing orders with B immediately after A: (n − 1)!       (2)
    at_least   the probability that m or more finish after A and before B      (4)

**The method is the model.** The order of the pair is fixed throughout, which is
what sets this apart from ``line_gap_arrangement`` (served, 2023 November P1 10.3,
the pair either way round and exactly k between). In 11.3.1 A and B are one unit
in a set order, so n − 1 units: (n − 1)!, no × 2. In 11.3.2 A in place 1 leaves
n − m − 1 places for B at least m + 1 places later, place 2 one fewer, down to 1:
the triangular number T of n − m − 1. The other n − 2 fill the rest in (n − 2)!
ways, so n(E) = T·(n − 2)! and P = n(E)/n!. The memo lists those places the way
the DBE memo does, a row per place of A.

A sibling rather than a mode of the served problem, so its seeds stay put.

**The draw.** n from 6 to 12 (the source's 8 sits inside, as in the sibling) and
m from 1 to n − 2: every "m or more" the line has room for. m = n − 2 puts A first
and B last, one place pair; kept at its natural rate. m = 0 is not drawn: "zero or
more between" is only "A before B", a different ask with no counting in it.
Nothing is rejected.

Engine-graded: 11.3.1's count (2), n(E) (2) and the probability (1). The n! in the
denominator is hand-marked (1).
"""

from __future__ import annotations

import random
from collections import defaultdict

from content.steps import counting
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = counting.OPS
_N = (6, 12)

# Display only: (the competitors, the contest they finish).
CONTEXTS: tuple[tuple[str, str], ...] = (
    ("runners", "a race"),
    ("swimmers", "a 100 m freestyle final"),
    ("cyclists", "a time trial"),
    ("learners", "a cross-country run"),
)
NAMES = (
    "Andrew", "Bongi", "Thandi", "Pieter", "Lerato", "Sipho", "Ayesha", "Johan",
    "Naledi", "Kagiso", "Zanele", "Ruan",
)  # fmt: skip


def _asks(r) -> tuple[Ask, ...]:
    """The asks, each move's results read from ``r`` by name (``None`` while the
    generator replays them)."""
    return (
        Ask(
            "block",
            (Move("ordered_block", {"n": "n"}, {"block": r["block"]}),),
            answers=("block",),
        ),
        Ask(
            "at_least",
            (
                Move("arrangements", {"n": "n"}, {"total": r["total"]}),
                Move(
                    "ordered_gap_positions",
                    {"n": "n", "at_least": "m"},
                    {"positions": r["positions"]},
                ),
                Move(
                    "ordered_favourable",
                    {"positions": "positions", "n": "n"},
                    {"event": r["event"]},
                ),
                Move(
                    "probability",
                    {"event": "event", "total": "total"},
                    {"p_at_least": r["p_at_least"]},
                ),
            ),
            answers=("event", "p_at_least"),
        ),
    )


def _givens(p: dict) -> dict:
    return {"n": p["n"], "m": p["m"]}


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model: n and m, one ask per part."""
    return ProblemModel(
        problem_id="line_order_gap_arrangement",
        givens=_givens(params),
        asks=_asks(params),
    )


def _gen(rng: random.Random) -> dict:
    n = rng.randint(*_N)
    m = rng.randint(1, n - 2)
    noun, contest = rng.choice(CONTEXTS)
    first, second = rng.sample(NAMES, 2)
    drawn = {"n": n, "m": m}
    blank = ProblemModel(
        "line_order_gap_arrangement",
        _givens(drawn),
        _asks(defaultdict(lambda: None)),  # results come from the replay
    )
    return {
        **drawn,
        "noun": noun,
        "contest": contest,
        "first": first,
        "second": second,
        **replay(blank, OPS),
    }


line_order_gap_arrangement = Problem(
    id="line_order_gap_arrangement",
    type_id="counting_arrangements",
    name="A finishing order: a pair adjacent in a set order, then m or more between",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 2,
            "param_key": "block",
            "part": "block",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 2,
            "param_key": "event",
            "part": "at_least",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "p_at_least",
            "part": "at_least",
        },
    ],
    # the paper's 6 marks are 5 engine-graded; the anchor's marks are checked
    # against the verifier's total, so it records none
    corpus_anchor=CorpusAnchor(paper="2025 November P1", question="11.3"),
)
