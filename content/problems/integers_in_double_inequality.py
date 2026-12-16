"""
``integers_in_double_inequality`` (Cambridge 0580 2025 Specimen P4 1): a double
inequality ``lo < n <= hi`` (or ``lo <= n < hi``) on an integer n; list every n.

The method: read each end's sign (strict excludes the bound, non-strict includes it),
then count up from the least integer to the greatest. The draw keeps the source's
configuration, one strict end and one inclusive end, with the strict end on either
side. The least listed integer is in [-6, 2] and the list holds 3 to 7 integers, so
it may sit wholly on one side of 0 or straddle it.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem


def _gen(rng: random.Random) -> dict:
    first = rng.randint(-6, 2)
    count = rng.randint(3, 7)
    last = first + count - 1
    lo_strict = rng.choice([True, False])
    hi_strict = not lo_strict
    return {
        "lo": first - 1 if lo_strict else first,
        "hi": last + 1 if hi_strict else last,
        "lo_strict": lo_strict,
        "hi_strict": hi_strict,
        "answer": frozenset(sympy.Integer(n) for n in range(first, last + 1)),
    }


integers_in_double_inequality = Problem(
    id="integers_in_double_inequality",
    type_id="integers_in_double_inequality",
    name="List the integers that satisfy a double inequality",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "set_equality",
            "marks_possible": 2,
            "param_key": "answer",
            # the per-element default would give full marks to a list missing one
            # integer; the list is right or it is not
            "partial_credit": False,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="1", marks=2
    ),
)
