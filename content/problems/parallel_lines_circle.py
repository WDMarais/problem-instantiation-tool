"""
Analytical geometry — ``parallel_lines_circle``: a line AS through C on the
y-axis with B the midpoint of AC, a parallel line LF through F on the y-axis, a
line AE meeting LF at E, the circle through C, S and F, and the angle at E (NSC
P2 analytical geometry, the straight-line question whole).

C(0; c) is above the x-axis and F(0; f) below it. The parts:

- **A**: A = 2B − C, from the midpoint formula;
- **LF**: m_LF = m_AS (parallel), and F is its y-intercept;
- **E**: AE (given) and LF equated;
- **circle**: S is the foot of the perpendicular from F to AS, so m_FS × m_AS = −1,
  ∠CSF = 90° and CF is a diameter: the centre is the midpoint of CF and the
  radius half of CF;
- **angle**: ∠AEG = the difference of the inclinations of LF and AE (an
  exterior angle of ΔGTE, where G and T are where LF and AE meet the x-axis).

AS slopes either way (A left of the y-axis or right of it, a mirror image). E is
a lattice point of LF strictly between G and F, so it is below the x-axis and the
angle at E is the inclinations' difference; AE is then the line through A and E,
with whatever gradient that gives (as on the source, a half). A is above the
x-axis, so T lies between A and E.

The labelled points (and O) are kept at least 8% of the figure's larger side
apart, so the diagram's labels read; a steep AS crowds G, T and E together and
is redrawn.

The circle's centre is the midpoint of CF, so it is a half when c + f is odd
(the source's c + f = 0 puts it at O).
"""

from __future__ import annotations

import math
import random

import sympy

from content.steps import lines
from problem_instantiation_tool.schemas import CorpusAnchor, Problem


def angle_at(vertex, p, q) -> float:
    """∠p·vertex·q in degrees, from the vectors along its arms."""
    ux, uy = float(p[0] - vertex[0]), float(p[1] - vertex[1])
    vx, vy = float(q[0] - vertex[0]), float(q[1] - vertex[1])
    cos = (ux * vx + uy * vy) / (math.hypot(ux, uy) * math.hypot(vx, vy))
    return math.degrees(math.acos(max(-1.0, min(1.0, cos))))


def _crowded(spots) -> bool:
    """Whether two labelled points (O among them) sit closer than 8% of the
    figure's larger side, too close for their labels to read apart."""
    pts = [(float(px), float(py)) for px, py in spots]
    span = max(
        max(px for px, _ in pts) - min(px for px, _ in pts),
        max(py for _, py in pts) - min(py for _, py in pts),
    )
    return any(
        math.dist(p, q) < 0.08 * span for i, p in enumerate(pts) for q in pts[i + 1 :]
    )


def _gen(rng: random.Random) -> dict:
    for _ in range(10_000):
        c, f = rng.randint(2, 9), rng.randint(-9, -2)
        side = rng.choice((1, -1))  # A left of the y-axis (−1) or right of it
        B = (side * rng.randint(2, 6), c + rng.randint(1, 6))
        C = (0, c)
        A = (2 * B[0] - C[0], 2 * B[1] - C[1])
        m = lines.gradient(B, C)
        g_x = -f / m  # G, where LF meets the x-axis
        # E: a lattice point of LF strictly between G and F
        step = m.q
        e_xs = [k for k in range(-60, 61) if k and k % step == 0 and 0 < k / g_x < 1]
        if not e_xs:
            continue
        e_x = rng.choice(e_xs)
        E = (e_x, int(m * e_x + f))
        if E[0] == A[0]:
            continue  # AE would be vertical
        p = lines.gradient(A, E)
        q = lines.intercept(p, A)
        t_x = -q / p  # T, where AE meets the x-axis
        theta_ae, theta_lf = lines.inclination(p), lines.inclination(m)
        aeg = angle_at(E, A, (g_x, 0))
        if abs(aeg - abs(theta_lf - theta_ae)) > 1e-9:
            continue
        m_fs = lines.perpendicular(m)
        # S: AS (y = mx + c) meets FS (y = m_fs·x + f)
        s_x = (f - c) / (m - m_fs)
        S = (s_x, m * s_x + c)
        spots = [A, B, C, S, (g_x, 0), (t_x, 0), E, (0, f), (0, 0)]
        if _crowded(spots):
            continue
        return {
            "c": c,
            "f": f,
            "B": B,
            "A": A,
            "A_x": A[0],
            "A_y": A[1],
            "m_AS": m,
            "lf_m": m,
            "lf_c": f,
            "G_x": g_x,
            "ae_m": p,
            "ae_c": q,
            "T_x": t_x,
            "E_x": E[0],
            "E_y": E[1],
            "S": S,
            "m_FS": m_fs,
            "circle_k": sympy.Rational(c + f, 2),
            "r_sq": sympy.Rational(c - f, 2) ** 2,
            "theta_ae": round(theta_ae, 2),
            "theta_lf": round(theta_lf, 2),
            # from the inclinations as printed, so the memo's subtraction holds
            "angle_AEG": round(abs(round(theta_lf, 2) - round(theta_ae, 2)), 2),
        }
    raise RuntimeError("parallel_lines_circle: no clean instance found")


def _step(kind: str, key: str, part: str, **extra) -> dict:
    return {"kind": kind, "marks_possible": 1, "param_key": key, "part": part, **extra}


parallel_lines_circle = Problem(
    id="parallel_lines_circle",
    type_id="analytic_geometry",
    name="Midpoint, parallel line, two lines meeting, circle on a diameter, angle",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        _step("symbolic_equality", "A_x", "A"),
        _step("symbolic_equality", "A_y", "A"),
        _step("symbolic_equality", "lf_m", "LF"),
        _step("symbolic_equality", "lf_c", "LF"),
        _step("symbolic_equality", "E_x", "E"),
        _step("symbolic_equality", "E_y", "E"),
        _step("symbolic_equality", "circle_k", "circle"),
        _step("symbolic_equality", "r_sq", "circle"),
        _step("numeric_equality", "theta_ae", "angle", tolerance=0.05),
        _step("numeric_equality", "theta_lf", "angle", tolerance=0.05),
        _step("numeric_equality", "angle_AEG", "angle", tolerance=0.05),
    ],
    corpus_anchor=CorpusAnchor(paper="2026 May/June P2", question="3", marks=18),
)
