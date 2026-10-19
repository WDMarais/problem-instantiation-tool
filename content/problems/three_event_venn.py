"""
Probability — ``three_event_venn``: a three-event Venn diagram pinned down by
clues, one of them independence (NSC P1 probability question).

N people are asked which of A, B and C they take part in. The clues give:

- P(A and B and C) as a fraction (in lowest terms, so it may need × N);
- n(B and C), n(A and B but not C) and n(B);
- nobody in A and C without B (that region is 0);
- A and B independent;
- P(not (A or B)) = 2 P(none of the three), i.e. only C = none;
- at least one person in none.

**n(A)** follows from independence: n(A∩B) / N = n(A)/N × n(B)/N with
n(A∩B) = n(A and B, not C) + n(all three). The **diagram** then fills in: all
three, only B and C, only B, only A, and the last condition halves what is left
between only C and none.

The draw is built backwards from the regions. ``_TRIPLES`` holds every (N, n(A),
n(B)) with N up to ``N_MAX`` where independence gives a whole n(A∩B) and every region
can be at least 1 (the remainder, only C + none, even); a triple is drawn, then
n(A∩B) and n(B) − n(A∩B) are each split at random into their two regions.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

N_MIN, N_MAX = 30, 100
REGIONS = ("a_only", "ab_only", "abc", "bc_only", "b_only", "ac_only", "c_only", "none")


def _fits(n: int, a: int, b: int) -> bool:
    ab, rem = divmod(a * b, n)
    if rem or ab < 2:  # all three and A-and-B-only, at least 1 each
        return False
    rest = n - (a + b - ab)  # only C + none
    return a - ab >= 1 and b - ab >= 2 and rest >= 2 and rest % 2 == 0


_TRIPLES = tuple(
    (n, a, b)
    for n in range(N_MIN, N_MAX + 1)
    for a in range(1, n)
    for b in range(1, n)
    if _fits(n, a, b)
)


def _gen(rng: random.Random) -> dict:
    n, a, b = rng.choice(_TRIPLES)
    ab = a * b // n
    abc = rng.randint(1, ab - 1)
    bc_only = rng.randint(1, b - ab - 1)
    m = (n - (a + b - ab)) // 2
    regions = {
        "a_only": a - ab,
        "ab_only": ab - abc,
        "abc": abc,
        "bc_only": bc_only,
        "b_only": b - ab - bc_only,
        "ac_only": 0,
        "c_only": m,
        "none": m,
    }
    assert sum(regions.values()) == n
    return {
        "n_total": n,
        "n_a": a,
        "n_b": b,
        "n_ab": ab,
        "n_bc": abc + bc_only,
        "p_abc": sympy.Rational(abc, n),
        **regions,
    }


def _step(key: str, part: str) -> dict:
    return {
        "kind": "numeric_equality",
        "marks_possible": 1,
        "param_key": key,
        "part": part,
    }


three_event_venn = Problem(
    id="three_event_venn",
    type_id="three_event_venn",
    name="Three-event Venn diagram from clues, with independence",
    artifact_type="practice",
    problem_spec=_gen,
    # n(A), then the six regions the diagram is marked on (only A follows from n(A)
    # and A-and-B-only is given, so neither carries a mark of its own).
    verifier_spec=[
        _step("n_a", "n_a"),
        _step("ac_only", "diagram"),
        _step("abc", "diagram"),
        _step("bc_only", "diagram"),
        _step("b_only", "diagram"),
        _step("c_only", "diagram"),
        _step("none", "diagram"),
    ],
    corpus_anchor=CorpusAnchor(
        paper="2026 May/June P1",
        question="10.2",  # n(A) by independence, then the diagram
        marks=9,
    ),
)
