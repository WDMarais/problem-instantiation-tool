"""
``decay_curve_draw`` (0625 2026 May/June P42 9(a)(ii)): a tree holds a mass of
carbon-14 when it dies; the student sketches how that mass falls over the
thousands of years after, and labels one point on the curve.

The method: the amount halves in every half-life, so from the starting amount m
the curve passes through m/2 at one half-life and m/4 at two, falling ever more
slowly and never reaching zero. Three points, a mark each (the source's three
B1s): the curve's start and shape, that it never reaches the time axis, and one
labelled point. They are ours, written from the 0625 syllabus (2026-2028) 5.2.4.

**The draw.** The starting mass is an even number of micrograms, 8 to 60 (the
source: 16), so its first two halvings print exactly. The time axis runs for
13 000 to 20 000 years in whole thousands (the source: 15 000): past two
half-lives, with room to label the second beside the axis's end. The half-life is
carbon-14's own, 5700 years. This is the source's setting only (``TREE``); the
same family over other isotopes is ``decay_curve_sketch``.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import sympy

from content.settings import Grid, Setting, pick
from problem_instantiation_tool.schemas import CorpusAnchor, Problem


@dataclass(frozen=True)
class Decay:
    """One isotope somewhere: the setting (its ``amount`` at the start and the
    ``span`` of the time axis, each with its unit), the isotope's half-life in the
    span's unit, and what the amount's axis is called."""

    setting: Setting
    half_life: int | sympy.Rational
    axis: str = "mass"


TREE = Decay(
    Setting(
        "tree",
        {"amount": Grid(8, 60, 2), "span": Grid(13_000, 20_000, 1000)},
        {"amount": "µg", "span": "years"},
    ),
    half_life=5700,
)


def number_tex(x) -> str:
    """A whole number or a one-place decimal as 0625 prints it: ``5700``, ``3.8``,
    but ``11\\,400`` from ten thousand."""
    x = sympy.Rational(x)
    if x.q != 1:
        return f"{float(x):.1f}"
    return f"{x.p:,}".replace(",", r"\,") if x.p >= 10_000 else str(x.p)


def halvings(amount, half_life) -> list[tuple]:
    """The time and the amount left at one and at two half-lives, exact."""
    return [(n * half_life, sympy.Rational(amount, 2**n)) for n in (1, 2)]


def points_for(decay: Decay, amount: int) -> list[dict]:
    """The three marking points for a curve from *amount*, a mark each."""
    unit, time = decay.setting.units["amount"], decay.setting.units["span"]
    pairs = [
        f"${number_tex(left)}$ {unit} at ${number_tex(t)}$ {time}"
        for t, left in halvings(amount, decay.half_life)
    ]
    texts = (
        f"The graph is a smooth curve that starts at ${number_tex(amount)}$ {unit} on "
        f"the {decay.axis} axis and falls, steeply at first and then less and less "
        "steeply. (A small gap at the start is fine.)",
        "The curve gets less and less steep all the way along, and never reaches the "
        "time axis.",
        "One correct point on the curve has its values on both axes: "
        f"{pairs[0]}, or {pairs[1]}, or any other correct pair.",
    )
    return [{"points": [text], "cap": 1} for text in texts]


def gen_in(decays: Sequence[Decay]) -> Callable[[random.Random], dict]:
    """The generator over ``decays``: one of them, its starting amount and the end
    of its time axis."""
    by_name = {d.setting.name: d for d in decays}

    def _gen(rng: random.Random) -> dict:
        setting = pick([d.setting for d in decays], rng)
        decay, given = by_name[setting.name], setting.draw(rng)
        return {
            "setting": setting.name,
            "amount": given["amount"],
            "half_life": decay.half_life,
            "span": given["span"],
            "points": points_for(decay, given["amount"]),
        }

    return _gen


decay_curve_draw = Problem(
    id="decay_curve_draw",
    type_id="decay_curve_draw",
    name="Sketch the decay curve of a radioactive isotope",
    artifact_type="practice",
    problem_spec=gen_in([TREE]),
    verifier_spec={"kind": "points", "marks_possible": 3},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="9(a)(ii)", marks=3
    ),
)
