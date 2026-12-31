"""
``wave_wavelength`` (Cambridge 0625 2026 May/June P42 7(a)(ii), 2 marks): a
loudspeaker makes a sound of frequency f Hz in air where sound travels at v m/s;
asked, the wavelength and its unit.

The method: v = fλ, so λ = v / f.

**The answer** is a number with a unit picked from a list (the verifier's
``quantity``), right in any unit of length offered. The number is to 2 sf, as the
mark scheme answers, judged in the unit picked.

**Marks**, engine-graded as one step, as ``pressure_area_cm2``: both for a right
number with its unit (A2); one for the right figures with the wrong unit, no unit or
the wrong power of ten, which only the right formula gives (C1).

**The draw.** f is 100 to 2000 Hz in whole hertz, v 330 to 350 m/s in whole
metres per second (the source: 440 Hz and 340 m/s): audible notes, and the speed
of sound in air from about 0 °C to 40 °C. This is the source's setting only
(``SOUND_IN_AIR``). Nothing is rejected. The same family over other settings is
``wavelength_from_wave_speed``; this one is the paper slot's.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence

import sympy

from content.settings import Grid, Setting, pick
from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# a hertz, and a metre per second, in each unit a frequency or a speed may be in
TO_HZ = {"Hz": 1, "kHz": 10**3, "MHz": 10**6}
TO_M_PER_S = {"m/s": 1, "cm/s": sympy.Rational(1, 100)}

# the source's setting: a loudspeaker's note (Hz) in air (m/s)
SOUND_IN_AIR = Setting(
    "sound in air",
    {"f": Grid(100, 2000), "v": Grid(330, 350)},
    {"f": "Hz", "v": "m/s"},
)


# the units offered: lengths, and those of the givens and of a time
UNITS = ("m", "cm", "mm", "m/s", "Hz", "s")


def gen_in(settings: Sequence[Setting]) -> Callable[[random.Random], dict]:
    """The generator over ``settings``: a setting, its frequency and wave speed,
    each in SI, then λ = v / f."""

    def _gen(rng: random.Random) -> dict:
        setting = pick(settings, rng)
        given = setting.draw(rng)
        f_hz = given["f"] * TO_HZ[setting.units["f"]]
        v_si = given["v"] * TO_M_PER_S[setting.units["v"]]
        return {
            "setting": setting.name,
            "f": given["f"],
            "v": given["v"],
            "wavelength": sympy.Rational(v_si) / f_hz,
        }

    return _gen


wave_wavelength = Problem(
    id="wave_wavelength",
    type_id="wave_wavelength",
    name="Wavelength from the wave speed and frequency",
    artifact_type="practice",
    problem_spec=gen_in([SOUND_IN_AIR]),
    verifier_spec=[
        {
            "kind": "quantity",
            "accept": "rounds_to",
            "marks_possible": 2,
            "figures_marks": 1,
            "param_key": "wavelength",
            "unit": "m",
            "units": UNITS,
            "sf": 2,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0625 2026 May/June P42", question="7(a)(ii)", marks=2
    ),
)
