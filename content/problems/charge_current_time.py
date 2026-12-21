"""
``charge_current_time`` (Cambridge 0625 2026 May/June P42 8(b)(iii), 2 marks): the
current in a lamp is I A; asked, the charge through it in t s.

The method: Q = It.

**Accuracy.** The charge is ``rounded_equality`` to 2 sf, as the mark scheme
answers (its 384 C is marked 380).

**Marks**, engine-graded as one step: the formula or substitution (C1) and the
answer (A2); a correct answer earns both.

**The draw.** I is 0.10 to 9.9 A to 2 sf and t 10 to 600 s in whole seconds (the
source: 3.2 A and 120 s): a lamp's current, for up to ten minutes. Nothing is
rejected.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

CURRENTS = tuple(sympy.Rational(n, 100) for n in range(10, 100)) + tuple(
    sympy.Rational(n, 10) for n in range(10, 100)
)  # 0.10 … 0.99 and 1.0 … 9.9 A, each to 2 sf
SECONDS = range(10, 601)


def _gen(rng: random.Random) -> dict:
    current, t = rng.choice(CURRENTS), rng.choice(SECONDS)
    return {"current": current, "t": t, "charge": current * t}


charge_current_time = Problem(
    id="charge_current_time",
    type_id="charge_current_time",
    name="Charge from the current and the time",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "rounded_equality",
            "accept": "rounds_to",
            "marks_possible": 2,
            "param_key": "charge",
            "sf": 2,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0625 2026 May/June P42", question="8(b)(iii)", marks=2
    ),
)
