"""
Trigonometry — ``sine_rule_proof`` (2026 May/June P2 8.1): a triangle drawn on
the axes, one vertex at the origin, one on the positive x-axis and the third above
it, with the two sides from the apex labelled by the small letter of the vertex
each is opposite; prove the sine rule for the two base angles.

    sin T / t = sin P / p      (or  t / sin T = p / sin P)

for T at the origin, P on the x-axis and R the apex, with RT = p and RP = t.

**The method.** The source's memo takes three routes (the height, R's coordinates,
or the area two ways); the memo here shows the first. Drop the perpendicular RK
onto TP and call it h. In the two right triangles sin T = h/p and sin P = h/t, so
h = p sin T = t sin P; dividing by pt gives the sine form, dividing by sin T sin P
the reciprocal form.

**The draw.** Three distinct letters from a pool that leaves out O, X and Y (the
axes' letters) and H (its small letter is the height's); which is at the origin,
on the axis and the apex is part of the draw. The foot of the height is the first
of K, M, N, L not in the triangle. The form, sine over side or side over sine, is
drawn. The apex lies over the base, strictly between its ends, so both base
angles are acute and the foot falls on TP: an obtuse base angle is a different
proof (sin(180° − P)), not this one. The apex's position is a layout for the
figure only; no number in the question depends on it.

Wholly hand-marked: it is a proof, and every mark is a line of the method.

Anchor: 2026 May/June P2 Q8.1 (4).
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

_LETTERS = "ABCDEFGJKLMNPQRSTUVW"  # no H, I, O, X, Y
_FEET = "KMNL"  # four, so one is free when the triangle takes three of them
_BASE = 5.0  # the base's length in layout units


def _frac(top: str, bottom: str) -> str:
    return rf"\frac{{{top}}}{{{bottom}}}"


def _gen(rng: random.Random) -> dict:
    origin, axis, apex = rng.sample(_LETTERS, 3)
    foot = next(f for f in _FEET if f not in (origin, axis, apex))
    o, a = origin.lower(), axis.lower()
    form = rng.choice(("sin_over_side", "side_over_sin"))
    # the apex strictly over the base, so both base angles are acute
    apex_x = rng.choice((1.5, 2.0, 2.5, 3.0, 3.5))
    apex_y = rng.choice((2.5, 3.0, 3.5))

    sin_o, sin_a = rf"\sin {origin}", rf"\sin {axis}"
    if form == "sin_over_side":
        statement = rf"{_frac(sin_o, o)}={_frac(sin_a, a)}"
        divide = [
            rf"{_frac(f'{a}{sin_o}', f'{a}{o}')}={_frac(f'{o}{sin_a}', f'{a}{o}')}"
            rf"\quad(\text{{dividing by }}{a}{o})",
        ]
    else:
        statement = rf"{_frac(o, sin_o)}={_frac(a, sin_a)}"
        divide = [
            rf"{_frac(f'{a}{sin_o}', f'{sin_o}{sin_a}')}"
            rf"={_frac(f'{o}{sin_a}', f'{sin_o}{sin_a}')}"
            rf"\quad(\text{{dividing by }}{sin_o}{sin_a})",
            rf"{_frac(a, sin_a)}={_frac(o, sin_o)}",
        ]
    steps = (
        rf"\text{{Construct }}{apex}{foot}\perp {origin}{axis}\text{{, with }}"
        rf"{foot}\text{{ on }}{origin}{axis}\text{{; let }}{apex}{foot}=h",
        rf"\text{{In }}\triangle {apex}{foot}{origin}:\ {sin_o}={_frac('h', a)}"
        rf"\ \Rightarrow\ h={a}{sin_o}",
        rf"\text{{In }}\triangle {apex}{foot}{axis}:\ {sin_a}={_frac('h', o)}"
        rf"\ \Rightarrow\ h={o}{sin_a}",
        rf"{a}{sin_o}={o}{sin_a}",
        *divide,
        rf"\therefore\ {statement}",
    )
    return {
        "origin": origin,
        "axis": axis,
        "apex": apex,
        "foot": foot,
        "form": form,
        "base": _BASE,
        "apex_xy": (apex_x, apex_y),
        # the sides from the apex, each labelled by the vertex it is opposite
        "side_labels": {apex + origin: a, apex + axis: o},
        "statement_latex": statement,
        "steps": steps,
        "variant": f"srp:{form}",
    }


sine_rule_proof = Problem(
    id="sine_rule_proof",
    type_id="sine_rule_proof",
    name="Prove the sine rule",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[],
    corpus_anchor=CorpusAnchor(paper="2026 May/June P2", question="8.1", marks=4),
)


if __name__ == "__main__":
    from problem_instantiation_tool.engine import Engine
    from problem_instantiation_tool.registry import InMemoryRegistry

    engine = Engine(registry=InMemoryRegistry({sine_rule_proof.id: sine_rule_proof}))
    for seed in range(6):
        p = engine.instantiate(sine_rule_proof.id, seed=seed).params
        print(f"seed {seed}: {p['statement_latex']}")
        for s in p["steps"]:
            print("   ", s)
