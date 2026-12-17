"""
Calculus — ``power_rule_unknowns`` (2025 Specimen P4 20).

Printed: y = a·xᵖ + q·xᵐ, with a and m given and the power p and coefficient q
unknown, and its derivative dy/dx = (ap)·xᵖ⁻¹ + (mq)·xᵐ⁻¹ with both coefficients
worked out. The tutee finds p and q: the power rule read backwards, matching each
term's coefficient (a·p = ap, so p; m·q = mq, so q). One mark each, as the
source's B1 B1.

The draw: a 2 to 5 and p 2 to 12 for the term with the unknown power; m 2 to 9
and q 2 to 9 for the term with the unknown coefficient — positive whole numbers,
as the source's. Rejected: p = m, where the two terms of y are one power and the
derivative's coefficients no longer say which term is which.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

A_VALUES = range(2, 6)
P_VALUES = range(2, 13)
M_VALUES = range(2, 10)
Q_VALUES = range(2, 10)


def well_posed(p: int, m: int) -> bool:
    """Whether y's two terms are different powers of x."""
    return p != m


def _gen(rng: random.Random) -> dict:
    while True:
        a, p = rng.choice(A_VALUES), rng.choice(P_VALUES)
        m, q = rng.choice(M_VALUES), rng.choice(Q_VALUES)
        if well_posed(p, m):
            return {"a": a, "p": p, "m": m, "q": q, "dp": a * p, "dq": m * q}


power_rule_unknowns = Problem(
    id="power_rule_unknowns",
    type_id="power_rule_unknowns",
    name="Find an unknown power and coefficient from a derivative",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {"kind": "numeric_equality", "marks_possible": 1, "param_key": "p"},
        {"kind": "numeric_equality", "marks_possible": 1, "param_key": "q"},
    ],
    corpus_anchor=CorpusAnchor(paper="2025 Specimen P4", question="20", marks=2),
)
