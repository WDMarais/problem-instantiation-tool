"""
Similar triangles — ``parallel_lines_ratio_area`` (2025 November P2 11.1): △ABC
with BA produced to E, F and D on BC with AD ∥ EF, and G where AC meets EF.
Printed: CF/FB = p/q and CG/GA = m/n. The parts:

    ratio     FD/CF = n/m              prop theorem in △CAD (GF ∥ AD)
    produced  BA/EA = (qm − np)/(np)   FD = (n/m)·CF in units of CF = p, FB = q,
                                       BD = FB − FD, then BA/EA = BD/DF (prop
                                       theorem in △BEF, AD ∥ EF)
    area      △GCF : GFDA              ½·CG·CF·sin Ĉ over ½·CA·CD·sin Ĉ less
              = m²/(n(2m + n))         ½·CG·CF·sin Ĉ, with CG : CA = CF : CD =
                                       m : (m + n)

**The figure is the geometry.** A is at the origin and B at (1, 0); C is drawn at
an angle BÂC and a length AC that vary (a presentation of the source's shape).
F divides CB as p : q, G divides CA as m : n, D is on CB with CF : FD = m : n (so
AD ∥ GF), and E is where FG meets BA produced. Every printed ratio is the drawn
one.

**The draw.** m and n run 1–5 and p and q 1–6, each pair coprime, with
qm > np (so D falls between B and F and E beyond A). The rest is label room:
CF, FD and DB each at least 0,12 of CB; CG and GA each at least a fifth of CA;
and BA/EA from 10/9 to 4, so AE is from a quarter of AB to 0,9 of it — E neither
crowds A nor runs off the page. That leaves 69 pairs of ratios with 17 values of
BA/EA and 15 area ratios; the source's (3 : 2, 2 : 5) is one.

Engine-graded: FD/CF with its reason, BA/EA with its reason and the area ratio
(2 + 2 + 1). FD in terms of CF, the substitution and the area working are marked
by hand.

Anchor: 2025 November P2 Q11.1 (10).
"""

from __future__ import annotations

import math
import random
from fractions import Fraction

import sympy

from content.reasons import widen
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

MN_RANGE = (1, 5)  # CG : GA = m : n
PQ_RANGE = (1, 6)  # CF : FB = p : q
SEG_MIN = Fraction(12, 100)  # CF, FD, DB as fractions of CB
CA_MIN = Fraction(1, 5)  # CG, GA as fractions of CA
R_RANGE = (Fraction(10, 9), Fraction(4))  # BA/EA, so AE is 1/4 to 9/10 of AB
ANGLE_A = (50.0, 70.0)  # BÂC, degrees
AC_LEN = (0.5, 0.75)  # AC in units of AB

ROLES = ("A", "B", "C", "D", "E", "F", "G")
# Letters by role; I is a one, O a centre's.
_NAMINGS: tuple[tuple[str, ...], ...] = (
    ("A", "B", "C", "D", "E", "F", "G"),
    ("P", "Q", "R", "S", "T", "U", "V"),
    ("K", "L", "M", "N", "P", "Q", "R"),
    ("D", "E", "F", "G", "H", "J", "K"),
    ("R", "S", "T", "U", "V", "W", "X"),
)

# FD/CF's and BA/EA's reason: the proportionality theorem (a line parallel to one
# side of a triangle). The rest are real theorems about ratios that do not give
# these lines.
REASONS: dict[str, list[str]] = widen(
    {
        "prop_theorem": [
            "prop theorem",
            "prop th",
            "prop thm",
            "proportionality theorem",
            "proportional intercept theorem",
            "line ∥ one side of △",
            "line ∥ one side of Δ",
            "line || one side of △",
            "line || one side of Δ",
            "line || one side of triangle",
            "line parallel to one side of a triangle",
            "line parallel to one side of triangle",
        ],
        "midpoint_theorem": ["midpoint theorem", "midpt theorem", "midpt th"],
        "converse_prop_theorem": [
            "converse prop theorem",
            "converse proportionality theorem",
            "line divides two sides in prop",
        ],
        "similar_triangles": [
            "similar triangles",
            "||| △s",
            "|||△s",
            "△s similar",
            "equiangular triangles",
        ],
    }
)


