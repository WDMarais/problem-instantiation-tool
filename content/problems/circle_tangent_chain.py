"""
Analytical geometry — the circle/tangent chain (P2 Q4).

One instance drives seven sub-parts that fan out from a circle centred on the
x-axis at M(a; 0), a lattice point E on it, the tangent at E, and a point C on
that tangent:

  4.1 the tangent-radius angle CÊM (always 90°),
  4.2 the tangent EC: y = mx + c,
  4.3 the length DM, where D is the tangent's x-intercept,
  4.4 the value p, with C(cx; p) on the tangent,
  4.5 S so that SEMC is a parallelogram (S = E − M + C), x_S < 0,
  4.6 whether S is inside/outside the circle after the radius grows by Δ,
  4.7 the angle ÊTM, where MT (a radius toward C) is produced to C.

Keeping M on the x-axis (as the source does) makes D and DM rational. C is a
lattice point of the tangent (so p is an integer), and the instance is searched
so x_S < 0 and the inside/outside comparison in 4.6 is unambiguous. Everything
but 4.7 is exact rational/surd; 4.7 is an angle graded numerically (tolerance). A
diagram orients the figure — points are labelled by letter only, so no answer is
given away.

The radius varies for 4.7's sake. With E − M = (dx; dy) and g = gcd(dx, dy), the
lattice points of the tangent sit R/g apart, so C k steps from E gives
EC = kR/g and tan EM̂C = EC/R = k/g: the angle depends on nothing else. On the
source's radius-5 circle g = 1, so ÊTM could only be one of the few angles with a
whole-number tangent (67.5°, 58.28°, 54.22°). The offsets below keep the radius a
whole number (multiples of 3-4-5, and 5-12-13) with g from 1 to 3, and k/g is
drawn evenly from the values it can take, so no one angle dominates.
"""

from __future__ import annotations

import math
import random
from fractions import Fraction

import sympy

from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_x = sympy.Symbol("x")
# E − M, up to order and signs: off the axes (so the tangent has a gradient and
# meets the x-axis), with a whole-number radius R and g = gcd(dx, dy) — see the
# module docstring
_OFFSETS = (
    (3, 4),  # g = 1, R = 5 (the source's circle)
    (5, 12),  # g = 1, R = 13
    (6, 8),  # g = 2, R = 10
    (9, 12),  # g = 3, R = 15
)
_K_MAX = 3  # C at most 3g steps from E, so tan EM̂C ≤ 3 (as on the source's circle)
_DELTAS = range(3, 9)  # radius increase for 4.6


def _by_tan() -> dict[Fraction, list[tuple[int, int, int]]]:
    """Every tan EM̂C = k/g the offsets reach, with the (u, v, k) that give it."""
    by_tan: dict[Fraction, list[tuple[int, int, int]]] = {}
    for u, v in _OFFSETS:
        g = math.gcd(u, v)
        for k in range(1, _K_MAX * g + 1):
            by_tan.setdefault(Fraction(k, g), []).append((u, v, k))
    return by_tan


_BY_TAN = _by_tan()
_TANS = sorted(_BY_TAN)


def _directions(u: int, v: int) -> tuple[tuple[int, int], ...]:
    """E − M in every direction: both orders, every sign."""
    return tuple(
        sorted(
            {
                (sx * i, sy * j)
                for i, j in ((u, v), (v, u))
                for sx in (1, -1)
                for sy in (1, -1)
            }
        )
    )


