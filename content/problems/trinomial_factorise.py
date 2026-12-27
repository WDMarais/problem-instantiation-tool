"""
``trinomial_factorise``: factorise ax² + bx + c where a ≠ 1 and the three terms share
no factor, as 6x² + 11x − 10 = (2x + 5)(3x − 2).

The gap it fills: ``monic_factorise`` has a = 1, and ``quadratic_factor`` has whole
roots, so its trinomial is always a monic one times a. Neither shows that a student
can place the factors of a. It is not from a paper, so it has no corpus anchor.

The method in the memo: ac and b give two numbers m and n (mn = ac, m + n = b); bx is
split into mx + nx; the pairs' common factors come out, then the shared bracket. A
student may as well try brackets until one works, so the card grades the product alone
(1 mark), and the model has one move for it. Only the brackets are asked for: solving
would bring in fractional roots, and is ``zero_product``'s practice.

The draw: (px + q)(rx + s) with p, r from 1 to 5, not both 1, and q, s ±1 to ±9.

- p and q share no factor, nor do r and s: then a, b and c share none either (Gauss's
  lemma), so (px + q)(rx + s) is complete and a common factor is never the first step.
- b ≠ 0: without its middle term it is a difference of squares, a different move.
- |ac| ≤ 120, as m and n are searched for by hand among its factor pairs.
- A perfect square, (2x + 3)², stays at its natural rate; the memo writes it as one.
"""

from __future__ import annotations

import math
import random

import sympy

from content.steps import factorising
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import Problem

X = sympy.Symbol("x")

OPS = factorising.OPS

_MAX_AC = 120


def model(params: dict) -> ProblemModel:
    """The printed ax² + bx + c as a problem model: its two brackets."""
    p, q, r, s = (params[k] for k in "pqrs")
    return ProblemModel(
        "trinomial_factorise",
        {k: params[k] for k in "abc"},
        (
            Ask(
                "factorise",
                (
                    Move(
                        "trinomial",
                        {"a": "a", "b": "b", "c": "c"},
                        {"factors": frozenset({p * X + q, r * X + s})},
                    ),
                ),
                answers=("factors",),
            ),
        ),
    )


def _gen(rng: random.Random) -> dict:
    while True:
        p, r = rng.randint(1, 5), rng.randint(1, 5)
        q, s = (rng.choice([-1, 1]) * rng.randint(1, 9) for _ in range(2))
        a, b, c = p * r, p * s + q * r, q * s
        if a == 1 or b == 0 or abs(a * c) > _MAX_AC:
            continue
        if math.gcd(p, q) == 1 and math.gcd(r, s) == 1:
            break
    return {
        "p": p,
        "q": q,
        "r": r,
        "s": s,
        "a": a,
        "b": b,
        "c": c,
        "answer": (p * X + q) * (r * X + s),
    }


trinomial_factorise = Problem(
    id="trinomial_factorise",
    type_id="quadratic_expression",
    name="Factorise a trinomial  ax² + bx + c, a ≠ 1",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={
        "kind": "symbolic_equality",
        # the trinomial copied back equals its factorised form, but isn't one
        "answer_form": "factorised",
        "marks_possible": 1,
    },
)
