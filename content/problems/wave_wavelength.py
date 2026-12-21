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
of sound in air from about 0 °C to 40 °C. Nothing is rejected.
"""

from __future__ import annotations

import random

import sympy

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

FREQUENCIES = range(100, 2001)
SPEEDS = range(330, 351)


def _gen(rng: random.Random) -> dict:
    f, v = rng.choice(FREQUENCIES), rng.choice(SPEEDS)
    return {"f": f, "v": v, "wavelength": sympy.Rational(v, f)}


wave_wavelength = Problem(
    id="wave_wavelength",
    type_id="wave_wavelength",
    name="Wavelength from the wave speed and frequency",
    artifact_type="practice",
    problem_spec=_gen,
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
