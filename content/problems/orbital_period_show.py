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

**Settings.** This is the source's setting only (``PLANET``), the paper slot's;
``orbital_period_from_speed`` draws over moons of Jupiter and satellites of the
Earth as well, through the same generator (``gen_in``) and card.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import sympy

from content.settings import pick
from problem_instantiation_tool.schemas import CorpusAnchor, Problem
from problem_instantiation_tool.verifier import rounded_text

GM_SUN = sympy.Integer(132712440018) * 10**9  # m³/s², the Sun's
HOURS_PER_YEAR = 24 * 365
R_LEAST, R_MOST = 5 * 10**7, 45 * 10**8  # km

# a speed in m/s, in each unit a speed may be given in
_FROM_M_PER_S = {"km/h": sympy.Rational(36, 10), "km/s": sympy.Rational(1, 1000)}


@dataclass(frozen=True)
class Orbit:
    """One setting: what orbits what (``name``, the key the card's words read),
    the central body's GM in m³/s², the radius drawn to 3 sf in km from
    ``r_least`` to ``r_most`` (a mantissa 100 to 999 times 10 to one of
    ``powers``), the speed's unit, and the period's two units: the one 2πr / v
    gives (``first``), and the one the student shows it in (``second``), which
    is ``per`` of the first.

    The params keep the source's names whatever the units: ``hours`` is the
    period in ``first``, ``years`` in ``second``."""

    name: str
    gm: sympy.Integer
    r_least: int
    r_most: int
    powers: tuple[int, ...]
    speed_unit: str
    first: str
    second: str
    per: int

    def speed(self, r_km: int) -> sympy.Rational:
        """A circular orbit's speed at radius ``r_km``, in ``speed_unit``, to
        3 sf."""
        v = sympy.sqrt(self.gm / (r_km * 1000)) * _FROM_M_PER_S[self.speed_unit]
        return sympy.Rational(rounded_text(v, ("sf", 3)))


# the source's setting: a planet about the Sun, in km, km/h, hours and years
PLANET = Orbit(
    "planet",
    GM_SUN,
    R_LEAST,
    R_MOST,
    (5, 6, 7),
    "km/h",
    "hours",
    "years",
    HOURS_PER_YEAR,
)


def orbital_speed(r_km: int) -> sympy.Rational:
    """The speed of a circular orbit of radius ``r_km`` about the Sun, in km/h,
    to 3 sf."""
    return PLANET.speed(r_km)


def answers(r: int, v: sympy.Rational, per: int = HOURS_PER_YEAR) -> dict:
    """The exact period in the first unit (``hours``) and in the second
    (``years``, ``per`` of the first), and the target printed (3 sf)."""
    hours = 2 * sympy.pi * r / v
    years = hours / per
    return {
        "hours": hours,
        "years": years,
        "years_shown": sympy.Rational(rounded_text(years, ("sf", 3))),
    }


def gen_in(orbits: Sequence[Orbit]) -> Callable[[random.Random], dict]:
    """The generator over ``orbits``: a setting, a radius in its range to 3 sf,
    the circular orbit's speed there, then the period."""

    def _gen(rng: random.Random) -> dict:
        orbit = pick(orbits, rng)
        while True:
            r = rng.randint(100, 999) * 10 ** rng.choice(orbit.powers)
            if orbit.r_least <= r <= orbit.r_most:
                break
        v = orbit.speed(r)
        return {"setting": orbit.name, "r": r, "v": v} | answers(r, v, orbit.per)

    return _gen


orbital_period_show = Problem(
    id="orbital_period_show",
    type_id="orbital_period_show",
    name="Show a planet's orbital period from its radius and speed",
    artifact_type="practice",
    problem_spec=gen_in([PLANET]),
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
