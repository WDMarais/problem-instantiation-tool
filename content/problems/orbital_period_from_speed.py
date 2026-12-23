"""
``orbital_period_from_speed`` (practice on Cambridge 0625 2026 May/June P42
11(b), 3 marks): a body's orbital radius r km and orbital speed v, each to 3 sf;
show that its orbital period is T (to 3 sf) in the setting's longer unit.

``orbital_period_show`` over more settings than the source's: the same
generator, card and marks, the radius, the speed's unit and the period's units
going with what orbits what. The paper slot keeps ``orbital_period_show`` (a
planet about the Sun only).

The method: T = 2πr / v in the unit that gives (hours from km and km/h, seconds
from km and km/s), then the one conversion to the unit shown: hours to years
(÷ 24 × 365), hours to days (÷ 24), or seconds to minutes (÷ 60).

**Accuracy and marks** as ``orbital_period_show``: the formula (B1) by hand; the
period in the first unit to 3 sf (B1) and in the second to 4 sf (B1), carried
forward from the student's own first value, both by 0625's rule. The carried
step names the draw's divisor (``units_per``) rather than a number, so one verifier
serves every setting.

**The draw.** A setting, uniformly, then a radius to 3 sf in its range; the
speed is the circular orbit's there, v = √(GM/r), to 3 sf. Nothing is rejected.

- planet about the Sun (the source's): 5.00 × 10⁷ to 4.50 × 10⁹ km, km/h, hours
  then years;
- moon of Jupiter: 1.28 × 10⁵ km (Metis, the innermost) to 1.88 × 10⁶ km
  (Callisto, the outermost large moon), km/h, hours then days;
- satellite of the Earth: 6.58 × 10³ km (200 km up, the lowest lasting orbit) to
  4.22 × 10⁴ km (geostationary, 42 164 km, to 3 sf), km/s, seconds then minutes;
  the radius is from the Earth's centre, and the card says so.

The GMs and radii are from NASA/JPL's planetary and satellite tables (Jupiter's
GM 126 686 531.9 km³/s², the Earth's 398 600.4418 km³/s²) and standard orbit
data (the geostationary radius).
"""

from __future__ import annotations

import random

import sympy

from content.problems.orbital_period_show import (
    PLANET,
    Orbit,
    gen_in,
    orbital_period_show,
)
from problem_instantiation_tool.schemas import Problem

JUPITER_MOON = Orbit(
    "moon of Jupiter",
    sympy.Integer(1266865319) * 10**8,  # m³/s²
    128_000,
    1_880_000,
    (3, 4),
    "km/h",
    "hours",
    "days",
    24,
)
EARTH_SATELLITE = Orbit(
    "satellite of the Earth",
    sympy.Integer(3986004418) * 10**5,  # m³/s²
    6_580,
    42_200,
    (1, 2),
    "km/s",
    "s",
    "minutes",
    60,
)
SETTINGS = (PLANET, JUPITER_MOON, EARTH_SATELLITE)

_DRAW = gen_in(SETTINGS)
_PER = {orbit.name: orbit.per for orbit in SETTINGS}


def _gen(rng: random.Random) -> dict:
    """The shared draw, plus the setting's divisor for the carried step."""
    params = _DRAW(rng)
    return params | {"units_per": _PER[params["setting"]]}


_hours, _years = orbital_period_show.verifier_spec

orbital_period_from_speed = Problem(
    id="orbital_period_from_speed",
    type_id="orbital_period_from_speed",
    name="Show an orbital period from the radius and speed, in several settings",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[_hours, _years | {"symbolic_expr": "step0_result / units_per"}],
    corpus_anchor=orbital_period_show.corpus_anchor,
)
