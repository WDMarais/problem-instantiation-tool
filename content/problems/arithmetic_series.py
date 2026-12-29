"""
Sequences & series — ``arithmetic_series`` (2023 November P1 2.1; 2024 November
P1 2.1): one arithmetic series asked several ways, with a paper picking the parts
its source asks.

Printed: the series, either as its first three terms (a + (a + d) + (a + 2d) + …)
or with a and d stated in words and its number of terms k (the template's
``display="stated"``). Asked:

- **term**: d from the terms, then Tₖ = a + (k − 1)d;
- **sum**: Sₖ = k/2 [2a + (k − 1)d];
- **which_term**: Tₙ = dn + (a − d) set equal to a printed value v, solved for n;
- **added_sigma**: the series is extended to N terms, whose sum S_N is printed.
  The terms added are Σ from n = k + 1 to N of Tₙ, and they sum to S_N − Sₖ. Only
  that value is graded: the Σ itself has more than one right form (the memo also
  accepts the sum re-indexed from n = 1), so it is marked by hand.

**The method is the model.** The generator draws a, d, k, the term number behind
v and N, then replays ``model()``'s moves through ``content.steps.sequences`` for
every answer.

**The draw.** a from −20 to 20 and d from ±1 to ±10: the source's are 7 and 5.
k from 10 to 100 (the source's are 91 and 20). The term number behind v is from
10 to 150 and is not k, so that part does not repeat the term part's answer. N is
10 to 80 more than k (the source extends 20 to 75). Nothing is rejected: every
draw is well posed.
"""

from __future__ import annotations

import random
from collections import defaultdict

from content.steps import sequences
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = sequences.OPS
_D = [d for d in range(-10, 11) if d != 0]


def _asks(r) -> tuple[Ask, ...]:
    """The asks, each move's results read from ``r`` by name (``None`` for each
    while the generator replays them)."""
    return (
        Ask(
            "term",
            (
                Move("common_difference", {"terms": "terms"}, {"d": r["d"]}),
                Move("arith_term", {"a": "a", "d": "d", "k": "k"}, {"T_k": r["T_k"]}),
            ),
            answers=("d", "T_k"),
        ),
        Ask(
            "sum",
            (
                Move("common_difference", {"terms": "terms"}, {"d": r["d"]}),
                Move("arith_sum", {"a": "a", "d": "d", "k": "k"}, {"S_k": r["S_k"]}),
            ),
            answers=("S_k",),
        ),
        Ask(
            "which_term",
            (
                Move("common_difference", {"terms": "terms"}, {"d": r["d"]}),
                Move(
                    "arith_general_term",
                    {"a": "a", "d": "d"},
                    {"general_term": r["general_term"]},
                ),
                Move(
                    "which_term",
                    {"general_term": "general_term", "value": "value"},
                    {"n_value": r["n_value"]},
                ),
            ),
            answers=("general_term", "n_value"),
        ),
        Ask(
            "added_sigma",
            (
                Move("common_difference", {"terms": "terms"}, {"d": r["d"]}),
                Move("arith_sum", {"a": "a", "d": "d", "k": "k"}, {"S_k": r["S_k"]}),
                Move(
                    "subtract", {"whole": "S_N", "part": "S_k"}, {"added": r["added"]}
                ),
            ),
            answers=("added",),
        ),
    )


def _givens(p: dict) -> dict:
    a, d = p["a"], p["d_drawn"]
    return {
        "terms": (a, a + d, a + 2 * d),
        "a": a,
        "k": p["k"],
        "value": p["value"],
        "N": p["N"],
        "S_N": p["S_N"],
    }


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model. The givens are what the stem and
    the parts print: the first three terms (or a and d in words, the same
    numbers), k, v, N and S_N. One ask per part."""
    return ProblemModel(
        problem_id="arithmetic_series", givens=_givens(params), asks=_asks(params)
    )


def _gen(rng: random.Random) -> dict:
    a = rng.randint(-20, 20)
    d = rng.choice(_D)
    k = rng.randint(10, 100)
    n_value = rng.choice([m for m in range(10, 151) if m != k])
    big_n = k + rng.randint(10, 80)
    drawn = {
        "a": a,
        "d_drawn": d,
        "k": k,
        "value": sequences.arith_term(a, d, n_value),
        "N": big_n,
        "S_N": sequences.arith_sum(a, d, big_n),
    }
    blank = ProblemModel(
        "arithmetic_series", _givens(drawn), _asks(defaultdict(lambda: None))
    )
    return {**drawn, **replay(blank, OPS)}


def _step(key: str, part: str, **extra) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": 1,
        "param_key": key,
        "part": part,
        **extra,
    }


arithmetic_series = Problem(
    id="arithmetic_series",
    type_id="arithmetic_series",
    name="One arithmetic series: a far term, a sum, which term, the added terms",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("d", "term", pad="number", asks="$d$"),
        _step("T_k", "term", pad="number", asks="the term"),
        _step("S_k", "sum", pad="number"),
        _step("general_term", "which_term", pad="expression", asks="$T_n$"),
        _step("n_value", "which_term", pad="number", asks="$n$"),
        _step(
            "added", "added_sigma", pad="number", asks="what the added terms add up to"
        ),
    ],
    corpus_anchor=CorpusAnchor(paper="2023 November P1", question="2.1", marks=8),
)
