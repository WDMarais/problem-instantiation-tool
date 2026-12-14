"""
Circle geometry — ``cyclic_quad_perpendicular_chord`` (2025 November P2 10):
PQRS is a cyclic quadrilateral, and a chord QT meets SR at right angles at V; PT
and ST are drawn. Q̂₂ = RQ̂T = α is given in degrees, and R̂ = Ŝ₁. The parts:

- **angle**: QT̂S = 90° − α. R̂ = 180° − 90° − α (∠s of △QVR), then QT̂S = R̂
  (∠s in the same segment, on QS); or Ŝ₂ = Q̂₂ = α (same segment, on RT), then
  QT̂S = 90° − α (∠s of △SVT);
- **parallel**: prove PQ ∥ SR. SP̂Q = 180° − R̂ (opp ∠s of cyclic quad), Ŝ₁ = R̂
  (given), so SP̂Q + Ŝ₁ = 180° (co-interior ∠s supplementary);
- **diameter**: prove PT is a diameter. Q̂₁ = 180° − V̂₁ = 90° (co-interior ∠s,
  PQ ∥ SR), so PT subtends a right angle at Q (converse ∠ in semicircle).

**The method.** Two-column lines, a statement and its reason; the second and
third parts are riders on what the first set up.

**The figure is the geometry.** On the unit circle with the parallel chords
horizontal, Q is u° right of the top and P u° left of it, so PQ ∥ SR and T,
straight below Q, is P's opposite end of a diameter. R is at 2α − 90° + u (so the
arc RT is 2α and RQ̂T = α) and S is R mirrored, which makes R̂ = Ŝ₁. Every
numbered angle is then one of u, α, α + u, 90° − α, 90° − u or 90° − α − u.

**The draw.** α is a whole number from 20° to 40° (the source has 35°); u is
drawn uniformly over the values that keep the figure's room, to 0,1°:

- every numbered angle at least 18° wide, room for its numeral: u ≥ 18° and
  u ≤ 72° − α (the arcs QR and SP are 2(90° − α − u));
- QV at least 0,8 radii (cos u − sin w), so Q̂₂'s numeral and value, set out
  along its bisector, clear V's corner;
- VR at least 0,35 radii (cos w − sin u) and VT at least 0,5 (sin w + cos u), so
  V's four numerals and its letter clear R and T.

QV and VR shrink as u grows and VT grows, so the values make one interval. Past
40° there is none: QV is under 0,8 radii even at u = 18°. The answer turns on α
alone, as the source's does. The point letters vary and the pose turns the figure.

Engine-graded: QT̂S with its reason (value_and_reason, 1 + 1). The R̂ (or Ŝ₂)
line of the first part and both riders are marked by hand.

Anchor: 2025 November P2 Q10 (8).
"""

from __future__ import annotations

import math
import random

from content.problems.diameter_tangent_angles import TANGENT_REASONS
from content.problems.semicircle_perp_chord import REASONS as _SEMICIRCLE_REASONS
from content.reasons import widen
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

ALPHAS = range(20, 41)
U_MIN = 18.0  # every numbered angle at least this wide
U_ROOM = 72.0  # u ≤ U_ROOM − α keeps the arcs QR and SP (2(90° − α − u)) ≥ 36°
QV_MIN = 0.8  # radii: Q̂₂'s numeral and value clear V's corner
VR_MIN = 0.35  # radii: V's numerals clear R
VT_MIN = 0.5  # radii: V's numerals and letter clear T

ROLES = ("P", "Q", "R", "S", "T", "V")
# Letters by role, the cyclic quad named in order; O is left out (no centre is
# drawn, and a diameter is to be proved), I is a one.
_NAMINGS: tuple[tuple[str, ...], ...] = (
    ("P", "Q", "R", "S", "T", "V"),
    ("A", "B", "C", "D", "E", "F"),
    ("K", "L", "M", "N", "W", "R"),
    ("D", "E", "F", "G", "H", "K"),
    ("W", "X", "Y", "Z", "T", "M"),
)

