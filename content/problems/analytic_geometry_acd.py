"""
Analytical geometry — the ΔACD chain (P2 Q3, another year's shape).

One triangle drives seven sub-parts. C lies on the x-axis and D is given, so the
side DC is known outright: its gradient, its equation and its length. B is a
point strictly between D and C whose y-coordinate k the stem hides, so k comes
from DC's equation, and B splits DC in the ratio DB/DC. A line through B parallel
to CA meets AD at E, and ΔDBE compares with ΔDCA (or with the quadrilateral BCAE
left over) by the square of that ratio. Last, the third vertex A comes from the
gradient and length of AC: two points on that line lie at that distance from C,
one on each side of the x-axis, and the question says which side A is on.

Every value is exact. DC runs along g·(u; v) with (u; v) a primitive direction and
g ≥ 2, so B = C + j·(u; v) is a lattice point strictly inside DC, k = j·v is an
integer and DB/DC = (g − j)/g. AC runs along t·(p; q), so A is a lattice point and
AC = |t|·√(p² + q²). Lengths stay in surd form.

Each part's final value is engine-graded (A's two coordinates a mark each); the
derivations are hand-marked.
"""

from __future__ import annotations

import math
import random
from math import gcd

import sympy

from content.steps import lines
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# primitive directions with both components non-zero: neither DC nor AC is
# vertical (each has a gradient) or lies along the x-axis (D and A are off it)
_DIRECTIONS = tuple(
    (u, v)
    for u in range(-5, 6)
    for v in range(-5, 6)
    if u and v and gcd(abs(u), abs(v)) == 1
)
_MIN_ANGLE = 20  # degrees: every interior angle of ΔACD is at least this
# B splits DC at DB/DC = (g − j)/g. Each (g; j) with j coprime to g is a different
# ratio, so drawing among them spreads the ratio evenly across the 9 of them.
_SPLITS = tuple((g, j) for g in range(2, 6) for j in range(1, g) if gcd(g, j) == 1)
# The largest coordinate step from C to D or to A, so the figure stays legible. A
# long DC (g = 5) only fits a short direction, so a tighter bound or a larger g
# crowds DC's gradient onto ±1, ±2 and ±1/2.
_MAX_STEP = 15
_C_X = tuple(x for x in range(-8, 9) if x)  # C ≠ O, so DC's y-intercept isn't 0
_AREA_ASKS = ("triangle", "quad")  # ΔDBE against ΔDCA, or against BCAE


def _instance(
    c: int, u: int, v: int, g: int, j: int, p: int, q: int, t: int, area_ask: str
) -> dict:
    """The instance with C = (c; 0), D = C + g·(u; v), B = C + j·(u; v) and
    A = C + t·(p; q), comparing ΔDBE with ΔDCA (``area_ask`` "triangle") or with
    BCAE ("quad"). Raises ValueError on inputs that don't make the figure."""
    if not (u and v and p and q and 0 < j < g and t):
        raise ValueError(f"no triangle ACD with B inside DC: {(u, v, g, j, p, q, t)}")
    if q * u == p * v:
        raise ValueError(f"AC ∥ DC: ({p}; {q}) and ({u}; {v})")
    if area_ask not in _AREA_ASKS:
        raise ValueError(f"area_ask must be one of {_AREA_ASKS}, not {area_ask!r}")
    d_x, d_y = c + g * u, g * v
    a_x, a_y = c + t * p, t * q
    b_x = c + j * u
    C, D, A = (c, 0), (d_x, d_y), (a_x, a_y)
    # the asked values come from the points, as a student's do (lines.* steps)
    grad_dc = lines.gradient(D, C)
    c_dc = lines.intercept(grad_dc, C)
    k = grad_dc * b_x + c_dc  # B on DC
    if not k.is_integer:
        raise ValueError(f"B = ({b_x}; {k}) is not a lattice point: j·(u; v) broke")
    B = (b_x, int(k))
    ratio = lines.length(D, B) / lines.length(D, C)  # DB/DC, = (g − j)/g
    area_ratio = ratio**2 if area_ask == "triangle" else ratio**2 / (1 - ratio**2)
    # E on AD with DE/DA = DB/DC, since BE ∥ CA (for the figure)
    e_x = d_x + ratio * (a_x - d_x)
    e_y = d_y + ratio * (a_y - d_y)
    return {
        "c_x": c,
        "d_x": d_x,
        "d_y": d_y,
        "b_x": b_x,
        "u": u,
        "v": v,
        "g": g,
        "j": j,
        "p": p,
        "q": q,
        "t": t,
        "side": "above" if a_y > 0 else "below",
        "area_ask": area_ask,
        "dc2": lines.distance_sq(D, C),
        "db2": lines.distance_sq(D, B),
        "grad_ac": lines.gradient(C, A),
        "ac2": lines.distance_sq(C, A),
        "e_x": e_x,
        "e_y": e_y,
        "rejected_x": c - t * p,
        "rejected_y": -t * q,
        "answer_grad_DC": grad_dc,
        "answer_c_DC": c_dc,
        "answer_k": sympy.Integer(k),
        "answer_DC": lines.length(D, C),
        "answer_DB_DC": ratio,
        "answer_area_ratio": area_ratio,
        "answer_Ax": sympy.Integer(a_x),
        "answer_Ay": sympy.Integer(a_y),
    }


