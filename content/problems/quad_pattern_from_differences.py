"""
Sequences & series — ``quad_pattern_from_differences`` (2024 November P1 2.2): a
quadratic pattern given only through its first differences, asked for the term
before a printed far term, then for its general term once one more term is
known.

Printed: the first three first differences f₁; f₁ + s; f₁ + 2s; …, a far term
T_K, and (in the second part) a term Tₘ. Asked:

- **previous**: the first differences form an arithmetic sequence with difference
  s, so T_K − T_{K−1} is its (K − 1)th term, f₁ + (K − 2)s; T_{K−1} is T_K less
  that;
- **general_term**: 2a = s, 3a + b = f₁, then c from Tₘ = am² + bm + c.

**The method is the model.** The generator draws f₁, s, c, K and m, then replays
``model()``'s moves through ``content.steps.sequences`` for every answer.

**The draw.** f₁ from −10 to 10 and s from ±1 to ±6 (the source's are 1 and 2).
An odd s makes a and b halves; the terms stay whole, since
Tₙ = s·n(n − 3)/2 + f₁n + c and n(n − 3) is even. c from −30 to 30 (the source's
is 29). K from 20 to 120 (the source's is 99) and m from 1 to 6 (the source's is
3). Nothing is rejected: every draw is well posed.
"""

from __future__ import annotations

import random
from collections import defaultdict

from content.steps import sequences
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = sequences.OPS
_S = [s for s in range(-6, 7) if s != 0]


def _asks(r) -> tuple[Ask, ...]:
    """The asks, each move's results read from ``r`` by name (``None`` for each
    while the generator replays them)."""
    return (
        Ask(
            "previous",
            (
                Move("common_difference", {"terms": "firsts"}, {"s": r["s"]}),
                Move(
                    "difference_into",
                    {"f1": "f1", "s": "s", "k": "K"},
                    {"f_into": r["f_into"]},
                ),
                Move(
                    "subtract",
                    {"whole": "T_K", "part": "f_into"},
                    {"T_prev": r["T_prev"]},
                ),
            ),
            answers=("f_into", "T_prev"),
        ),
        Ask(
            "general_term",
            (
                Move("common_difference", {"terms": "firsts"}, {"s": r["s"]}),
                Move("quad_a", {"s": "s"}, {"a": r["a"]}),
                Move("quad_b", {"a": "a", "f1": "f1"}, {"b": r["b"]}),
                Move(
                    "quad_c",
                    {"a": "a", "b": "b", "m": "m", "t_m": "T_m"},
                    {"c": r["c"]},
                ),
                Move(
                    "quad_general_term",
                    {"a": "a", "b": "b", "c": "c"},
                    {"general_term": r["general_term"]},
                ),
            ),
            answers=("a", "b", "general_term"),
        ),
    )


def _givens(p: dict) -> dict:
    f1, s = p["f1"], p["s_drawn"]
    return {
        "firsts": (f1, f1 + s, f1 + 2 * s),
        "f1": f1,
        "K": p["K"],
        "T_K": p["T_K"],
        "m": p["m"],
        "T_m": p["T_m"],
    }


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model. The givens are what the card
    prints: the first three first differences, K and T_K, m and Tₘ. One ask per
    part."""
    return ProblemModel(
        problem_id="quad_pattern_from_differences",
        givens=_givens(params),
        asks=_asks(params),
    )


def _term(f1: int, s: int, c: int, k: int) -> int:
    # Tₙ = s·n(n − 3)/2 + f₁·n + c; n(n − 3) is even, so this is exact
    return s * k * (k - 3) // 2 + f1 * k + c


def _gen(rng: random.Random) -> dict:
    f1 = rng.randint(-10, 10)
    s = rng.choice(_S)
    c = rng.randint(-30, 30)
    big_k = rng.randint(20, 120)
    m = rng.randint(1, 6)
    drawn = {
        "f1": f1,
        "s_drawn": s,
        "c_drawn": c,
        "K": big_k,
        "T_K": _term(f1, s, c, big_k),
        "m": m,
        "T_m": _term(f1, s, c, m),
    }
    blank = ProblemModel(
        "quad_pattern_from_differences",
        _givens(drawn),
        _asks(defaultdict(lambda: None)),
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


quad_pattern_from_differences = Problem(
    id="quad_pattern_from_differences",
    type_id="quad_pattern_from_differences",
    name="A quadratic pattern from its first differences: a term, the general term",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step(
            "f_into",
            "previous",
            pad="number",
            asks="the difference between the two terms",
        ),
        _step("T_prev", "previous", pad="number", asks="the term"),
        _step("a", "general_term", pad="number", asks="$a$"),
        _step("b", "general_term", pad="number", asks="$b$"),
        _step("general_term", "general_term", pad="expression", items=40, asks="$T_n$"),
    ],
    corpus_anchor=CorpusAnchor(paper="2024 November P1", question="2.2", marks=8),
)
