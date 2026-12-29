"""
Sequences & series: ``arith_terms_in_x``: three consecutive terms of an arithmetic
sequence, written in x; find x.

**The method.** The two differences are equal, T₂ − T₁ = T₃ − T₂, one linear equation in
x. Graded: both differences in x (1), x (2).

**The draw (backward, from the sequence).** x from −9 to 9, not 0 (at 0 the letter
adds nothing); the terms' values from an arithmetic sequence, a from −20 to 20 and d
from ±1 to ±10; then each term is px + q with p from −4 to 5 and q what is left, so
some terms may be plain numbers. Rejected: fewer than two terms with x in them, and
coefficients with p₁ − 2p₂ + p₃ = 0, where the equation loses x (no answer, or every x).
"""

from __future__ import annotations

import random

from content.steps import sequences
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import Problem

OPS = sequences.OPS
_ID = "arith_terms_in_x"
x = sequences.pattern_x


def _asks(r: dict) -> tuple[Ask, ...]:
    return (
        Ask(
            "x",
            (
                Move(
                    "gaps_in_x",
                    {"terms": "terms"},
                    {"gap_1": r.get("gap_1"), "gap_2": r.get("gap_2")},
                ),
                Move(
                    "x_from_equal",
                    {"left": "gap_1", "right": "gap_2"},
                    {"x": r.get("x")},
                ),
            ),
            answers=("gap_1", "gap_2", "x"),
        ),
    )


def drawn(ps, qs) -> dict:
    """The params for the terms p·x + q, worked out by the model's own moves."""
    terms = tuple(p * x + q for p, q in zip(ps, qs, strict=True))
    blank = ProblemModel(_ID, {"terms": terms}, _asks({}))
    return {"ps": tuple(ps), "qs": tuple(qs), "terms": terms, **replay(blank, OPS)}


def model(p: dict) -> ProblemModel:
    """The three terms in x, their two differences, and x from setting those equal."""
    return ProblemModel(_ID, {"terms": p["terms"]}, _asks(p))


def _gen(rng: random.Random) -> dict:
    value = rng.choice([v for v in range(-9, 10) if v])
    a, d = rng.randint(-20, 20), rng.choice([d for d in range(-10, 11) if d])
    while True:
        ps = [rng.randint(-4, 5) for _ in range(3)]
        if ps[0] - 2 * ps[1] + ps[2] and sum(p != 0 for p in ps) >= 2:
            break
    return drawn(ps, [a + i * d - p * value for i, p in enumerate(ps)])


def _step(key: str, marks: int, **extra) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": marks,
        "param_key": key,
        "rel_tol": 1e-9,  # x exactly, or a decimal right to 0,005
        **extra,
    }


arith_terms_in_x = Problem(
    id=_ID,
    type_id="arithmetic_sequence",
    name="Find x from three consecutive terms of an arithmetic sequence",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("gap_1", 1, pad="expression", asks="$T_2 - T_1$"),
        _step("gap_2", 1, pad="expression", asks="$T_3 - T_2$"),
        _step("x", 1, pad="number", asks="$x$"),
    ],
)
