"""
Roots read off a factorised equation — ``factorised_roots`` (2024 Nov P1 1.1.1,
2 marks).

Printed: k·(x − m)(x − n) = 0, already factorised, with k a constant (printed
only when it is not 1) and a factor x − 0 printed as x. Asked: solve for x.

**The method is the model.** The constant k is not 0, so it cannot make the
product 0; each linear factor set to 0 gives a root; the roots together are the
answer (the zero-product rule, read off without expanding).

**The draw.** Half the draws are the source's shape, x(x − n) = 0, with n from
±1 to ±12; the other half two binomials (x − m)(x − n) with m and n from ±1 to
±9, either sign, so the roots' signs flip from the factors'. k is 1 most of the
time and 2, 3 or −1 otherwise: a constant in front changes nothing, which is a
thing to know. m = n (one root, twice) is well-posed and kept at its natural
rate; the memo says so. The source: x(x − 3) = 0, x = 0 or x = 3.

Engine-graded: the roots as a set, 1 mark each (partial credit), as the memo
gives them.
"""

from __future__ import annotations

import random
from collections import defaultdict

from content.steps import zero_product
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = zero_product.OPS

SHAPES = ("common", "binomials")
COMMON_ROOTS = [n for n in range(-12, 13) if n]
BINOMIAL_ROOTS = [n for n in range(-9, 10) if n]
CONSTANTS = (1, 1, 1, 1, 1, 2, 3, -1)


def _asks(r) -> tuple[Ask, ...]:
    """The one ask, each move's results read from ``r`` by name (``None`` while
    the generator replays them)."""
    return (
        Ask(
            "solve",
            (
                Move("nonzero", {"k": "k"}, {"k_nonzero": r["k_nonzero"]}),
                Move("zero_of", {"f": "first"}, {"first_root": r["first_root"]}),
                Move("zero_of", {"f": "second"}, {"second_root": r["second_root"]}),
                Move(
                    "either",
                    {"first": "first_root", "second": "second_root"},
                    {"roots": r["roots"]},
                ),
            ),
            answers=("roots",),
        ),
    )


def _givens(p: dict) -> dict:
    return {
        "k": p["k"],
        "first": zero_product.factor(p["m"]),
        "second": zero_product.factor(p["n"]),
    }


def model(params: dict) -> ProblemModel:
    """The printed equation as a problem model: k and the two linear factors."""
    return ProblemModel("factorised_roots", _givens(params), _asks(params))


def solve(drawn: dict) -> dict:
    """The drawn equation with every move's result."""
    blank = ProblemModel(
        "factorised_roots", _givens(drawn), _asks(defaultdict(lambda: None))
    )
    return {**drawn, **replay(blank, OPS)}


def _gen(rng: random.Random) -> dict:
    if rng.choice(SHAPES) == "common":
        m, n = 0, rng.choice(COMMON_ROOTS)
    else:
        m, n = rng.choice(BINOMIAL_ROOTS), rng.choice(BINOMIAL_ROOTS)
    return solve({"k": rng.choice(CONSTANTS), "m": m, "n": n})


def source_params() -> dict:
    """The source's equation (2024 Nov P1 1.1.1): x(x − 3) = 0."""
    return solve({"k": 1, "m": 0, "n": 3})


factorised_roots = Problem(
    id="factorised_roots",
    type_id="zero_product",
    name="Read the roots off a factorised quadratic equal to zero",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "set_equality",
            "marks_possible": 2,
            "param_key": "roots",
            "part": "solve",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2024 Nov P1", question="1.1.1", marks=2),
)