def answers(m: int, n: int, p: int, q: int) -> tuple[Fraction, Fraction, Fraction]:
    """FD/CF, BA/EA and △GCF : GFDA for CG : GA = m : n and CF : FB = p : q."""
    return (
        Fraction(n, m),
        Fraction(q * m - n * p, n * p),
        Fraction(m * m, n * (2 * m + n)),
    )


def fits(m: int, n: int, p: int, q: int) -> bool:
    """Whether the ratios are well-posed and leave the figure its room."""
    if math.gcd(m, n) != 1 or math.gcd(p, q) != 1 or q * m <= n * p:
        return False
    cf = Fraction(p, p + q)
    fd = Fraction(n * p, m * (p + q))
    db = 1 - cf - fd
    _, r, _ = answers(m, n, p, q)
    return (
        min(cf, fd, db) >= SEG_MIN
        and min(Fraction(m, m + n), Fraction(n, m + n)) >= CA_MIN
        and R_RANGE[0] <= r <= R_RANGE[1]
    )


def pool() -> list[tuple[int, int, int, int]]:
    """Every (m, n, p, q) the draw can give."""
    lo, hi = MN_RANGE
    plo, phi = PQ_RANGE
    return [
        (m, n, p, q)
        for m in range(lo, hi + 1)
        for n in range(lo, hi + 1)
        for p in range(plo, phi + 1)
        for q in range(plo, phi + 1)
        if fits(m, n, p, q)
    ]


_POOL = pool()


def layout(
    m: int, n: int, p: int, q: int, angle_a: float, ac: float
) -> dict[str, tuple[float, float]]:
    """The points, A at the origin and B at (1, 0)."""
    a, b = (0.0, 0.0), (1.0, 0.0)
    c = (ac * math.cos(math.radians(-angle_a)), ac * math.sin(math.radians(-angle_a)))

    def along(t: float, x, y):  # x + t(y − x)
        return (x[0] + t * (y[0] - x[0]), x[1] + t * (y[1] - x[1]))

    f = along(p / (p + q), c, b)
    d = along(p * (m + n) / (m * (p + q)), c, b)
    g = along(m / (m + n), c, a)
    # E on BA produced: B + s(A − B) with E − F ∥ G − F
    (fx, fy), (gx, gy) = f, g
    ux, uy = gx - fx, gy - fy
    vx, vy = a[0] - b[0], a[1] - b[1]
    s = ((fx - b[0]) * uy - (fy - b[1]) * ux) / (vx * uy - vy * ux)
    e = (b[0] + s * vx, b[1] + s * vy)
    return {"A": a, "B": b, "C": c, "D": d, "E": e, "F": f, "G": g}


def _gen(rng: random.Random) -> dict:
    m, n, p, q = rng.choice(_POOL)
    angle_a = round(rng.uniform(*ANGLE_A), 1)
    ac = round(rng.uniform(*AC_LEN), 3)
    ratio, produced, area = answers(m, n, p, q)
    return {
        "m": m,
        "n": n,
        "p": p,
        "q": q,
        "angle_a": angle_a,
        "ac": ac,
        "pts": layout(m, n, p, q, angle_a, ac),
        "labels": dict(zip(ROLES, rng.choice(_NAMINGS))),
        "pose": {
            "rotate_deg": round(rng.uniform(-15, 15), 1),
            "scale": round(rng.uniform(0.85, 1.0), 3),
            "reflect": rng.random() < 0.5,
        },
        "answer_ratio": sympy.Rational(ratio.numerator, ratio.denominator),
        "reason_ratio": "prop_theorem",
        "answer_produced": sympy.Rational(produced.numerator, produced.denominator),
        "reason_produced": "prop_theorem",
        "answer_area": sympy.Rational(area.numerator, area.denominator),
        "variant": "plra",
    }


def _value_and_reason(part: str) -> dict:
    return {
        "kind": "value_and_reason",
        "marks_possible": 2,
        "value_key": f"answer_{part}",
        "part": part,
        "value_kind": "symbolic_equality",
        "reason_key": f"reason_{part}",
        "reason_set": REASONS,
        "normalize": ["whitespace"],
    }


parallel_lines_ratio_area = Problem(
    id="parallel_lines_ratio_area",
    type_id="similar_triangles",
    name="Two parallels in a triangle: two ratios and an area ratio",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _value_and_reason("ratio"),
        _value_and_reason("produced"),
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_area",
            "part": "area",
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2025 November P2", question="11.1", marks=10),
)
