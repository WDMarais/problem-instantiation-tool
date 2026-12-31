"""
``wavelength_from_wave_speed`` (practice on Cambridge 0625 2026 May/June P42
7(a)(ii), 2 marks): a wave of frequency f travels at v, each in the setting's own
unit; asked, the wavelength, in metres.

``wave_wavelength`` over more settings than the source's: the same generator and
method, the givens' magnitudes and units going with the setting. The
paper slot keeps ``wave_wavelength`` (the source's setting only).

The method: the frequency in Hz where it is given in kHz or MHz, or the speed in
m/s where it is given in cm/s (at most one of the two in any setting), then
v = fλ, so λ = v / f.

**Accuracy and marks**: ``rounded_equality`` to 2 sf by 0625's rule, one step of 2
marks (C1 and A2), the number alone. The source asks for the unit as well, which
``wave_wavelength`` marks; here units are printed and not checked, so the other
settings ask for metres, and a right answer in centimetres or millimetres is not
marked wrong.

**The draw.** A setting, uniformly (the user, 2026-12-21), then each given from
its grid. The ranges are the situation's real ones, checked against school lab
sheets, medical-imaging and underwater-acoustics teaching pages and the FM band:

- sound in air (the source's): 100 to 2000 Hz at 330 to 350 m/s;
- ripple tank: 8 to 20 Hz (lab sheets run the dipper from about 8 to 20 Hz) at
  15 to 35 cm/s (shallow-water ripples a few millimetres to a centimetre deep);
- ultrasound in soft tissue: 2.0 to 12.0 MHz (steps of 0.5; general and cardiac
  imaging) at 1500 to 1600 m/s (steps of 10; the scanner assumes 1540);
- echo-sounder in seawater: 10 to 200 kHz at 1450 to 1540 m/s (steps of 10;
  about 1449 m/s at 0 °C, 1500 typical);
- FM radio: 87.5 to 108.0 MHz (steps of 0.1, the broadcast band) at
  3.0 × 10⁸ m/s.

Nothing is rejected.
"""

from __future__ import annotations

from content.problems.wave_wavelength import SOUND_IN_AIR, gen_in, wave_wavelength
from content.settings import Grid, Setting
from problem_instantiation_tool.schemas import Problem

RIPPLE_TANK = Setting(
    "ripple tank",
    {"f": Grid(8, 20), "v": Grid(15, 35)},
    {"f": "Hz", "v": "cm/s"},
)
ULTRASOUND = Setting(
    "ultrasound",
    {"f": Grid("2.0", "12.0", "0.5"), "v": Grid(1500, 1600, 10)},
    {"f": "MHz", "v": "m/s"},
)
ECHO_SOUNDER = Setting(
    "echo-sounder",
    {"f": Grid(10, 200), "v": Grid(1450, 1540, 10)},
    {"f": "kHz", "v": "m/s"},
)
FM_RADIO = Setting(
    "FM radio",
    {"f": Grid("87.5", "108.0", "0.1"), "v": Grid(300_000_000, 300_000_000)},
    {"f": "MHz", "v": "m/s"},
)
SETTINGS = (SOUND_IN_AIR, RIPPLE_TANK, ULTRASOUND, ECHO_SOUNDER, FM_RADIO)


wavelength_from_wave_speed = Problem(
    id="wavelength_from_wave_speed",
    type_id="wavelength_from_wave_speed",
    name="Wavelength from the wave speed and frequency, in several settings",
    artifact_type="practice",
    problem_spec=gen_in(SETTINGS),
    verifier_spec=[  # in metres, so the number alone
        {
            "kind": "rounded_equality",
            "accept": "rounds_to",
            "marks_possible": 2,
            "param_key": "wavelength",
            "sf": 2,
        },
    ],
    corpus_anchor=wave_wavelength.corpus_anchor,
)
