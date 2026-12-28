"""
``unit_fraction_left`` (Cambridge 0580 2025 Specimen P1 9, 2 marks): an amount in
grams and the unit fraction 1/n of it that is used; asked, the mass left.

The method: amount ÷ n is the part used; take it from the amount.

**Marks**, engine-graded: the part used (B1), then what is left (a correct one
earns both). Exact.

**The draw.** n is 3 to 10 (the source: 5) and the part used a multiple of 10 g from
20 g to 150 g (the source: 120 g), so the amount divides exactly and by hand, 60 g
to 1500 g (the source: 600 g). Nothing is rejected.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

PARTS = range(3, 11)
TAKEN = range(20, 151, 10)


def _gen(rng: random.Random) -> dict:
    n, taken = rng.choice(PARTS), rng.choice(TAKEN)
    return {"amount": n * taken, "n": n, "taken": taken, "left": (n - 1) * taken}


unit_fraction_left = Problem(
    id="unit_fraction_left",
    type_id="unit_fraction_left",
    name="What is left after a unit fraction is taken",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "taken",
            "require_exact_form": True,
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "left",
            "require_exact_form": True,
            "implies_earlier": True,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P1", question="9", marks=2
    ),
)
