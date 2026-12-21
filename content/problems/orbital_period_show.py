"""
``orbital_period_show`` (Cambridge 0625 2026 May/June P42 11(b), 3 marks): a
planet's average orbital radius r km and average orbital speed v km/h, each to
3 sf in standard form; show that its orbital period is T years (T to 3 sf).

The method: the period is the orbit's length over the speed, T = 2πr / v, in
hours; then hours to years, ÷ (24 × 365).

**Accuracy.** A show-that: the target is printed, so the marks are for the
working. The period in hours is ``rounded_equality`` to 3 sf (the mark scheme's
104 000 hours); the period in years to 4 sf, one figure past the printed target
(its 11.87), carried forward from the student's own hours.

**Marks.** The formula (B1), by hand; the hours (B1) and the years (B1),
engine-graded.

**The draw.** r is 5.00 × 10⁷ to 4.50 × 10⁹ km to 3 sf, from inside Mercury's
orbit to Neptune's (the source: 7.78 × 10⁸ km, Jupiter's). The speed is not drawn
apart from it: it is the speed of a circular orbit of that radius about the Sun,
v = √(GM/r), to 3 sf, so every planet is one that could exist (the source's
4.70 × 10⁴ km/h is Jupiter's to 3 sf). Nothing is rejected.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem
from problem_instantiation_tool.verifier import rounded_text

GM_SUN = sympy.Integer(132712440018) * 10**9  # m³/s², the Sun's
HOURS_PER_YEAR = 24 * 365
R_LEAST, R_MOST = 5 * 10**7, 45 * 10**8  # km


def orbital_speed(r_km: int) -> sympy.Rational:
    """The speed of a circular orbit of radius ``r_km`` about the Sun, in km/h,
    to 3 sf."""
    v = sympy.sqrt(GM_SUN / (r_km * 1000)) * sympy.Rational(36, 10)
    return sympy.Rational(rounded_text(v, ("sf", 3)))


def answers(r: int, v: sympy.Rational) -> dict:
    """The exact period in hours and in years, and the target printed (3 sf)."""
    hours = 2 * sympy.pi * r / v
    years = hours / HOURS_PER_YEAR
    return {
        "hours": hours,
        "years": years,
        "years_shown": sympy.Rational(rounded_text(years, ("sf", 3))),
    }


def _gen(rng: random.Random) -> dict:
    while True:
        r = rng.randint(100, 999) * 10 ** rng.choice((5, 6, 7))
        if R_LEAST <= r <= R_MOST:
            break
    v = orbital_speed(r)
    return {"r": r, "v": v} | answers(r, v)


orbital_period_show = Problem(
    id="orbital_period_show",
    type_id="orbital_period_show",
    name="Show a planet's orbital period from its radius and speed",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "rounded_equality",
            "accept": "rounds_to",
            "marks_possible": 1,
            "param_key": "hours",
            "sf": 3,
        },
        {
            "kind": "rounded_equality",
            "accept": "rounds_to",
            "marks_possible": 1,
            "param_key": "years",
            "sf": 4,
            "depends_on": [0],
            "symbolic_expr": f"step0_result / {HOURS_PER_YEAR}",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0625 2026 May/June P42", question="11(b)", marks=3
    ),
)
