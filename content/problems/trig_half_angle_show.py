"""
Trigonometry — ``trig_half_angle_show`` (2026 May/June P2 5.3): without a
calculator, show that a ratio of an angle past 90° is a root of a double-angle
cosine,

    F(φ) = σ·√((cos 2θ + 1)/2)    or    F(φ) = σ·√((1 − cos 2θ)/2).

**The method.** Four moves, one mark each in the source's memo:

    reduction     F(φ) = σ·F(ψ), ψ the reference angle of φ, σ its CAST sign
    co-ratio      F(ψ) = G(θ), θ = 90° − ψ, G the co-function of F
    double angle  cos 2θ = 2cos²θ − 1  or  cos 2θ = 1 − 2sin²θ, made G²(θ)
    root          G(θ) = +√(…), θ acute; then the sign σ in front

The printed cosine is of 2θ, not of 2ψ, which is what asks for the co-ratio.
(cos 2θ = −cos 2ψ, so a student who skips it can still get there; the memo shows
the source's route.)

**The draw.** F ∈ {sin, cos}; ψ a multiple of 5° from 5° to 85°; φ = 180° − ψ,
180° + ψ or 360° − ψ (past 90°, so the reduction is always a move). Every draw is
well-posed: ψ = 45° (G(θ) = F(ψ), the co-ratio does nothing visible) and the
special θ stay at their natural rate.

Wholly hand-marked: it is a "show that", and every mark is a line of the method.

Anchor: 2026 May/June P2 Q5.3 (4).
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_CO = {"sin": "cos", "cos": "sin"}
_STEP = 5
_REFERENCES = range(_STEP, 90, _STEP)


def _sign(fn: str, quadrant: int) -> int:
    """CAST: the sign of fn in quadrant 2, 3 or 4."""
    if quadrant == 2:
        return 1 if fn == "sin" else -1
    if quadrant == 3:
        return -1
    return 1 if fn == "cos" else -1


def _phi(psi: int, quadrant: int) -> int:
    return {2: 180 - psi, 3: 180 + psi, 4: 360 - psi}[quadrant]


def _radicand(co: str, two_theta: int) -> str:
    if co == "cos":  # cos 2θ = 2cos²θ − 1
        return rf"\frac{{\cos {two_theta}^\circ+1}}{{2}}"
    return rf"\frac{{1-\cos {two_theta}^\circ}}{{2}}"  # cos 2θ = 1 − 2sin²θ


def _gen(rng: random.Random) -> dict:
    fn = rng.choice(("sin", "cos"))
    psi = rng.choice(_REFERENCES)
    quadrant = rng.choice((2, 3, 4))
    phi = _phi(psi, quadrant)
    sign = _sign(fn, quadrant)
    co = _CO[fn]
    theta = 90 - psi
    two_theta = 2 * theta
    s = "-" if sign < 0 else ""
    root = rf"\sqrt{{{_radicand(co, two_theta)}}}"
    if co == "cos":
        double = rf"\cos {two_theta}^\circ=2\cos^2 {theta}^\circ-1"
    else:
        double = rf"\cos {two_theta}^\circ=1-2\sin^2 {theta}^\circ"
    return {
        "fn": fn,
        "co": co,
        "phi": phi,
        "psi": psi,
        "quadrant": quadrant,
        "sign": sign,
        "theta": theta,
        "two_theta": two_theta,
        "lhs_latex": rf"\{fn} {phi}^\circ",
        "rhs_latex": rf"{s}{root}",
        "steps": (
            rf"\{fn} {phi}^\circ={s}\{fn} {psi}^\circ={s}\{co} {theta}^\circ",
            double,
            rf"\{co}^2 {theta}^\circ={_radicand(co, two_theta)}",
            rf"\{co} {theta}^\circ={root}\quad(\{co} {theta}^\circ>0)",
            rf"\therefore\ \{fn} {phi}^\circ={s}{root}",
        ),
        "variant": f"has:{fn}:q{quadrant}",
    }


trig_half_angle_show = Problem(
    id="trig_half_angle_show",
    type_id="trig_half_angle_show",
    name="Show a ratio as a root of a double-angle cosine",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[],
    corpus_anchor=CorpusAnchor(paper="2026 May/June P2", question="5.3", marks=4),
)
