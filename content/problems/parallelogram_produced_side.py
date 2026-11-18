"""
Proportion and similarity — ``parallelogram_produced_side`` (2023 November P2 9),
numbers only. ABCD is a parallelogram, AD is produced to E, and EB cuts DC at F.
Printed: AB, EB, and the ratio AD : DE = m : n (the source's) or AD : AE = m : k,
where k = m + n.

    prop     FB (the source's) or EF    DF ∥ AB, so FB/EB = AD/AE (or
                                        EF/EB = DE/AE) — prop theorem in △EAB
    similar  prove △EDF ||| △EAB        Ê common, corresponding ∠s (DC ∥ AB)
    length   FC (the source's) or DF    DF/AB = ED/EA (||| △s), then
                                        FC = DC − DF with DC = AB (opp sides)

**The figure is the geometry.** In layout units A = (0, 0) and B = (1, 0), so AB
is the unit. D is at the drawn angle α = DÂB along AE, at m/k of AE from A, and
C = D + B. |AE| is solved from the printed EB : AB by the cosine rule, so the
drawn EB is the printed one; AE itself is never printed, so α is free. F is D
moved n/k of AB along DC, which is where EB crosses it.

**The draw.** m and n are coprime with k = m + n from 3 to 9 (the source's 4 : 3),
AB = k·u and EB = k·w with u and w whole from 1 to 5 (the source's 2 and 3), so
every answer is whole. α is a whole degree from 50° to 130°, kept where the drawn
figure has room: AE from 0,8 to 2 times AB (the viewport), AD at least 0,35 and
DE at least 0,3 of AB, and DF and FC at least 0,2 of it (the letters D, E and F).
A (m, n, u, w) with no such α is never drawn.

Engine-graded: 9.1's length (1) and 9.3's (1). The statements, reasons and
working of 9.1 and 9.3, and the whole of 9.2's proof, are marked by hand.
"""

from __future__ import annotations

import math
import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

ROLES = ("A", "B", "C", "D", "E", "F")
# Letters by role, the parallelogram named in order; I is left out (a one).
_NAMINGS: tuple[tuple[str, ...], ...] = (
    ("A", "B", "C", "D", "E", "F"),
    ("P", "Q", "R", "S", "T", "U"),
    ("K", "L", "M", "N", "P", "Q"),
    ("D", "E", "F", "G", "H", "J"),
    ("W", "X", "Y", "Z", "T", "V"),
)
K_RANGE = (3, 9)
UW_RANGE = (1, 5)
ALPHA_RANGE = (50, 130)  # DÂB, whole degrees
AE_RANGE = (0.8, 2.0)  # drawn |AE| : |AB|, the viewport
MIN_AD, MIN_DE, MIN_DF = 0.35, 0.3, 0.2  # drawn, in units of AB: letter room
RATIO_FORMS = ("DE", "AE")  # AD : DE = m : n, or AD : AE = m : k
PROP_ASKS = ("FB", "EF")
LENGTH_ASKS = ("FC", "DF")


class NoTriangleError(ValueError):
    """No triangle EAB has this angle at A and this EB : AB."""


def drawn_ae(alpha_deg: int, eb_over_ab: float) -> float:
    """|AE| with |AB| = 1 so that |EB| is the given ratio (the cosine rule's
    larger root)."""
    a = math.radians(alpha_deg)
    disc = eb_over_ab**2 - math.sin(a) ** 2
    root = math.cos(a) + math.sqrt(disc) if disc >= 0 else 0.0
    if root <= 0:
        raise NoTriangleError((alpha_deg, eb_over_ab))
    return root


def _alpha_fits(alpha: int, m: int, n: int, u: int, w: int) -> bool:
    k = m + n
    try:
        ae = drawn_ae(alpha, w / u)
    except NoTriangleError:
        return False
    if not AE_RANGE[0] <= ae <= AE_RANGE[1]:
        return False
    return ae * m / k >= MIN_AD and ae * n / k >= MIN_DE and min(m, n) / k >= MIN_DF


def pool() -> dict[tuple[int, int, int, int], list[int]]:
    """Every (m, n, u, w) the draw can give, with the angles α it can draw."""
    out = {}
    lo, hi = UW_RANGE
    for k in range(K_RANGE[0], K_RANGE[1] + 1):
        for m in range(1, k):
            n = k - m
            if math.gcd(m, n) != 1:
                continue
            for u in range(lo, hi + 1):
                for w in range(lo, hi + 1):
                    alphas = [
                        al
                        for al in range(ALPHA_RANGE[0], ALPHA_RANGE[1] + 1)
                        if _alpha_fits(al, m, n, u, w)
                    ]
                    if alphas:
                        out[(m, n, u, w)] = alphas
    return out


_POOL = pool()
_KEYS = sorted(_POOL)


def _gen(rng: random.Random) -> dict:
    m, n, u, w = rng.choice(_KEYS)
    k = m + n
    alpha = rng.choice(_POOL[(m, n, u, w)])
    ae = drawn_ae(alpha, w / u)
    a = math.radians(alpha)
    ex, ey = ae * math.cos(a), ae * math.sin(a)
    dx, dy = ex * m / k, ey * m / k
    pts = {
        "A": (0.0, 0.0),
        "B": (1.0, 0.0),
        "C": (dx + 1.0, dy),
        "D": (dx, dy),
        "E": (ex, ey),
        "F": (dx + n / k, dy),
    }
    ab, eb = k * u, k * w
    prop_ask = rng.choice(PROP_ASKS)
    length_ask = rng.choice(LENGTH_ASKS)
    return {
        "m": m,
        "n": n,
        "ab": ab,
        "eb": eb,
        "ratio_form": rng.choice(RATIO_FORMS),
        "prop_ask": prop_ask,
        "length_ask": length_ask,
        "alpha": alpha,
        "labels": dict(zip(ROLES, rng.choice(_NAMINGS))),
        "pts": pts,
        "pose": {
            "rotate_deg": round(rng.uniform(-20, 20), 1),
            "scale": round(rng.uniform(0.85, 1.0), 3),
            "reflect": rng.random() < 0.5,
        },
        "answer_prop": sympy.Integer(m * w if prop_ask == "FB" else n * w),
        "answer_length": sympy.Integer(m * u if length_ask == "FC" else n * u),
        "variant": f"pps-{prop_ask}-{length_ask}",
    }


parallelogram_produced_side = Problem(
    id="parallelogram_produced_side",
    type_id="similar_triangles",
    name="A parallelogram with a side produced: proportion, similarity, a length",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_prop",
            "part": "prop",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_length",
            "part": "length",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2023 November P2", question="9", marks=9),
)