def _instance(a: int, dx: int, dy: int, cx: int, delta: int) -> dict | None:
    """The instance with M(a; 0), E = M + (dx; dy), C at x = cx and the radius
    grown by ``delta`` — or None when it breaks one of the conditions above."""
    r2 = dx * dx + dy * dy
    r = math.isqrt(r2)
    if r * r != r2:
        raise ValueError(f"circle_tangent_chain: ({dx}; {dy}) gives a surd radius")
    ex, ey = a + dx, dy  # E on the circle

    m = sympy.Rational(-dx, dy)  # tangent ⊥ radius
    c = sympy.Integer(ey) - m * ex
    d_x = -c / m  # tangent's x-intercept D = (d_x, 0)
    dm = abs(sympy.Integer(a) - d_x)  # M and D both on the x-axis

    p = m * cx + c
    if p != int(p):
        return None
    p = int(p)
    if cx == ex:  # C must differ from E
        return None
    if (cx - a) ** 2 + p**2 <= r2:  # C must lie outside the circle
        return None
    s_x, s_y = ex - a + cx, ey + p  # S = E - M + C
    if s_x >= 0:  # the x_S < 0 branch of the parallelogram
        return None

    r_new = r + delta
    ms2 = (a - s_x) ** 2 + s_y**2
    if abs(ms2 - r_new**2) < 3:  # keep the comparison off the boundary
        return None
    region = "outside" if ms2 > r_new**2 else "inside"

    # 4.7: angle ÊTM. MT is a radius toward C, so ∠EMT = ∠(E−M, C−M);
    # ME = MT = R, so the isosceles base angle ∠ETM = (180 − ∠EMT)/2.
    ux, uy = dx, dy  # E − M
    wx, wy = cx - a, p  # C − M
    cos_emt = (ux * wx + uy * wy) / (r * math.hypot(wx, wy))
    angle_emt = math.degrees(math.acos(max(-1.0, min(1.0, cos_emt))))
    angle_etm = (180.0 - angle_emt) / 2.0

    return {
        "radius": r,
        "radius_sq": r2,
        "a": a,
        "dx": dx,
        "dy": dy,
        "ex": ex,
        "ey": ey,
        "cx": cx,
        "delta": delta,
        "answer_angle_cem": sympy.Integer(90),
        "tangent_gradient": m,
        "tangent_c": c,
        "tangent_rhs": m * _x + c,
        "d_x": d_x,
        "answer_DM": dm,
        "answer_p": sympy.Integer(p),
        "answer_Sx": sympy.Integer(s_x),
        "answer_Sy": sympy.Integer(s_y),
        "answer_MS": sympy.sqrt(ms2),
        "answer_region": region,
        "r_new": r_new,
        "ms2": ms2,
        "answer_angle_etm": round(angle_etm, 2),
    }


