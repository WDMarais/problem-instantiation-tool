"""
Probability, a two-stage tree from fractions — ``fraction_tree_complete``
(Cambridge 0580 2025 specimen P4 7, 6 marks).

Printed: the chance of a first event on any day, and the chance of a second event
after it happens and after it does not, each a fraction; a tree with only the first
event's branch and the second event's branch after it filled in. Three parts:

    expected  in a period of n days, on how many is the first event expected  (1)
    tree      complete the tree: the four blank branches                      (2)
    total     the chance of the second event on any day                       (3)

**The method is the model**, on the tree ops ``conditional_tree`` uses: the
expected count is n times the chance; each fork's other branch is 1 minus the
given one; along a path the branches multiply; the two paths to the outcome add.

**The draw.** Each chance is a fraction in lowest terms with a denominator 2 to 10
(0 or 1 would leave a branch that never happens). The two conditional chances may
be equal (the stages are then independent, a well-posed coincidence at its natural
rate). The period n is a multiple of the first chance's denominator from 10 to 120
days, so the count asked "on how many days" is whole (the source: 1/3, 3/5, 3/4,
60 days).

Engine-graded: the expected count (1) and the total (all 3: a correct answer earns
the M2 with it, as Cambridge marks). Completing the tree is hand-marked: its M1
is "two or three of the four right", which no one-value step can grade.
"""

from __future__ import annotations

import random
from collections import defaultdict
from math import gcd

import sympy

from content.steps import trees
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = trees.OPS

FRACTIONS: tuple[sympy.Rational, ...] = tuple(
    sympy.Rational(a, b) for b in range(2, 11) for a in range(1, b) if gcd(a, b) == 1
)
DAYS = range(10, 121)

# The two daily events, in our own words: the first event's clause, the same
# after "expect", its two
# conditional openings, the second event's clause, and the four short branch
# labels (first, not first, second, not second). Display only.
CONTEXTS: tuple[dict, ...] = (
    {
        "first": "it is windy",
        "expect": "it to be windy",
        "if_yes": "When it is windy",
        "if_no": "When it is not windy",
        "second": "Tomas goes sailing",
        "labels": ("Windy", "Not windy", "Sails", "No sail"),
    },
    {
        "first": "the morning train is delayed",
        "expect": "the train to be delayed",
        "if_yes": "When the train is delayed",
        "if_no": "When it is not delayed",
        "second": "Priya is late for work",
        "labels": ("Delayed", "On time", "Late", "Not late"),
    },
    {
        "first": "the bakery has fresh rolls",
        "expect": "the bakery to have fresh rolls",
        "if_yes": "When it has fresh rolls",
        "if_no": "When it does not",
        "second": "Jonas buys his lunch there",
        "labels": ("Fresh", "Not fresh", "Buys", "No buy"),
    },
    {
        "first": "it is sunny",
        "expect": "it to be sunny",
        "if_yes": "When it is sunny",
        "if_no": "When it is not sunny",
        "second": "Mei cycles to work",
        "labels": ("Sunny", "Not sunny", "Cycles", "No cycle"),
    },
)


def _asks(r) -> tuple[Ask, ...]:
    """The three parts, each move's results read from ``r`` by name (``None``
    while the generator replays them)."""
    return (
        Ask(
            "expected",
            (Move("expected", {"n": "n", "p": "p"}, {"expected": r["expected"]}),),
            answers=("expected",),
        ),
        Ask(
            "tree",
            (
                Move("complement", {"p": "p"}, {"p_not": r["p_not"]}),
                Move("complement", {"p": "q1"}, {"q1_not": r["q1_not"]}),
                Move("complement", {"p": "q2"}, {"q2_not": r["q2_not"]}),
            ),
            # hand-marked: "two or three of the four" is not a one-value step
            answers=(),
        ),
        Ask(
            "total",
            (
                Move(
                    "path",
                    {"first": "p", "second": "q1"},
                    {"via_first": r["via_first"]},
                ),
                Move(
                    "path",
                    {"first": "p_not", "second": "q2"},
                    {"via_other": r["via_other"]},
                ),
                Move(
                    "either",
                    {"one": "via_first", "other": "via_other"},
                    {"answer": r["answer"]},
                ),
            ),
            answers=("answer",),
        ),
    )


def _givens(p: dict) -> dict:
    return {key: p[key] for key in ("n", "p", "q1", "q2")}


def model(params: dict) -> ProblemModel:
    """The drawn stem as a problem model: a period, three fractions, one ask per
    part."""
    return ProblemModel(
        problem_id="fraction_tree_complete",
        givens=_givens(params),
        asks=_asks(params),
    )


def _gen(rng: random.Random) -> dict:
    p = rng.choice(FRACTIONS)
    drawn = {
        "p": p,
        "q1": rng.choice(FRACTIONS),
        "q2": rng.choice(FRACTIONS),
        "n": rng.choice([d for d in DAYS if d % p.q == 0]),
        "context": rng.randrange(len(CONTEXTS)),
    }
    blank = ProblemModel(
        "fraction_tree_complete", _givens(drawn), _asks(defaultdict(lambda: None))
    )
    return {**drawn, **replay(blank, OPS)}


fraction_tree_complete = Problem(
    id="fraction_tree_complete",
    type_id="tree_probability",
    name="A two-stage tree from fractions: the expected count, the tree, the total",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "expected",
            "part": "expected",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 3,
            "param_key": "answer",
            "part": "total",
        },
    ],
    # the paper's 6 marks are 4 engine-graded; the anchor's marks are checked
    # against the verifier's total, so it records none
    corpus_anchor=CorpusAnchor(paper="Cambridge 0580 2025 specimen P4", question="7"),
)
