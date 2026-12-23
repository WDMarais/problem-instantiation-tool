"""
``wave_wavelength`` (Cambridge 0625 2026 May/June P42 7(a)(ii), 2 marks): a
loudspeaker makes a sound of frequency f Hz in air where sound travels at v m/s;
asked, the wavelength, with its unit.

The method: v = fλ, so λ = v / f.

**Accuracy.** The wavelength is ``rounded_equality`` to 2 sf, as the mark scheme
answers. Its unit (m) is printed in the memo, not checked.

**Marks**, engine-graded as one step: the formula or substitution (C1) and the
answer (A2); a correct answer earns both.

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
            "kind": "rounded_equality",
            "accept": "rounds_to",
            "marks_possible": 2,
            "param_key": "wavelength",
            "sf": 2,
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="Cambridge 0625 2026 May/June P42", question="7(a)(ii)", marks=2
    ),
)