# Each numbered angle: (vertex role, number, its two rays), as the source numbers
# them; V's four go round from the corner between VQ and VS.
NUMBERED: tuple[tuple[str, str, str, str], ...] = (
    ("P", "1", "S", "T"),
    ("P", "2", "T", "Q"),
    ("Q", "1", "P", "T"),
    ("Q", "2", "T", "R"),
    ("S", "1", "P", "R"),
    ("S", "2", "R", "T"),
    ("T", "1", "S", "P"),
    ("T", "2", "P", "Q"),
    ("V", "1", "Q", "S"),
    ("V", "2", "Q", "R"),
    ("V", "3", "R", "T"),
    ("V", "4", "T", "S"),
)

# QT̂S's reason: the same segment, or (the memo's other route, through Ŝ₂) the
# angles of △SVT; the step's routes accept either, each with the other beside
# it. The rest are real theorems that do not give QT̂S.
REASONS: dict[str, list[str]] = widen(
    {
        **{
            k: v
            for k, v in {**_SEMICIRCLE_REASONS, **TANGENT_REASONS}.items()
            if k not in ("same_segment", "angles_sum_triangle")
        },
        "same_segment": _SEMICIRCLE_REASONS["same_segment"],
        "angles_sum_triangle": _SEMICIRCLE_REASONS["angles_sum_triangle"],
    }
)


def layout(alpha: int, u: float) -> dict[str, float]:
    """Each circle point's position in degrees on the unit circle (V is where QT
    meets SR, computed by the figure)."""
    w = 2.0 * alpha - 90.0 + u
    return {
        "P": 90.0 + u,
        "Q": 90.0 - u,
        "R": w,
        "S": 180.0 - w,
        "T": u - 90.0,
    }


def room(alpha: float, u: float) -> tuple[float, float, float]:
    """QV, VR and VT in radii, for the layout at ``alpha`` and ``u``."""
    w = math.radians(2.0 * alpha - 90.0 + u)
    ur = math.radians(u)
    return (
        math.cos(ur) - math.sin(w),
        math.cos(w) - math.sin(ur),
        math.sin(w) + math.cos(ur),
    )


def fits(alpha: float, u: float) -> bool:
    """Whether the layout at ``alpha`` and ``u`` has the figure's room."""
    qv, vr, vt = room(alpha, u)
    return (
        U_MIN <= u <= U_ROOM - alpha and qv >= QV_MIN and vr >= VR_MIN and vt >= VT_MIN
    )


def u_range(alpha: int) -> tuple[float, float]:
    """The values of u (to 0,1°) with room at ``alpha``: one interval."""
    ok = [t / 10 for t in range(int(U_MIN * 10), int(U_ROOM * 10) + 1)]
    ok = [u for u in ok if fits(alpha, u)]
    if not ok:
        raise ValueError(f"no room for the figure at alpha = {alpha}")
    return ok[0], ok[-1]


def _gen(rng: random.Random) -> dict:
    alpha = rng.choice(ALPHAS)
    u = round(rng.uniform(*u_range(alpha)), 1)
    return {
        "alpha": alpha,
        "u": u,
        "pos": layout(alpha, u),
        "labels": dict(zip(ROLES, rng.choice(_NAMINGS))),
        "pose": {
            "rotate_deg": round(rng.uniform(0, 360), 1),
            "scale": round(rng.uniform(0.85, 1.0), 3),
            "reflect": rng.random() < 0.5,
        },
        "answer_angle": 90 - alpha,
        "reason_angle": "same_segment",
        "variant": "cqpc",
    }


cyclic_quad_perpendicular_chord = Problem(
    id="cyclic_quad_perpendicular_chord",
    type_id="circle_geometry",
    name="A cyclic quad cut at right angles by a chord: an angle, then two riders",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "value_and_reason",
            "marks_possible": 2,
            "value_key": "answer_angle",
            "part": "angle",
            "value_kind": "symbolic_equality",
            "reason_key": "reason_angle",
            "reason_set": REASONS,
            "normalize": ["whitespace"],
            # R̂ from △QVR then the same segment; or Ŝ₂ by the same segment,
            # then the angles of △SVT
            "reason_may_add": ["angles_sum_triangle"],
            "reason_routes": [
                {"needs": ["angles_sum_triangle"], "may_add": ["same_segment"]}
            ],
        },
    ],
    corpus_anchor=CorpusAnchor(paper="2025 November P2", question="10", marks=8),
)
