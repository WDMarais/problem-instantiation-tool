"""
``decay_curve_draw`` (0625 2026 May/June P42 9(a)(ii)): a tree holds a mass of
carbon-14 when it dies; the student sketches how that mass falls over the
thousands of years after, and labels one point on the curve.

The method: the mass halves in every half-life, so from the starting mass m the
curve passes through m/2 at one half-life and m/4 at two, falling ever more
slowly and never reaching zero. Three points, a mark each (the source's three
B1s): the curve's start and shape, that it never reaches the time axis, and one
labelled point. They are ours, written from the 0625 syllabus (2026-2028) 5.2.4.

**The draw.** The starting mass is an even number of micrograms, 8 to 60 (the
source: 16), so its first two halvings print exactly. The time axis runs for
13 000 to 20 000 years in whole thousands (the source: 15 000): past two
half-lives, with room to label the second beside the axis's end. The half-life is
carbon-14's own, 5700 years. This is the source's setting only.
"""

from __future__ import annotations

import random
from fractions import Fraction

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

HALF_LIFE = 5700  # years, carbon-14, as the source gives it


def year_tex(years: int) -> str:
    """Years as 0625 prints them: ``5700``, but ``11\\,400`` from ten thousand."""
    return f"{years:,}".replace(",", r"\,") if years >= 10_000 else str(years)


def mass_text(mass: Fraction) -> str:
    """A mass that is a whole number or a half: ``8``, ``4.5``."""
    return str(mass.numerator) if mass.denominator == 1 else f"{float(mass):.1f}"


def points_for(mass: int, half_life: int) -> list[dict]:
    """The three marking points for a curve from *mass*, a mark each."""
    half, quarter = (mass_text(Fraction(mass, 2**n)) for n in (1, 2))
    return [
        {
            "points": [
                f"The graph is a smooth curve that starts at ${mass}$ µg on the mass "
                "axis and falls, steeply at first and then less and less steeply. (A "
                "small gap at the start is fine.)"
            ],
            "cap": 1,
        },
        {
            "points": [
                "The curve gets less and less steep all the way along, and never "
                "reaches the time axis."
            ],
            "cap": 1,
        },
        {
            "points": [
                "One correct point on the curve has its values on both axes: "
                f"${half}$ µg at ${year_tex(half_life)}$ years, or ${quarter}$ µg at "
                f"${year_tex(2 * half_life)}$ years, or any other correct pair."
            ],
            "cap": 1,
        },
    ]


def _gen(rng: random.Random) -> dict:
    mass = 2 * rng.randint(4, 30)
    return {
        "mass": mass,
        "half_life": HALF_LIFE,
        "span": 1000 * rng.randint(13, 20),
        "points": points_for(mass, HALF_LIFE),
    }


decay_curve_draw = Problem(
    id="decay_curve_draw",
    type_id="decay_curve_draw",
    name="Sketch the decay curve of a radioactive isotope",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "points", "marks_possible": 3},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="9(a)(ii)", marks=3
    ),
)
