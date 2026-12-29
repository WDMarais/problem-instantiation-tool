"""
Sequences & series — ``quad_pattern_show`` (2023 November P1 2.2): a quadratic
pattern given by its first term and first two first differences, with three
show-thats.

Printed: T₁, T₂ − T₁ = f₁ and T₃ − T₂ = f₂. Asked, each with its result printed:

- **show_term**: Tₚ = v. The second difference is s = f₂ − f₁; the first
  differences carry on f₁ + s, f₁ + 2s, …, and Tₚ is T₁ plus the first p − 1;
- **show_general**: Tₙ = an² + bn + c, from 2a = s, 3a + b = f₁, a + b + c = T₁;
- **show_monotone**: the pattern is increasing (or decreasing) for all n ∈ ℕ.
  The source's memo differentiates: Tₙ′ = 2an + b keeps one sign for n > −b/2a.

A show-that's result is printed, so it is never graded. Graded: the last first
difference added in show_term, and Tₙ′ and its boundary in show_monotone. Nothing
in show_general can be graded, since a, b and c can be read off the printed Tₙ.

**The method is the model.** The generator draws T₁, s, f₁ and p, then replays
``model()``'s moves through ``content.steps.sequences`` for every answer.

**The draw.** s from ±1 to ±12 (the source's is 12); an odd s makes a and b
halves while the terms stay whole. The monotone part has to be true, and true by
the memo's method, so the boundary −b/2a must fall below 1. That holds exactly when
f₁ − s/2 has the sign of s, and f₁ is drawn from the 20 whole numbers on that side
of s/2 (the source's 9 is above 6). This limit is what keeps the part well posed,
not a cosmetic clamp. T₁ from −20 to 20 (the source's is 3) and p from 4 to 8 (the
source's is 5).
"""

from __future__ import annotations

import random
from collections import defaultdict

from content.steps import sequences
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = sequences.OPS
_S = [s for s in range(-12, 13) if s != 0]
_ID = "quad_pattern_show"


def _asks(r) -> tuple[Ask, ...]:
    """The asks, each move's results read from ``r`` by name (``None`` for each
    while the generator replays them)."""
    s = Move("common_difference", {"terms": "firsts"}, {"s": r["s"]})
    return (
        Ask(
            "show_term",
            (
                s,
                Move(
                    "difference_into",
                    {"f1": "f1", "s": "s", "k": "p"},
                    {"f_last": r["f_last"]},
                ),
                Move(
                    "term_by_differences",
                    {"t1": "t1", "f1": "f1", "s": "s", "k": "p"},
                    {"T_p": r["T_p"]},
                ),
            ),
            answers=("f_last",),
        ),
        Ask(
            "show_general",
            (
                s,
                Move("quad_a", {"s": "s"}, {"a": r["a"]}),
                Move("quad_b", {"a": "a", "f1": "f1"}, {"b": r["b"]}),
                Move(
                    "quad_c_from_first", {"a": "a", "b": "b", "t1": "t1"}, {"c": r["c"]}
                ),
                Move(
                    "quad_general_term",
                    {"a": "a", "b": "b", "c": "c"},
                    {"general_term": r["general_term"]},
                ),
            ),
            answers=(),
        ),
        Ask(
            "show_monotone",
            (
                Move(
                    "derivative_n",
                    {"general_term": "claimed_general"},
                    {"dT": r["dT"]},
                ),
                Move("boundary_n", {"derivative": "dT"}, {"n_bound": r["n_bound"]}),
            ),
            answers=("dT", "n_bound"),
        ),
    )


def _givens(p: dict) -> dict:
    """What the card prints, the claims included: the student starts the monotone
    part from the printed Tₙ, so a slip in show_general does not carry into it."""
    t1, f1, s = p["t1"], p["f1"], p["s_drawn"]
    return {
        "t1": t1,
        "firsts": (f1, f1 + s),
        "f1": f1,
        "p": p["p"],
        "claimed_T_p": p["claimed_T_p"],
        "claimed_general": p["claimed_general"],
    }


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model. One ask per part."""
    return ProblemModel(problem_id=_ID, givens=_givens(params), asks=_asks(params))


def _f1_for(rng: random.Random, s: int) -> int:
    """f₁ on the side of s/2 that keeps the boundary −b/2a below 1."""
    if s > 0:
        low = s // 2 + 1  # the least whole f₁ > s/2
        return rng.randint(low, low + 19)
    high = -(-s // 2) - 1  # the greatest whole f₁ < s/2
    return rng.randint(high - 19, high)


def _gen(rng: random.Random) -> dict:
    s = rng.choice(_S)
    f1 = _f1_for(rng, s)
    t1 = rng.randint(-20, 20)
    p = rng.randint(4, 8)
    a = sequences.quad_a(s)
    b = sequences.quad_b(a, f1)
    drawn = {
        "t1": t1,
        "f1": f1,
        "s_drawn": s,
        "p": p,
        "claimed_T_p": sequences.term_by_differences(t1, f1, s, p),
        "claimed_general": sequences.quad_general_term(
            a, b, sequences.quad_c_from_first(a, b, t1)
        ),
    }
    blank = ProblemModel(_ID, _givens(drawn), _asks(defaultdict(lambda: None)))
    return {**drawn, **replay(blank, OPS)}


def _step(key: str, part: str, **extra) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": 1,
        "param_key": key,
        "part": part,
        **extra,
    }


quad_pattern_show = Problem(
    id=_ID,
    type_id=_ID,
    name="Show-thats on a quadratic pattern: a term, the general term, monotone",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step(
            "f_last",
            "show_term",
            pad="number",
            asks="the last first difference you add",
        ),
        _step("dT", "show_monotone", pad="expression", asks="$T_n'$"),
        _step(
            "n_bound",
            "show_monotone",
            pad="number",
            asks="the value of $n$ where $T_n'$ is 0",
        ),
    ],
    corpus_anchor=CorpusAnchor(paper="2023 November P1", question="2.2", marks=8),
)