def _fits(g: int, d: tuple[int, int]) -> bool:
    return abs(g) * max(abs(d[0]), abs(d[1])) <= _MAX_STEP


def _min_angle(*pts: tuple[float, float]) -> float:
    """The smallest interior angle, in degrees, of the triangle on three points."""
    angles = []
    for i, (ox, oy) in enumerate(pts):
        (ax, ay), (bx, by) = pts[i - 1], pts[(i + 1) % 3]
        v1, v2 = (ax - ox, ay - oy), (bx - ox, by - oy)
        cross = v1[0] * v2[1] - v1[1] * v2[0]
        dot = v1[0] * v2[0] + v1[1] * v2[1]
        angles.append(math.degrees(math.atan2(abs(cross), dot)))
    return min(angles)


def _gen(rng: random.Random) -> dict:
    c = rng.choice(_C_X)
    g, j = rng.choice(_SPLITS)
    u, v = rng.choice([d for d in _DIRECTIONS if _fits(g, d)])
    while True:
        p, q = rng.choice(_DIRECTIONS)
        t = rng.randint(1, 3)
        side = rng.choice(("above", "below"))
        if (q > 0) != (side == "above"):
            t = -t  # A = C + t·(p; q) lies on that side; C − t·(p; q) doesn't
        a, d = (c + t * p, t * q), (c + g * u, g * v)
        # a flatter triangle reads as one line in the figure (this also rules
        # out AC ∥ DC, whose smallest angle is 0°)
        if _fits(t, (p, q)) and _min_angle((c, 0), d, a) >= _MIN_ANGLE:
            break
    return _instance(c, u, v, g, j, p, q, t, rng.choice(_AREA_ASKS))


problem = Problem(
    id="analytic_geometry_acd",
    type_id="analytic_geometry",
    name="Triangle ACD chain: side DC, a point on it, a parallel's area ratio, A",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_grad_DC",
            "part": "grad_DC",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_c_DC",
            "part": "line_DC",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_k",
            "part": "k",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_DC",
            "part": "DC",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_DB_DC",
            "part": "DB_DC",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_area_ratio",
            "part": "area_ratio",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_Ax",
            "part": "A",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_Ay",
            "part": "A",
        },
    ],
    # the paper's 19 marks are 8 engine-graded; the anchor's marks are checked
    # against the verifier's total, so it records none
    corpus_anchor=CorpusAnchor(paper="2024 Nov P2", question="3"),
)


if __name__ == "__main__":
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry
    from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

    engine = Engine(registry=InMemoryRegistry({problem.id: problem}))
    inst = engine.instantiate(problem.id, seed=42)
    p = inst.params
    print(f"C=({p['c_x']};0)  D=({p['d_x']};{p['d_y']})  B=({p['b_x']};k)")
    print(f"m_DC={p['answer_grad_DC']}  c={p['answer_c_DC']}  k={p['answer_k']}")
    print(f"DC={p['answer_DC']}  DB/DC={p['answer_DB_DC']}")
    print(f"area ({p['area_ask']})={p['answer_area_ratio']}")
    print(f"m_AC={p['grad_ac']}  AC²={p['ac2']}  A {p['side']}")
    print(f"A=({p['answer_Ax']};{p['answer_Ay']})")

    keys = [s["param_key"] for s in problem.verifier_spec]
    attempt = SolutionAttempt(steps=[SubmittedStep(p[k]) for k in keys])
    res = inst.verifier.rate(attempt)
    print(f"all correct: {res.marks_awarded}/{res.marks_possible} ok={res.is_correct}")
