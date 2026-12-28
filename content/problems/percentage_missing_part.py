"""
``percentage_missing_part`` (Cambridge 0580 2025 Specimen P1 4, 2 marks): three parts
make a whole and the percentages of two are given, to 1 decimal place; asked, the
third.

The method: the two add up; the three add up to 100%.

**Marks**, engine-graded: the sum of the two (B1, the source's M1 or B1), then the
missing percentage (a correct one earns both). Exact.

**The draw.** In tenths of a percent, so the sums are exact. One known part is most
of the whole, 50.0% to 98.0% (the source: 96.5%), the other from 0.1% up to all but
0.1% of what is left (the source: 0.4%), so all three are positive. Which of the two
known parts comes first in the table is drawn too. Nothing is rejected.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

LARGE_TENTHS = range(500, 981)


def _gen(rng: random.Random) -> dict:
    large = rng.choice(LARGE_TENTHS)
    small = rng.randrange(1, 1000 - large)
    first, second = rng.sample((large, small), 2)
    return {
        "first": sympy.Rational(first, 10),
        "second": sympy.Rational(second, 10),
        "known": sympy.Rational(first + second, 10),
        "missing": sympy.Rational(1000 - first - second, 10),
    }


percentage_missing_part = Problem(
    id="percentage_missing_part",
    type_id="percentage_missing_part",
    name="The missing percentage of three that make a whole",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "known",
            "require_exact_form": True,
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "missing",
            "require_exact_form": True,
            "implies_earlier": True,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P1", question="4", marks=2
    ),
)
