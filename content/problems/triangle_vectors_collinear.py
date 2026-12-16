"""
``triangle_vectors_collinear`` (Cambridge 0580 2025 Specimen P4 22, 6 marks): a
triangle OAB with OA = **a** and OB = **b**, M on OB and N on AB in given ratios;
asked, (a)(i) AN and (a)(ii) MN in terms of **a** and **b**, then (b), given MQ
along MN extended, to show that Q lies on OA extended.

The method: (a)(i) AN is NA's share of AB = **b** − **a**; (a)(ii) MN = MB + BN;
(b) OQ = OM + MQ, whose **b** terms cancel, leaving a multiple of **a**.

**Marks.** (a)(i) and (a)(ii) are engine-graded on the vector, both marks each
(M1 A1: a correct final answer implies the route). (b) is a "show that", marked
by hand as the source: M1 for OQ = OM + MQ, A1 for OQ as a multiple of **a**.

**The draw.** OM : MB and BN : NA are each two whole numbers 1 to 5 in lowest
terms (the source: 2 : 1 and 2 : 1). With OM = k**b** and BN = t·BA, the line MN
meets OA's line where MQ = λ·MN, λ = k ÷ (k + t − 1), and Q is then μ**a** from O,
μ = λt. Unless k + t > 1 that line runs parallel to OA (k + t = 1) or meets it
behind O, and Q is not on OA extended past A: those draws are redrawn. Whenever
k + t > 1, λ > 1 (Q is past N) and μ > 1 (Q is past A).
"""

from __future__ import annotations

import math
import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

RATIO_TERMS = range(1, 6)
A, B = sympy.symbols("a b")


def answers(om: int, mb: int, bn: int, na: int) -> dict:
    """The exact answers, in the symbols a and b."""
    k = sympy.Rational(om, om + mb)  # OM = k b
    t = sympy.Rational(bn, bn + na)  # BN = t BA
    lam = k / (k + t - 1)
    side = sympy.Rational(na, bn + na) * (B - A)  # AN
    route = (1 - k) * B + t * (A - B)  # MN = MB + BN
    return {
        "side": sympy.expand(side),
        "route": sympy.expand(route),
        "lam": lam,
        "mq": sympy.expand(lam * route),
        "oq": sympy.expand(k * B + lam * route),
    }


def well_posed(om: int, mb: int, bn: int, na: int) -> bool:
    """MN extended meets OA extended past A: k + t > 1."""
    return sympy.Rational(om, om + mb) + sympy.Rational(bn, bn + na) > 1


def _ratio(rng: random.Random) -> tuple[int, int]:
    while True:
        x, y = rng.choice(RATIO_TERMS), rng.choice(RATIO_TERMS)
        if math.gcd(x, y) == 1:
            return x, y


def _gen(rng: random.Random) -> dict:
    while True:
        (om, mb), (bn, na) = _ratio(rng), _ratio(rng)
        if well_posed(om, mb, bn, na):
            break
    drawn = {"om": om, "mb": mb, "bn": bn, "na": na}
    return drawn | answers(**drawn)


def _step(key: str) -> dict:
    return {
        "kind": "symbolic_equality",
        "marks_possible": 2,
        "param_key": key,
        "part": key,
    }


triangle_vectors_collinear = Problem(
    id="triangle_vectors_collinear",
    type_id="triangle_vectors_collinear",
    name="Vectors in a triangle: a part of a side, a route, a point on a line extended",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[_step("side"), _step("route")],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0580 2025 Specimen P4", question="22", marks=6
    ),
)
