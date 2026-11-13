"""
Probability, a two-stage tree — ``conditional_tree`` (2023 Nov P1 10.2, 6 marks).

Printed: the chance of a first event as a whole percentage, and the chance of a
second event after it happens and after it does not, each a whole percentage. Two
parts on the one stem:

    tree   draw the tree, a probability on every branch: the first fork p and
           1 − p, then after each its q and 1 − q                            (3)
    total  the chance of the second event (or of it not happening, as the source
           asks): the two paths to it, each a product, added                 (3)

**The method is the model.** Each fork's other branch is 1 minus the given one;
along a path the branches multiply; the two paths to the outcome add.

**The draw.** Each percentage is 1 to 99 — 0 or 100 would leave a branch that never
happens. The two conditional chances may be equal (the stages are then
independent, a well-posed coincidence at its natural rate). The outcome asked is
the second event or its complement, evenly. Answers are exact: products of
hundredths, at most four decimal places (the source: 5 %, 72 %, 35 %, asked the
complement, 0,6315).

Engine-graded: each fork's other branch (all 3 of the tree's marks) and the
outcome's probability (1 of 3 on that part). The two products substituted are
hand-marked.
"""

from __future__ import annotations

import random
from collections import defaultdict

import sympy

from content.steps import trees
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = trees.OPS

PERCENTS = range(1, 100)
ASKS = ("yes", "not")

# What the two stages are, in our own words: the first event's sentence, its two
# conditional openings, the second event's sentence and its negation, and the four
# short branch labels (first, not first, second, not second). Display only.
CONTEXTS: tuple[dict, ...] = (
    {
        "first": "it rains on the day of a school's athletics meeting",
        "if_yes": "If it rains",
        "if_no": "If it does not rain",
        "second": "the meeting is postponed",
        "second_not": "the meeting is NOT postponed",
        "labels": ("Rain", "No rain", "Postponed", "Not postponed"),
    },
    {
        "first": "the early taxi leaves the rank late",
        "if_yes": "When it leaves late",
        "if_no": "When it leaves on time",
        "second": "a passenger on it is late for work",
        "second_not": "a passenger on it is NOT late for work",
        "labels": ("Taxi late", "Taxi on time", "Late", "Not late"),
    },
    {
        "first": "a learner goes to the holiday revision camp",
        "if_yes": "For a learner who goes",
        "if_no": "For a learner who does not go",
        "second": "the learner passes the trial examination",
        "second_not": "the learner does NOT pass the trial examination",
        "labels": ("Camp", "No camp", "Pass", "Fail"),
    },
    {
        "first": "a farm's borehole pump is serviced in a given month",
        "if_yes": "In a month when it is serviced",
        "if_no": "In a month when it is not serviced",
        "second": "the pump breaks down that month",
        "second_not": "the pump does NOT break down that month",
        "labels": ("Serviced", "Not serviced", "Breaks", "Runs"),
    },
    {
        "first": "load-shedding is scheduled on an evening",
        "if_yes": "On an evening with load-shedding",
        "if_no": "On an evening without it",
        "second": "a family cooks on its gas stove",
        "second_not": "the family does NOT cook on its gas stove",
        "labels": ("Load-shedding", "No load-shedding", "Gas", "No gas"),
    },
)


def _asks(r, ask: str) -> tuple[Ask, ...]:
    """The two parts, each move's results read from ``r`` by name (``None`` while
    the generator replays them). ``ask`` is "yes" (the second event) or "not"."""
    a, b = ("q1", "q2") if ask == "yes" else ("q1_not", "q2_not")
    return (
        Ask(
            "tree",
            (
                Move("complement", {"p": "p"}, {"p_not": r["p_not"]}),
                Move("complement", {"p": "q1"}, {"q1_not": r["q1_not"]}),
                Move("complement", {"p": "q2"}, {"q2_not": r["q2_not"]}),
            ),
            # each fork's other branch is graded; the drawing itself is not
            answers=("p_not", "q1_not", "q2_not"),
        ),
        Ask(
            "total",
            (
                Move(
                    "path", {"first": "p", "second": a}, {"via_first": r["via_first"]}
                ),
                Move(
                    "path",
                    {"first": "p_not", "second": b},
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
    return {key: sympy.Rational(p[f"{key}_pct"], 100) for key in ("p", "q1", "q2")}


def model(params: dict) -> ProblemModel:
    """The drawn stem as a problem model: three percentages, one ask per part."""
    return ProblemModel(
        problem_id="conditional_tree",
        givens=_givens(params),
        asks=_asks(params, params["ask"]),
    )


def _gen(rng: random.Random) -> dict:
    drawn = {
        "p_pct": rng.choice(PERCENTS),
        "q1_pct": rng.choice(PERCENTS),
        "q2_pct": rng.choice(PERCENTS),
        "ask": rng.choice(ASKS),
        "context": rng.randrange(len(CONTEXTS)),
    }
    blank = ProblemModel(
        "conditional_tree",
        _givens(drawn),
        _asks(defaultdict(lambda: None), drawn["ask"]),
    )
    return {**drawn, **_givens(drawn), **replay(blank, OPS)}


conditional_tree = Problem(
    id="conditional_tree",
    type_id="tree_probability",
    name="A two-stage tree from percentages: draw it, then the chance of an outcome",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": key,
            "part": part,
        }
        for key, part in (
            ("p_not", "tree"),
            ("q1_not", "tree"),
            ("q2_not", "tree"),
            ("answer", "total"),
        )
    ],
    # the paper's 6 marks are 4 engine-graded; the anchor's marks are checked
    # against the verifier's total, so it records none
    corpus_anchor=CorpusAnchor(paper="2023 Nov P1", question="10.2"),
)
