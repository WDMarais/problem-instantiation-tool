"""
``hubble_recession_speed`` (Cambridge 0625 2026 May/June P42 11(c)(ii), 2 marks):
a galaxy d light-years away (in standard form), and the Hubble constant
H₀ = 2.2 × 10⁻¹⁸ per second; asked, the galaxy's speed away from the Earth, in m/s.

The method: the distance in metres, d × 9.5 × 10¹⁵ m, then v = H₀d.

**The light-year.** The source expects 1 light-year = 9.5 × 10¹⁵ m from memory
(the mark scheme's substitution uses it). The card prints it, so every student
works from the same number and the answer has one value: a harmless extra.

**Accuracy.** The speed is ``rounded_equality`` to 2 sf, as the mark scheme
answers.

**Marks**, engine-graded as one step: the formula or substitution (C1) and the
answer (A2); a correct answer earns both.

**The draw.** The source's setting only (``LIGHT_YEARS``): d is 1.0 × 10⁶ to
9.9 × 10⁹ light-years to 2 sf (the source: 1.6 × 10⁸), from the nearest large
galaxies to some of the farthest seen, every speed below light's. H₀ is the
syllabus's value, 2.2 × 10⁻¹⁸ per second. Nothing is rejected. The same family
over other units is ``hubble_law_speed``; this one is the paper slot's.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence

import sympy

from content.settings import Grid, Setting, pick
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

H0 = sympy.Rational(22, 10) * sympy.Rational(1, 10**18)  # per second
H0_KM_S_PER_MPC = 70  # the astronomers' unit: km/s per megaparsec
LIGHT_YEAR = sympy.Rational(95, 10) * 10**15  # m
MEGAPARSEC = sympy.Rational(309, 100) * 10**22  # m

# a distance d = mantissa × 10^exponent, to 2 sf, in the setting's unit
# ("light-years", "m" or "Mpc": both grids carry the distance's unit)
MANTISSAS = Grid("1.0", "9.9", "0.1")


def distance_grids(unit: str, exponents: Grid) -> tuple[dict, dict]:
    """A setting's grids and units for a distance to 2 sf in ``unit``."""
    return {"mantissa": MANTISSAS, "exponent": exponents}, {
        "mantissa": unit,
        "exponent": unit,
    }


# the source's setting: a distance in light-years, H₀ per second
LIGHT_YEARS = Setting("light-years", *distance_grids("light-years", Grid(6, 9)))

# the metres in one of each distance unit
TO_METRES = {"light-years": LIGHT_YEAR, "m": 1, "Mpc": MEGAPARSEC}


def gen_in(settings: Sequence[Setting]) -> Callable[[random.Random], dict]:
    """The generator over ``settings``: a setting and its distance, then
    v = H₀d. With H₀ per second the distance goes to metres and the speed is in
    m/s; in megaparsecs, H₀ is 70 km/s per Mpc and the speed is in km/s, and
    ``metres`` is the same distance in metres (1 Mpc = 3.09 × 10²² m), kept so
    every setting has the same params; no card prints it."""

    def _gen(rng: random.Random) -> dict:
        setting = pick(settings, rng)
        given = setting.draw(rng)
        unit = setting.units["mantissa"]
        d = given["mantissa"] * 10 ** given["exponent"]
        metres = d * TO_METRES[unit]
        speed = H0_KM_S_PER_MPC * d if unit == "Mpc" else H0 * metres
        return {
            "setting": setting.name,
            "mantissa": given["mantissa"],
            "exponent": given["exponent"],
            "metres": metres,
            "speed": speed,
        }

    return _gen


hubble_recession_speed = Problem(
    id="hubble_recession_speed",
    type_id="hubble_recession_speed",
    name="A galaxy's recession speed by Hubble's law",
    artifact_type="practice",
    problem_spec=gen_in([LIGHT_YEARS]),
    verifier_spec=[
        {
            "kind": "rounded_equality",
            "accept": "rounds_to",
            "marks_possible": 2,
            "param_key": "speed",
            "sf": 2,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0625 2026 May/June P42", question="11(c)(ii)", marks=2
    ),
)
