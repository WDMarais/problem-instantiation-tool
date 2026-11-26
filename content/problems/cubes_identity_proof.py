"""
Trigonometry — ``cubes_identity_proof`` (2025 Nov P2 6.1, 6 marks).

Prove an identity whose left side is a reduction of tan times a Pythagorean
square, plus the other square, and whose right side is a sum or difference of
cubes, factored:

    tan(base° ± x)·(1 − cos²x) + cos²x     when the reduction leaves ± tan x
    tan(base° ± x)·(1 − sin²x) + sin²x     when it leaves ± 1/tan x

**The method.** Reduce the tan (ε tan x, or ε/tan x past an odd quarter turn);
1 − cos²x = sin²x (or 1 − sin²x = cos²x); the quotient identity; one fraction,
ε sin³x + cos³x over cos x (or ε cos³x + sin³x over sin x); factor the sum or
difference of cubes; sin²x + cos²x = 1. With ε = −1 it is a difference of cubes
and the source's sign: (sin x − cos x)(1 + sin x cos x) over −cos x (tan) or
sin x (1/tan); with ε = +1 a sum: (sin x + cos x)(1 − sin x cos x) over cos x or
sin x.

**The draw.** The base is a whole number of quarter turns from 0° to 540° with
+ x or − x (never the bare + x, which is no reduction), and the variable is x,
θ, α or β (the source's is x). Every draw is a true identity; the right side is
built from ε and the ratio left, so nothing is rejected.

Wholly hand-marked: it is a proof, and every mark is a line of the method.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

BASES = (0, 90, 180, 270, 360, 450, 540)
LETTERS = ("x", "theta", "alpha", "beta")  # the variable, by name


def reduced(base: int, sign: int) -> tuple[int, str]:
    """tan(base° + sign·x) as (ε, "tan" or "cot"): ε tan x past a whole number
    of half turns, ε/tan x past an odd quarter turn."""
    if base % 180 == 0:
        return sign, "tan"
    return -sign, "cot"


def _gen(rng: random.Random) -> dict:
    base = rng.choice(BASES)
    sign = -1 if base == 0 else rng.choice((-1, 1))
    eps, left = reduced(base, sign)
    letter = rng.choice(LETTERS)
    return {"base": base, "sign": sign, "eps": eps, "left": left, "letter": letter}


cubes_identity_proof = Problem(
    id="cubes_identity_proof",
    type_id="trig_identity_proof",
    name="Prove a reduction identity through a sum or difference of cubes",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[],
    corpus_anchor=CorpusAnchor(paper="2025 Nov P2", question="6.1", marks=6),
)
