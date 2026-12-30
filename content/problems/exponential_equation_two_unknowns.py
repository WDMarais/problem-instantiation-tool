"""
Exponents — ``exponential_equation_two_unknowns`` (2023 Nov P1 1.3, 4 marks).

Printed: p^(m+a) ± p^(m+b) = q^(n+c) ± q^(n+d), for two different primes p and q,
where m and n are integers. Asked: the value of m + n.

**The method is the model.** Each side factors as its lower power times a bracket,
p^(m+b)·(p^(a−b) ± 1), and each bracket is a power of the *other* prime (2 + 1 = 3,
3² − 1 = 2³). So p^(m+b)·q^j = q^(n+d)·p^i, which gives p^(m+b−i) = q^(n+d−j). A
power of p equals a power of q only when both are 1, so m = i − b, n = j − d, and the
answer is their sum.

**The draw.** A bracket b^k ± 1 is even when b is odd, so it is a power of an odd
prime only when b = 2: one side is always on 2 and the other on an odd prime q.
Such brackets are rare (2^k ± 1 is a prime power only for the Fermat and Mersenne
primes and 8 + 1 = 9), so the bound is on the bracket, not the letters: every one
with the power of 2 in it at most 2⁸ = 256 (the source's largest is 2³; the next,
2¹³ − 1 = 8191, jumps to a four-digit bracket). That is 2 + 1, 2² ± 1, 2³ ± 1,
2⁴ + 1, 2⁵ − 1, 2⁷ − 1, 2⁸ + 1 on the 2 side and 3 ± 1, 3² − 1, 5 − 1, 7 + 1,
17 − 1, 31 + 1, 127 + 1, 257 − 1 on the odd side. Either prime can carry m (the
source puts m on 2), every pairing of a 2-bracket with an odd bracket on the same q
is equally likely, and each lower exponent is m or n plus −3 to 4 (the source has m
and n): the offsets only move m and n, not the method. 2 − 1 = 1 is left out of
the family: it makes its side a single power with nothing to factor or match (the
side the method is about), and it would have been a third of the pairings. Nothing
is rejected.

Engine-graded: m and n together, and m + n (2 of 4). The factoring and the prime
bases are hand-marked working.
"""

from __future__ import annotations

import random
from collections import defaultdict

from content.steps import prime_powers
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

OPS = prime_powers.OPS

_MAX_K = 8  # the largest power of 2 in a bracket: 2⁸ = 256
_LO = (-3, 4)  # each lower exponent is the letter plus this much


def _factors(v: int) -> dict[int, int]:
    out, d = {}, 2
    while d * d <= v:
        while v % d == 0:
            out[d] = out.get(d, 0) + 1
            v //= d
        d += 1
    if v > 1:
        out[v] = out.get(v, 0) + 1
    return out


def _sides() -> tuple[list[tuple], list[tuple]]:
    """(base, k, sign, other prime) for every 2-bracket 2^k ± 1 that is a power of
    one odd prime q, and every odd bracket q^l ± 1 that is a power of 2."""
    twos, odds = [], []
    for k in range(1, _MAX_K + 1):
        for sign in (1, -1):
            f = _factors(2**k + sign)
            if len(f) == 1 and 2 not in f:
                twos.append((2, k, sign, next(iter(f))))
    for q in sorted({t[3] for t in twos}):
        for e in range(1, 6):
            for sign in (1, -1):
                v = q**e + sign
                if v <= 2**_MAX_K and set(_factors(v)) == {2}:
                    odds.append((q, e, sign, 2))
    return twos, odds


def _pairings() -> list[tuple[tuple, tuple]]:
    """Every (2-side, odd side) whose brackets are powers of each other's prime."""
    twos, odds = _sides()
    return [(t, o) for t in twos for o in odds if t[3] == o[0]]


PAIRINGS = _pairings()


def _asks(r) -> tuple[Ask, ...]:
    """The one ask, each move's results read from ``r`` by name (``None`` while the
    generator replays them)."""
    return (
        Ask(
            "sum",
            (
                Move(
                    "bracket",
                    {"base": "base_m", "hi": "hi_m", "lo": "lo_m", "sign": "sign_m"},
                    {"bracket_m": r["bracket_m"]},
                ),
                Move(
                    "bracket",
                    {"base": "base_n", "hi": "hi_n", "lo": "lo_n", "sign": "sign_n"},
                    {"bracket_n": r["bracket_n"]},
                ),
                # each bracket as a power of the other side's prime
                Move(
                    "exact_power",
                    {"value": "bracket_m", "prime": "base_n"},
                    {"j": r["j"]},
                ),
                Move(
                    "exact_power",
                    {"value": "bracket_n", "prime": "base_m"},
                    {"i": r["i"]},
                ),
                Move("exponent", {"power": "i", "offset": "lo_m"}, {"m": r["m"]}),
                Move("exponent", {"power": "j", "offset": "lo_n"}, {"n": r["n"]}),
                Move("pair", {"m": "m", "n": "n"}, {"mn": r["mn"]}),
                Move("add", {"a": "m", "b": "n"}, {"answer": r["answer"]}),
            ),
            answers=("mn", "answer"),
        ),
    )


_GIVENS = ("base", "hi", "lo", "sign")


def _givens(p: dict) -> dict:
    return {f"{g}_{v}": p[f"{g}_{v}"] for v in "mn" for g in _GIVENS}


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model: the two sides, one ask."""
    return ProblemModel(
        problem_id="exponential_equation_two_unknowns",
        givens=_givens(params),
        asks=_asks(params),
    )


def _gen(rng: random.Random) -> dict:
    two, odd = rng.choice(PAIRINGS)
    m_side, n_side = (two, odd) if rng.random() < 0.5 else (odd, two)
    drawn = {}
    for v, (base, k, sign, _) in (("m", m_side), ("n", n_side)):
        lo = rng.randint(*_LO)
        drawn |= {f"base_{v}": base, f"hi_{v}": lo + k, f"lo_{v}": lo}
        drawn[f"sign_{v}"] = sign
    blank = ProblemModel(
        "exponential_equation_two_unknowns",
        _givens(drawn),
        _asks(defaultdict(lambda: None)),  # results come from the replay
    )
    return {**drawn, **replay(blank, OPS)}


exponential_equation_two_unknowns = Problem(
    id="exponential_equation_two_unknowns",
    type_id="exponential_equation_two_unknowns",
    name="Two bases, two integer exponents: factor, match prime powers, m + n",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        # m and n together are one mark, as in the memo
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "mn",
            "pad": "point",
            "asks": "$m$ and $n$, as $(m;\\ n)$",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer",
            "pad": "number",
            "asks": "$m + n$",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2023 Nov P1", question="1.3", marks=4),
)
