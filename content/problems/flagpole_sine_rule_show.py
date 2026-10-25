"""
Trigonometry — ``flagpole_sine_rule_show`` (2026 May/June P2 8.2): a vertical
flagpole AB of height h stands at B; B, C and D lie in a horizontal plane. Two
show-thats, in letters: a side from the right triangle, then a side of the ground
triangle by the sine rule.

    θ at the top (the source's):  ∠BAC = ∠BCD = θ, ∠BDC = α
        BC = h tan θ
        DC = h sin θ (1 + tan θ / tan α)

    θ the angle of elevation:     ∠ACB = ∠BCD = θ, ∠BDC = α
        BC = h / tan θ
        DC = h cos θ (1/tan θ + 1/tan α)

**The method.** In right triangle ABC the given angle gives BC from AB = h. In
triangle BCD the third angle is ∠DBC = 180° − (α + θ), so the sine rule gives
DC = BC sin(α + θ)/sin α; expand the compound angle, write BC's tan as a quotient,
split the fraction in two and read each part back as tan or 1 (the source's
memo's moves, one mark each).

**The draw.** h is a whole number from 2 to 12 (1 would print no coefficient, a
presentation of its own); the source's is 4. Where θ sits, at the top of the pole
or as the elevation from C, is drawn. Everything else is in letters, so every
draw is well-posed: there are no numbers to make it otherwise.

Wholly hand-marked: both parts are show-thats, and every mark is a line of the
method.

Anchor: 2026 May/June P2 Q8.2 (6).
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_HEIGHTS = range(2, 13)
_T, _A = r"\theta", r"\alpha"


def _gen(rng: random.Random) -> dict:
    h = rng.choice(_HEIGHTS)
    at = rng.choice(("top", "elevation"))
    sin_sum = rf"\sin({_A}+{_T})"
    expand = rf"(\sin {_A}\cos {_T}+\cos {_A}\sin {_T})"
    if at == "top":
        theta_at = r"B\hat{A}C"
        bc = rf"{h}\tan {_T}"
        bc_steps = (
            rf"\tan {_T}=\frac{{BC}}{{{h}}}\quad(\text{{in }}\triangle ABC,"
            r"\ A\hat{B}C=90^\circ)",
            rf"BC={bc}",
        )
        substituted = rf"\frac{{{h}\tan {_T}\,{expand}}}{{\sin {_A}}}"
        quotient = rf"\frac{{{h}\sin {_T}{expand}}}{{\cos {_T}\sin {_A}}}"
        split = (
            rf"{h}\sin {_T}\left(\frac{{\sin {_A}\cos {_T}}}{{\cos {_T}\sin {_A}}}"
            rf"+\frac{{\cos {_A}\sin {_T}}}{{\cos {_T}\sin {_A}}}\right)"
        )
        dc = rf"{h}\sin {_T}\left(1+\frac{{\tan {_T}}}{{\tan {_A}}}\right)"
    else:
        theta_at = r"A\hat{C}B"
        bc = rf"\frac{{{h}}}{{\tan {_T}}}"
        bc_steps = (
            rf"\tan {_T}=\frac{{{h}}}{{BC}}\quad(\text{{in }}\triangle ABC,"
            r"\ A\hat{B}C=90^\circ)",
            rf"BC={bc}",
        )
        substituted = rf"\frac{{{h}{expand}}}{{\tan {_T}\sin {_A}}}"
        quotient = rf"\frac{{{h}\cos {_T}{expand}}}{{\sin {_T}\sin {_A}}}"
        split = (
            rf"{h}\cos {_T}\left(\frac{{\sin {_A}\cos {_T}}}{{\sin {_T}\sin {_A}}}"
            rf"+\frac{{\cos {_A}\sin {_T}}}{{\sin {_T}\sin {_A}}}\right)"
        )
        dc = (
            rf"{h}\cos {_T}\left(\frac{{1}}{{\tan {_T}}}"
            rf"+\frac{{1}}{{\tan {_A}}}\right)"
        )
    dc_steps = (
        rf"D\hat{{B}}C=180^\circ-({_A}+{_T})\quad(\angle\text{{s of }}\triangle BCD)",
        rf"\frac{{DC}}{{\sin[180^\circ-({_A}+{_T})]}}=\frac{{BC}}{{\sin {_A}}}"
        r"\quad(\text{sine rule})",
        rf"DC=\frac{{BC\,{sin_sum}}}{{\sin {_A}}}"
        rf"={substituted}",
        rf"={quotient}",
        rf"={split}",
        rf"={dc}",
    )
    return {
        "h": h,
        "at": at,
        "theta_at_latex": theta_at,
        "bc_latex": bc,
        "dc_latex": dc,
        "bc_steps": bc_steps,
        "dc_steps": dc_steps,
        "variant": f"fsr:{at}",
    }


flagpole_sine_rule_show = Problem(
    id="flagpole_sine_rule_show",
    type_id="flagpole_sine_rule_show",
    name="A flagpole in 3-D: two show-thats by the sine rule",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[],
    corpus_anchor=CorpusAnchor(paper="2026 May/June P2", question="8.2", marks=6),
)


if __name__ == "__main__":
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry

    engine = Engine(
        registry=InMemoryRegistry({flagpole_sine_rule_show.id: flagpole_sine_rule_show})
    )
    for seed in range(4):
        p = engine.instantiate(flagpole_sine_rule_show.id, seed=seed).params
        print(f"seed {seed}: {p['at']} BC={p['bc_latex']}  DC={p['dc_latex']}")
        for s in p["dc_steps"]:
            print("   ", s)
