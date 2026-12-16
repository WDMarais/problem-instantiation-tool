"""
``triangle_construct_sss`` (Cambridge 0580 2025 Specimen P4 2, 2 marks): the
side PQ of a triangle printed to true size, upright with P at the top, and the
other two sides' lengths QR and PR; asked to construct the triangle with ruler
and compasses, leaving the arcs.

The method: an arc of radius QR centred on Q and one of radius PR centred on P;
R is where they cross; rule QR and PR.

**Marks**, by hand as the source's: B2 for the triangle with its arcs, B1 for
the triangle right but no arcs. Nothing is engine-graded: the drawing is the
answer, and the memo draws it to mark against.

**The draw.** All three sides are whole centimetres, as the source's (QR 10,
PR 11). PQ is 6 to 10 cm and QR and PR 5 to 12 cm: the printed page is the
consumer, so the construction (R on the right of PQ, wherever the lengths put
it, above P or below Q included) fits the fixed drawing space ``extent`` gives.
Three lengths that make no triangle (one at least the other two together) are
ill-posed and redrawn; that is the only rejection.
"""

from __future__ import annotations

import math
import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

PRINTED = range(6, 11)  # PQ, cm
OTHERS = range(5, 13)  # QR and PR, cm


def is_triangle(pq: int, qr: int, pr: int) -> bool:
    """Whether the three lengths make a triangle (strictly: not flat)."""
    return pq < qr + pr and qr < pq + pr and pr < pq + qr


def apex(pq: int, qr: int, pr: int) -> tuple[float, float]:
    """R in cm with P at (0, 0), Q at (0, pq) down the page, R on the right."""
    down = (pq * pq + pr * pr - qr * qr) / (2 * pq)
    return math.sqrt(pr * pr - down * down), down


def extent() -> tuple[float, float, float]:
    """The furthest R goes over every draw, in cm: right of PQ, above P, below P."""
    points = [
        apex(pq, qr, pr)
        for pq in PRINTED
        for qr in OTHERS
        for pr in OTHERS
        if is_triangle(pq, qr, pr)
    ]
    return (
        max(x for x, _ in points),
        -min(y for _, y in points),
        max(y for _, y in points),
    )


def _gen(rng: random.Random) -> dict:
    while True:
        pq, qr, pr = rng.choice(PRINTED), rng.choice(OTHERS), rng.choice(OTHERS)
        if is_triangle(pq, qr, pr):
            return {"pq": pq, "qr": qr, "pr": pr}


triangle_construct_sss = Problem(
    id="triangle_construct_sss",
    type_id="triangle_construct_sss",
    name="Construct a triangle on a printed side from its other two sides",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="2", marks=2
    ),
)
