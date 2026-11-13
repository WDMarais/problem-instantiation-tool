"""
Probability, counting — ``line_gap_arrangement`` (2023 Nov P1 10.3, 5 marks).

n distinct people (or things) are arranged at random in a line, and two of them are
picked out: the two youngest, the two captains. Asked, in the source's order:

    all   how many ways the n can stand in the line: n!                      (1)
    gap   the probability that exactly k others stand between the two       (4)

**The method is the model.** The pair and the k between them fill k + 2 places, so
the first of the pair stands in one of n − k − 1 places; the pair can swap (× 2)
and the other n − 2 fill the rest in (n − 2)! ways. P = n(E) / n!, which reduces to
2(n − k − 1) / (n(n − 1)).

**The draw.** n from 6 to 12 (the source's 10 sits inside; 12! is still a number a
calculator shows whole) and k from 0 to n − 2, every gap the line has room for.
k = 0 is "next to each other" and k = n − 2 puts the pair at the two ends, with one
position: both are well-posed and kept at their natural rate, the card wording the
first in plain words. Nothing is rejected.

Engine-graded: n! and the probability (2 of 5). The positions, the × 2 and the
(n − 2)! are hand-marked working.
"""

from __future__ import annotations

import random
from collections import defaultdict

from content.steps import counting
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = counting.OPS
_N = (6, 12)

# Display only: (singular, plural, how they are arranged, the picked-out pair as
# a whole noun phrase, since "captains" are players already).
CONTEXTS: tuple[tuple[str, str, str, str], ...] = (
    (
        "learner",
        "learners",
        "stand randomly in a line, one behind the other",
        "2 youngest learners",
    ),
    (
        "player",
        "players",
        "stand randomly in a row for a team photograph",
        "2 captains",
    ),
    (
        "friend",
        "friends",
        "sit randomly in a row of seats at a concert",
        "2 oldest friends",
    ),
    (
        "runner",
        "runners",
        "line up randomly side by side at the start",
        "2 fastest runners",
    ),
)


def _asks(r) -> tuple[Ask, ...]:
    """The asks, each move's results read from ``r`` by name (``None`` while the
    generator replays them)."""
    return (
        Ask(
            "all",
            (Move("arrangements", {"n": "n"}, {"total": r["total"]}),),
            answers=("total",),
        ),
        Ask(
            "gap",
            (
                Move(
                    "pair_positions",
                    {"n": "n", "gap": "k"},
                    {"positions": r["positions"]},
                ),
                Move(
                    "favourable",
                    {"positions": "positions", "n": "n"},
                    {"event": r["event"]},
                ),
                Move(
                    "probability",
                    {"event": "event", "total": "total"},
                    {"p_gap": r["p_gap"]},
                ),
            ),
            answers=("p_gap",),
        ),
    )


def _givens(p: dict) -> dict:
    return {"n": p["n"], "k": p["k"]}


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model: n and k, one ask per part. The env is
    shared, so the probability reads 10.3.1's n!."""
    return ProblemModel(
        problem_id="line_gap_arrangement",
        givens=_givens(params),
        asks=_asks(params),
    )


def _gen(rng: random.Random) -> dict:
    n = rng.randint(*_N)
    k = rng.randint(0, n - 2)
    one, noun, setting, pair = rng.choice(CONTEXTS)
    drawn = {"n": n, "k": k}
    blank = ProblemModel(
        "line_gap_arrangement",
        _givens(drawn),
        _asks(defaultdict(lambda: None)),  # results come from the replay
    )
    return {
        **drawn,
        "one": one,
        "noun": noun,
        "setting": setting,
        "pair": pair,
        **replay(blank, OPS),
    }


line_gap_arrangement = Problem(
    id="line_gap_arrangement",
    type_id="counting_arrangements",
    name="People in a line: all arrangements, and exactly k between two named",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "total",
            "part": "all",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "p_gap",
            "part": "gap",
        },
    ],
    # the paper's 5 marks are 2 engine-graded; the anchor's marks are checked
    # against the verifier's total, so it records none
    corpus_anchor=CorpusAnchor(paper="2023 Nov P1", question="10.3"),
)
