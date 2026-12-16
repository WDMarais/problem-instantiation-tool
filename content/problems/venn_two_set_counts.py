"""
``venn_two_set_counts`` (Cambridge 0580 2025 Specimen P4 11): two sets A and B in a
universal set. Printed: n(ℰ), the count outside both, n(A) and n(B), and a Venn
diagram with the outside count written in. (a) Find n(A ∩ B); (b) find the count in
one set only, n(A′ ∩ B) or n(A ∩ B′).

The method: (a) the count in A ∪ B is n(ℰ) less the outside count; A and B's
totals count the overlap twice, so n(A ∩ B) = n(A) + n(B) − n(A ∪ B). (b) That
set's total less the overlap. The engine grades n(A ∪ B) for the M1 and the overlap
for the A1, which implies the M1 when it is right (a correct Cambridge answer earns
full marks); (b)'s count for its B1.

The draw is of the four regions: each "only" region 0 to 12, the overlap 0 to 10
and the outside 0 to 9, so the totals always agree and an empty region (A inside B,
A and B apart, nothing outside) turns up at its natural rate. (b) asks for B only,
as the source does, or A only. Nothing is rejected.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem


def _gen(rng: random.Random) -> dict:
    a_only = rng.randint(0, 12)
    b_only = rng.randint(0, 12)
    both = rng.randint(0, 10)
    none = rng.randint(0, 9)
    only = rng.choice(["a", "b"])
    return {
        "a_only": a_only,
        "b_only": b_only,
        "both": both,
        "none": none,
        "n_total": a_only + b_only + both + none,
        "n_a": a_only + both,
        "n_b": b_only + both,
        "only": only,
        "union": a_only + b_only + both,
        "answer_both": both,
        "answer_only": a_only if only == "a" else b_only,
    }


venn_two_set_counts = Problem(
    id="venn_two_set_counts",
    type_id="venn_two_set_counts",
    name="Two-set Venn counts from the totals: the overlap, then one set only",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        # (a) M1 n(A ∪ B), the step before the overlap
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "union",
            "part": "intersection",
        },
        # (a) A1 n(A ∩ B); correct, it implies the M1
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_both",
            "part": "intersection",
            "implies_earlier": True,
        },
        # (b) B1 the one-set-only count
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_only",
            "part": "only",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="11", marks=3
    ),
)
