"""
A product that telescopes, and the values that make it whole —
``telescoping_product`` (2024 Nov P1 1.3, 3 marks).

Printed: the product (1 + d/s)(1 + d/(s + d))(1 + d/(s + 2d))···(1 + d/N), the
denominators going up by d from s to N, N ≥ s; asked: every N for which it is an
integer. N's letter is drawn (n, k, m, p, r, t): a notation choice, not the maths.

The method: each factor is (j + d)/j, so every numerator cancels the next
denominator and the product is (N + d)/s. That is an integer when s divides
N + d; N is also one of s, s + d, s + 2d, …, so N ≡ s (mod d). Both hold every
lcm(s, d) from the first such N ≥ s. The source (s = 2, d = 1, letter n) gives
(n + 1)/2 and the odd n from 3. When s divides d every N in the list works: the
product is always an integer. Well posed, kept at its natural rate.

The draw: s from 2 to 9, d from 1 to 3, the letter. Nothing is rejected.

Engine-graded: the telescoped product (N + d)/s, as an expression in the drawn
letter. The divisibility line and the described set are hand-marked: the set is
infinite and has more than one right form (n odd, n = 2j + 1, a list).
"""

from __future__ import annotations

import math
import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

STARTS = range(2, 10)
STEPS = (1, 2, 3)
LETTERS = ("n", "k", "m", "p", "r", "t")
SHOWN = 4  # members of the set the memo lists before "…"


def solve(s: int, d: int, letter: str) -> dict:
    """The product from (1 + d/s) to (1 + d/N), and the N that make it whole."""
    big = sympy.Symbol(letter)  # plain, as a typed letter parses
    period = math.lcm(s, d)
    first = next(v for v in range(s, s + period + 1, d) if (v + d) % s == 0)
    return {
        "start": s,
        "step": d,
        "letter": letter,
        "product": (big + d) / s,
        "first": first,
        "period": period,
        "every": period == d,  # s divides d: every N in the list
        "members": [first + i * period for i in range(SHOWN)],
        "variant": f"tp:{s}:{d}:{letter}",
    }


def _gen(rng: random.Random) -> dict:
    return solve(rng.choice(STARTS), rng.choice(STEPS), rng.choice(LETTERS))


def source_params() -> dict:
    """2024 Nov P1 1.3: the factors start at (1 + 1/2), letter n."""
    return solve(2, 1, "n")


telescoping_product = Problem(
    id="telescoping_product",
    type_id="telescoping_product",
    name="A product that telescopes, and the values that make it whole",
    artifact_type="practice",
    problem_spec=_gen,
    # 1 of 3: the product; the divisibility line and the set by hand
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "product",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2024 Nov P1", question="1.3", marks=3),
)
