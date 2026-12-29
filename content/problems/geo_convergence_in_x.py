"""
Sequences & series: ``geo_convergence_in_x`` (the shape of 2022 May/June P1 3.2): the
values of x for which a geometric series with x in its ratio converges.

**The method.** r = T₂/T₁; the series converges when −1 < r < 1; solve that for x.
Graded: r (1) and the values of x (2: the inequality and its solution).

**The draw.** The first term is a number a and r = ±(px + q)/s, with p = 1 or 2, s from
1 to 5, q from −9 to 9 and no factor common to p, q and s.
a = c·sʲ with c from 1 to 4 and j from 0 to 2, so the ratio is not always the second
term's own fraction. Kept when both ends of the interval are whole, as the source's are;
that is why p stops at 2: with a larger one they are whole only when p divides out.
The bounds are never included: r = ±1 does not converge. Where r is 0 inside the
interval the series is a + 0 + 0 + …, which converges, as the memos take it.
"""

from __future__ import annotations

import math
import random

import sympy

from content.steps import sequences
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import Problem

OPS = sequences.OPS
_ID = "geo_convergence_in_x"
x = sequences.pattern_x


def _asks(r: dict) -> tuple[Ask, ...]:
    return (
        Ask(
            "values",
            (
                Move("ratio_of", {"first": "t1", "second": "t2"}, {"r": r.get("r")}),
                Move("converges_for", {"r": "r"}, {"values": r.get("values")}),
            ),
            answers=("r", "values"),
        ),
    )


def _givens(p: dict) -> dict:
    r = sympy.Rational(p["sign"], p["s"]) * (p["p"] * x + p["q"])
    return {"t1": p["a"], "t2": p["a"] * r, "t3": p["a"] * r**2}


def drawn(a: int, sign: int, p: int, q: int, s: int) -> dict:
    """The params for first term a and ratio sign·(px + q)/s, worked out by the model's
    own moves."""
    given = {"a": a, "sign": sign, "p": p, "q": q, "s": s}
    return {**given, **replay(ProblemModel(_ID, _givens(given), _asks({})), OPS)}


def model(p: dict) -> ProblemModel:
    """The first three terms, their ratio in x, and where it lies between −1 and 1."""
    return ProblemModel(_ID, _givens(p), _asks(p))


def _gen(rng: random.Random) -> dict:
    while True:
        p, s, q = rng.choice((1, 2)), rng.randint(1, 5), rng.randint(-9, 9)
        if math.gcd(p, q, s) == 1 and (s - q) % p == 0 and (-s - q) % p == 0:
            break
    a = rng.randint(1, 4) * s ** rng.randint(0, 2)
    return drawn(a, rng.choice((1, -1)), p, q, s)


geo_convergence_in_x = Problem(
    id=_ID,
    type_id="geometric_series",
    name="Find the values of x for which a geometric series converges",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "r",
            "pad": "expression",
        },
        {"kind": "set_solution", "marks_possible": 2, "param_key": "values"},
    ],
)
