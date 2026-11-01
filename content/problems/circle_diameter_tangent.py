"""
Analytical geometry — ``circle_diameter_tangent``: one circle, a line cutting it
at T and V, the diameter TMR, the tangent at R, a second circle on a diameter AC
that cuts the first, and a constant added to the circle's equation (NSC P2
analytical geometry, the circle question whole).

The circle is (x − a)² + (y − b)² = r², centre M(a; b). The line y = mx + c cuts
it at T and V; R is the far end of the diameter through T, and the tangent at R
meets the line at S. The parts:

- **centre**: M, read off the equation;
- **T**: the line substituted into the circle, a quadratic with roots x_T and
  x_V (the card says which is smaller), then y_T from the line;
- **V**: the other root, and its y;
- **grad_TR**: the gradient of TR (through M);
- **tangent**: R = 2M − T, the gradient perpendicular to TR, then c;
- **chord**: a second circle has AC as a diameter, so it is
  (x − x_A)(x − x_C) + (y − y_A)(y − y_C) = 0; subtracting the first circle's
  expanded equation leaves the line through the two points where they cross;
- **k_effect**: (x − a)² + (y − b)² ± k = r² with k > 0 — the radius² becomes
  r² ∓ k, so the circle gets smaller (+k, with k < r²) or larger (−k).

T and V are lattice points of the circle, so the quadratic factorises over the
integers; the line's gradient is a whole number, as on the source's line. T is
off both axes through M, so TR and the tangent both have a gradient. S is kept
within 3r of M so the diagram holds it, and T, V, R and S at least r/2
apart so their labels read. A and C are lattice points; the chord
is never vertical, so it has a y = mx + c form.
"""

from __future__ import annotations

import math
import random

import sympy

from problem_instantiation_tool.model import Ask, Move, ProblemModel
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_x = sympy.Symbol("x")
RADII = (5, 10, 13, 15, 25)


def lattice_points(r: int) -> list[tuple[int, int]]:
    """Every (u; v) with u² + v² = r²: the circle's lattice points about M."""
    pts = []
    for u in range(-r, r + 1):
        v2 = r * r - u * u
        v = math.isqrt(v2)
        if v * v == v2:
            pts.extend({(u, v), (u, -v)})
    return sorted(pts)


def _line_through(p, q) -> tuple[sympy.Rational, sympy.Rational]:
    m = sympy.Rational(q[1] - p[1], q[0] - p[0])
    return m, sympy.Integer(p[1]) - m * p[0]


def _chord(a, b, r, A, C):
    """The common chord of the circle and the circle on diameter AC, as (m, c) —
    or None when the circles don't cross at two points or the chord is vertical."""
    nx, ny = sympy.Rational(A[0] + C[0], 2), sympy.Rational(A[1] + C[1], 2)
    rho_sq = sympy.Rational((A[0] - C[0]) ** 2 + (A[1] - C[1]) ** 2, 4)
    d_sq = (nx - a) ** 2 + (ny - b) ** 2
    rho = sympy.sqrt(rho_sq)
    if not (r - rho) ** 2 < d_sq < (r + rho) ** 2:
        return None
    # x² + Dx + y² + Ey + F = 0, the first circle; x² + Px + y² + Qy + G = 0, the second
    D, E, F = -2 * a, -2 * b, a * a + b * b - r * r
    P, Q, G = -(A[0] + C[0]), -(A[1] + C[1]), A[0] * C[0] + A[1] * C[1]
    if Q == E:
        return None  # vertical chord
    m = sympy.Rational(-(P - D), Q - E)
    c = sympy.Rational(-(G - F), Q - E)
    return m, c