def _generate(rng: random.Random) -> dict:
    # tan EM̂C first, evenly, so the rejections below cannot skew it; then a
    # circle and a step count that give it
    tan = rng.choice(_TANS)
    for _ in range(4000):
        u, v, k = rng.choice(_BY_TAN[tan])
        dx, dy = rng.choice(_directions(u, v))
        g = math.gcd(dx, dy)
        a = rng.randint(-3, 7)
        # C is k lattice steps (−dy/g; dx/g) from E, on either side of it
        k *= rng.choice((1, -1))
        cx = a + dx - k * dy // g
        inst = _instance(a, dx, dy, cx, rng.choice(_DELTAS))
        if inst is not None:
            return inst
    raise RuntimeError("circle_tangent_chain: no clean instance found")


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model. The givens are what the paper
    prints: the circle (its centre M on the x-axis and r²), E, C's x, and p, which
    4.4 asks the student to show and so prints; 4.5 on read that printed p, so a
    slip in the tangent does not carry into S. 4.6 adds the radius's growth. One
    ask per part, in the paper's order. Ops: ``content.steps.lines`` and
    ``content.steps.circle``."""
    p = params
    centre, e = (p["a"], 0), (p["ex"], p["ey"])
    m, c = p["tangent_gradient"], p["tangent_c"]
    return ProblemModel(
        problem_id="circle_tangent_chain",
        givens={
            "centre": centre,
            "radius_sq": p["radius_sq"],
            "E": e,
            "cx": p["cx"],
            "p_shown": p["answer_p"],
        },
        asks=(
            Ask(
                "CEM",
                (Move("tangent_radius_angle", {}, {"answer_angle_cem": 90}),),
                answers=("answer_angle_cem",),
            ),
            Ask(
                "tangent",
                (
                    Move(
                        "gradient",
                        {"p": "centre", "q": "E"},
                        {"m_ME": sympy.Rational(p["dy"], p["dx"])},
                    ),
                    Move("perpendicular", {"m": "m_ME"}, {"tangent_gradient": m}),
                    Move(
                        "intercept",
                        {"m": "tangent_gradient", "point": "E"},
                        {"tangent_c": c},
                    ),
                    Move(
                        "line",
                        {"m": "tangent_gradient", "c": "tangent_c"},
                        {"tangent_rhs": p["tangent_rhs"]},
                    ),
                ),
                answers=("tangent_gradient", "tangent_c"),
            ),
            Ask(
                "DM",
                (
                    Move(
                        "x_intercept",
                        {"m": "tangent_gradient", "c": "tangent_c"},
                        {"D": (p["d_x"], 0)},
                    ),
                    Move(
                        "length",
                        {"p": "D", "q": "centre"},
                        {"answer_DM": p["answer_DM"]},
                    ),
                ),
                answers=("answer_DM",),
            ),
            Ask(
                "p",
                (
                    Move(
                        "y_at",
                        {"m": "tangent_gradient", "c": "tangent_c", "x": "cx"},
                        {"p": p["answer_p"]},
                    ),
                ),
                answers=(),  # a show-that: the value is printed, so hand-marked
            ),
            Ask(
                "S",
                (
                    Move(
                        "opposite_vertex",
                        {"corner": "centre", "p": "E", "q": ("cx", "p_shown")},
                        {"answer_Sx": p["answer_Sx"], "answer_Sy": p["answer_Sy"]},
                    ),
                ),
                answers=("answer_Sx", "answer_Sy"),
            ),
            Ask(
                "S_inside",
                (
                    Move("radius", {"radius_sq": "radius_sq"}, {"r": p["radius"]}),
                    Move(
                        "grow_radius",
                        {"radius": "r", "by": "delta"},
                        {"r_new": p["r_new"]},
                    ),
                    Move(
                        "length",
                        {"p": "centre", "q": ("answer_Sx", "answer_Sy")},
                        {"answer_MS": p["answer_MS"]},
                    ),
                    Move(
                        "inside_or_outside",
                        {"distance": "answer_MS", "radius": "r_new"},
                        {"answer_region": p["answer_region"]},
                    ),
                ),
                answers=("answer_MS", "answer_region"),
                givens={"delta": p["delta"]},
            ),
            Ask(
                "ETM",
                (
                    Move(
                        "isosceles_base_angle",
                        {"apex": "centre", "p": "E", "q": ("cx", "p_shown")},
                        {"answer_angle_etm": p["answer_angle_etm"]},
                    ),
                ),
                answers=("answer_angle_etm",),
            ),
        ),
    )


problem = Problem(
    id="circle_tangent_chain",
    type_id="circle_tangent",
    name="Circle/tangent chain: angle, tangent, DM, p, parallelogram, region, ÊTM",
    artifact_type="practice",
    problem_spec=_generate,
    verifier_spec=[
        {
            "kind": "numeric_equality",
            "marks_possible": 1,
            "param_key": "answer_angle_cem",
            "part": "CEM",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "tangent_gradient",
            "part": "tangent",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "tangent_c",
            "part": "tangent",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 2,
            "param_key": "answer_DM",
            "part": "DM",
        },
        # 4.4 "show that p = …" gives the value in the question, so there is nothing
        # for the engine to grade — it is a hand-marked step (auto 0), not scored here.
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_Sx",
            "part": "S",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_Sy",
            "part": "S",
        },
        {
            "kind": "symbolic_equality",
            "marks_possible": 1,
            "param_key": "answer_MS",
            "part": "S_inside",
        },
        {
            "kind": "exact_equality",
            "marks_possible": 1,
            "param_key": "answer_region",
            "part": "S_inside",
        },
        {
            "kind": "numeric_equality",
            "marks_possible": 2,
            "param_key": "answer_angle_etm",
            "part": "ETM",
            "tolerance": 0.5,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="2025 May/June P2",
        question="4",
        marks=20,
    ),
)


if __name__ == "__main__":
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry
    from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

    engine = Engine(registry=InMemoryRegistry({problem.id: problem}))
    inst = engine.instantiate(problem.id, seed=42)
    p = inst.params
    print(f"circle (x-{p['a']})^2+y^2={p['radius_sq']}  E=({p['ex']};{p['ey']})")
    print(f"C=({p['cx']};{p['answer_p']})  tangent y={sympy.latex(p['tangent_rhs'])}")
    print(f"DM={p['answer_DM']}  S=({p['answer_Sx']};{p['answer_Sy']})")
    print(f"MS={p['answer_MS']}  r_new={p['r_new']} -> {p['answer_region']}")
    print(f"angle ETM={p['answer_angle_etm']}")

    keys = [
        "answer_angle_cem",
        "tangent_gradient",
        "tangent_c",
        "answer_DM",
        "answer_Sx",
        "answer_Sy",
        "answer_MS",
        "answer_region",
        "answer_angle_etm",
    ]
    attempt = SolutionAttempt(steps=[SubmittedStep(p[k]) for k in keys])
    res = inst.verifier.rate(attempt)
    print(f"all correct: {res.marks_awarded}/{res.marks_possible} ok={res.is_correct}")
