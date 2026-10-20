"""
Algebra — ``surd_identity_coefficients``: equate the rational and the surd parts of
a surd identity (NSC P1 algebra question).

The card prints a conjugate product plus or minus an unsimplified surd, set equal
to a rational part and a √b part that are linear in two integers p and a:

    (u + √k)(u − √k) ± √(s²b) = (αp + β) + (γa + δp)√b

The tutee expands the difference of squares (u² − k, or m − k when the first
term is a surd √m too), simplifies √(s²b) = s√b, equates the rational parts for p
and the √b parts for a, then evaluates a − p, a + p or pa. b is square-free, so √b
is irrational and the equating is sound for integers p and a.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

BASES = (2, 3, 5, 6, 7)  # b, square-free
SQUARES = {i * i for i in range(1, 15)}
NONSQUARES = tuple(k for k in range(2, 16) if k not in SQUARES)
COMBOS = ("a - p", "a + p", "pa")


def combine(combo: str, p: int, a: int) -> int:
    return {"a - p": a - p, "a + p": a + p, "pa": p * a}[combo]


def _gen(rng: random.Random) -> dict:
    b = rng.choice(BASES)
    k = rng.choice([k for k in NONSQUARES if k != b])
    if rng.random() < 0.7:
        form, u = "int", rng.randint(2, 9)
        rational = u * u - k
    else:
        form, u = "surd", rng.choice([m for m in NONSQUARES if m not in (k, b)])
        rational = u - k
    s = rng.choice([s for s in range(2, 9) if s * s * b <= 200])
    sign = rng.choice((1, -1))
    while True:
        p = rng.choice([v for v in range(-9, 10) if v])
        alpha, gamma = rng.choice((1, 2, 3)), rng.choice((1, 2, 3))
        delta = rng.choice([v for v in range(-3, 4) if v])
        num = sign * s - delta * p
        if num % gamma == 0 and num // gamma != 0:
            break
    a = num // gamma
    combo = rng.choice(COMBOS)
    return {
        "b": b,
        "form": form,
        "u": u,
        "k": k,
        "rational": rational,
        "s": s,
        "sign": sign,
        "alpha": alpha,
        "beta": rational - alpha * p,
        "gamma": gamma,
        "delta": delta,
        "combo": combo,
        "p": p,
        "a": a,
        "answer": combine(combo, p, a),
    }


surd_identity_coefficients = Problem(
    id="surd_identity_coefficients",
    type_id="surd_identity_coefficients",
    name="Surd identity: equate the rational and surd parts for two integers",
    artifact_type="practice",
    problem_spec=_gen,
    # Three answer-value marks; the expansion line (difference of squares and
    # √(s²b) = s√b) is the hand mark.
    verifier_spec=[
        {"kind": "numeric_equality", "marks_possible": 1, "param_key": "p"},
        {"kind": "numeric_equality", "marks_possible": 1, "param_key": "a"},
        {"kind": "numeric_equality", "marks_possible": 1, "param_key": "answer"},
    ],
    corpus_anchor=CorpusAnchor(paper="2026 May/June P1", question="1.3", marks=4),
)
