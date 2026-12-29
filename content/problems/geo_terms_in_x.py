"""
Sequences & series: ``geo_terms_in_x``: three consecutive terms of a geometric
sequence, written in x; find x.

**The method.** The two ratios are equal, T₂/T₁ = T₃/T₂, so T₂² = T₁·T₃. Everything to
one side gives a quadratic in x, or a linear equation where the x² cancels (the shape
of 2025 November P1 2.1's t). A root that makes a term 0 is rejected: 0 has no ratio.
Graded: the values of x.

**The draw (backward, from the sequence).** A root from −9 to 9 (not 0) and three terms
u·s², u·s·t, u·t² with r = t/s one of ±2, ±3, their reciprocals, 2/3, 3/2, 3/4, 4/3
and −1; then each term is px + q with p from −2 to 5 and q what is left, at most 30.
Kept when the question is fit to ask: x in at least two terms; every root whole and from
−20 to 20 (the values stay whole numbers); at least one root gives a geometric
sequence; and no root makes the three terms equal, r = 1, which some call geometric and
some don't, so the answer would hang on the convention.

Two neighbouring terms that are multiples of each other (x + 4 and 2x + 8) share a zero,
so one root is always rejected. Whole roots are certain there, so the check above would
fill a quarter of the draws with them; one in six is kept, which leaves them the few per
cent they are before the check.
"""

from __future__ import annotations

import random

from content.steps import sequences
from problem_instantiation_tool.model import Ask, Move, ProblemModel, replay
from problem_instantiation_tool.schemas import Problem

OPS = sequences.OPS
_ID = "geo_terms_in_x"
_ROOT_MAX = 20
_CONSTANT_MAX = 30
# r = t/s, as (s, t)
_RATIOS = (
    *((1, t) for t in (2, 3, -2, -3, -1)),
    *((s, 1) for s in (2, 3, -2, -3)),
    *((3, 2), (2, 3), (4, 3), (3, 4)),
)
x = sequences.pattern_x


def _asks(r: dict) -> tuple[Ask, ...]:
    return (
        Ask(
            "x",
            (
                Move(
                    "equal_ratios",
                    {"terms": "terms"},
                    {"equation": r.get("equation")},
                ),
                Move("roots_in_x", {"equation": "equation"}, {"roots": r.get("roots")}),
                Move(
                    "keep_geometric",
                    {"terms": "terms", "roots": "roots"},
                    {"values": r.get("values")},
                ),
            ),
            answers=("values",),
        ),
    )


def drawn(ps, qs) -> dict:
    """The params for the terms p·x + q, worked out by the model's own moves."""
    terms = tuple(p * x + q for p, q in zip(ps, qs, strict=True))
    blank = ProblemModel(_ID, {"terms": terms}, _asks({}))
    return {"ps": tuple(ps), "qs": tuple(qs), "terms": terms, **replay(blank, OPS)}


def model(p: dict) -> ProblemModel:
    """The three terms in x, T₂² = T₁T₃ against 0, its roots, and the ones kept."""
    return ProblemModel(_ID, {"terms": p["terms"]}, _asks(p))


def whole_roots(ps, qs) -> list[int] | None:
    """The roots of T₂² − T₁T₃ when they are all whole and in range, else None."""
    (p1, p2, p3), (q1, q2, q3) = ps, qs
    a, b, c = p2 * p2 - p1 * p3, 2 * p2 * q2 - p1 * q3 - p3 * q1, q2 * q2 - q1 * q3
    if a == 0 and b == 0:
        return None  # no x left to find
    span = range(-_ROOT_MAX, _ROOT_MAX + 1)
    roots = [v for v in span if a * v * v + b * v + c == 0]
    if a and len(roots) == 1 and b * b != 4 * a * c:
        return None  # the other root is a fraction, or out of range
    return roots or None


def _fit(ps, qs) -> bool:
    if sum(p != 0 for p in ps) < 2 or (roots := whole_roots(ps, qs)) is None:
        return False
    at = [[p * v + q for p, q in zip(ps, qs)] for v in roots]
    return any(0 not in t for t in at) and not any(t[0] == t[1] == t[2] for t in at)


def _multiples(ps, qs) -> bool:
    return any(ps[i] * qs[i + 1] == ps[i + 1] * qs[i] for i in (0, 1))


def _gen(rng: random.Random) -> dict:
    while True:
        root = rng.choice([v for v in range(-9, 10) if v])
        s, t = rng.choice(_RATIOS)
        u = rng.choice([u for u in range(-6, 7) if u])
        ps = [rng.randint(-2, 5) for _ in range(3)]
        qs = [v - p * root for v, p in zip((u * s * s, u * s * t, u * t * t), ps)]
        if max(map(abs, qs)) > _CONSTANT_MAX or not _fit(ps, qs):
            continue
        if not _multiples(ps, qs) or rng.randrange(6) == 0:
            return drawn(ps, qs)


geo_terms_in_x = Problem(
    id=_ID,
    type_id="geometric_sequence",
    name="Find x from three consecutive terms of a geometric sequence",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {"kind": "set_equality", "marks_possible": 3, "param_key": "values"},
    ],
)