def _gen(rng: random.Random) -> dict:
    for _ in range(10_000):
        r = rng.choice(RADII)
        a, b = rng.randint(-4, 6), rng.randint(-4, 6)
        pts = lattice_points(r)
        tu, tv = rng.choice([p for p in pts if p[0] and p[1]])
        vu, vv = rng.choice(pts)
        if (vu, vv) in ((tu, tv), (-tu, -tv)) or vu == tu:
            continue  # V is T, or R (the line would be the diameter), or vertical
        T, V = (a + tu, b + tv), (a + vu, b + vv)
        m, c = _line_through(T, V)
        if m == 0 or m.q != 1:
            continue
        R = (2 * a - T[0], 2 * b - T[1])
        grad_tr = sympy.Rational(R[1] - T[1], R[0] - T[0])
        m_sr = -1 / grad_tr
        c_sr = R[1] - m_sr * R[0]
        sx = (c_sr - c) / (m - m_sr)
        sy = m * sx + c
        if (sx - a) ** 2 + (sy - b) ** 2 > 9 * r * r:
            continue
        spots = (T, V, R, (sx, sy))
        if any(
            (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 < r * r / 4
            for i, p in enumerate(spots)
            for q in spots[i + 1 :]
        ):
            continue  # two of the labelled points too close to read apart
        A = (rng.randint(a - r, a + r), rng.randint(b - r, b + r))
        C = (rng.randint(a - r, a + r), rng.randint(b - r, b + r))
        if A == C:
            continue
        chord = _chord(a, b, r, A, C)
        if chord is None:
            continue
        sign = rng.choice((1, -1))
        return {
            "a": a,
            "b": b,
            "r": r,
            "line_m": m,
            "line_c": c,
            "t_left": T[0] < V[0],
            "M_x": a,
            "M_y": b,
            "T_x": T[0],
            "T_y": T[1],
            "V_x": V[0],
            "V_y": V[1],
            "grad_TR": grad_tr,
            "R_x": R[0],
            "R_y": R[1],
            "tangent_m": m_sr,
            "tangent_c": c_sr,
            "S_x": sx,
            "S_y": sy,
            "A": A,
            "C": C,
            "chord_m": chord[0],
            "chord_c": chord[1],
            "k_sign": sign,
            "k_effect": "smaller" if sign > 0 else "larger",
        }
    raise RuntimeError("circle_diameter_tangent: no clean instance found")


def model(params: dict) -> ProblemModel:
    """The drawn instance as a problem model. The givens are what the stem
    prints: the circle (as its "= 0" side), the line ST, which of T and V is
    further left, the second circle's diameter AC and the sign of k. One ask per
    part, in the paper's order. Ops: ``content.steps.lines`` and
    ``content.steps.circle``."""
    p = params
    _y = sympy.Symbol("y")
    a, b, r = p["a"], p["b"], p["r"]
    t, v, rr = (p["T_x"], p["T_y"]), (p["V_x"], p["V_y"]), (p["R_x"], p["R_y"])
    return ProblemModel(
        problem_id="circle_diameter_tangent",
        givens={
            "circle": (_x - a) ** 2 + (_y - b) ** 2 - r**2,
            "line_m": p["line_m"],
            "line_c": p["line_c"],
            "t_side": "left" if p["t_left"] else "right",
            "A": tuple(p["A"]),
            "C": tuple(p["C"]),
            "k_sign": p["k_sign"],
        },
        asks=(
            Ask(
                "centre",
                (
                    Move(
                        "complete_square",
                        {"equation": "circle"},
                        {"M_x": a, "M_y": b, "radius_sq": r**2},
                    ),
                ),
                answers=("M_x", "M_y"),
            ),
            Ask(
                "T",
                (
                    Move(
                        "meets_line",
                        {"circle": "circle", "m": "line_m", "c": "line_c"},
                        {"xs": frozenset((t[0], v[0]))},
                    ),
                    Move("pick_x", {"xs": "xs", "side": "t_side"}, {"T_x": t[0]}),
                    Move(
                        "y_at",
                        {"m": "line_m", "c": "line_c", "x": "T_x"},
                        {"T_y": t[1]},
                    ),
                ),
                answers=("T_x", "T_y"),
            ),
            Ask(
                "V",
                (
                    Move("other_x", {"xs": "xs", "x": "T_x"}, {"V_x": v[0]}),
                    Move(
                        "y_at",
                        {"m": "line_m", "c": "line_c", "x": "V_x"},
                        {"V_y": v[1]},
                    ),
                ),
                answers=("V_x", "V_y"),
            ),
            Ask(
                "grad_TR",
                (
                    Move(
                        "gradient",
                        {"p": ("T_x", "T_y"), "q": ("M_x", "M_y")},
                        {"grad_TR": p["grad_TR"]},
                    ),
                ),
                answers=("grad_TR",),
            ),
            Ask(
                "tangent",
                (
                    Move(
                        "diameter_end",
                        {"centre": ("M_x", "M_y"), "point": ("T_x", "T_y")},
                        {"R_x": rr[0], "R_y": rr[1]},
                    ),
                    Move(
                        "perpendicular", {"m": "grad_TR"}, {"tangent_m": p["tangent_m"]}
                    ),
                    Move(
                        "intercept",
                        {"m": "tangent_m", "point": ("R_x", "R_y")},
                        {"tangent_c": p["tangent_c"]},
                    ),
                ),
                answers=("R_x", "R_y", "tangent_m", "tangent_c"),
            ),
            Ask(
                "chord",
                (
                    Move(
                        "common_chord",
                        {"circle": "circle", "a": "A", "c": "C"},
                        {"chord_m": p["chord_m"], "chord_c": p["chord_c"]},
                    ),
                ),
                answers=("chord_m", "chord_c"),
            ),
            Ask(
                "k_effect",
                (
                    Move(
                        "constant_effect",
                        {"sign": "k_sign"},
                        {"k_effect": p["k_effect"]},
                    ),
                ),
                answers=("k_effect",),
            ),
        ),
    )


def _step(kind: str, key: str, part: str, **extra) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part, **extra}


circle_diameter_tangent = Problem(
    id="circle_diameter_tangent",
    type_id="circle_tangent",
    name="Circle: centre, the line's two points, diameter, tangent, common chord, k",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("symbolic_equality", "M_x", "centre"),
        _step("symbolic_equality", "M_y", "centre"),
        _step("symbolic_equality", "T_x", "T"),
        _step("symbolic_equality", "T_y", "T"),
        _step("symbolic_equality", "V_x", "V"),
        _step("symbolic_equality", "V_y", "V"),
        _step("symbolic_equality", "grad_TR", "grad_TR"),
        _step("symbolic_equality", "R_x", "tangent"),
        _step("symbolic_equality", "R_y", "tangent"),
        _step("symbolic_equality", "tangent_m", "tangent"),
        _step("symbolic_equality", "tangent_c", "tangent"),
        _step("symbolic_equality", "chord_m", "chord"),
        _step("symbolic_equality", "chord_c", "chord"),
        _step("exact_equality", "k_effect", "k_effect", normalize=["whitespace"]),
    ],
    corpus_anchor=CorpusAnchor(paper="2026 May/June P2", question="4", marks=22),
)
