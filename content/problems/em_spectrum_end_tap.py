"""
``em_spectrum_end_tap`` (0625 2026 May/June P42 6(c)): name the region of the
electromagnetic spectrum at one end, picked from the seven regions.

The method is one recall: the order of the regions by frequency, radio waves
lowest and gamma rays highest, and since every one travels at the same speed in
a vacuum, the reverse order by wavelength (the 0625 syllabus (2026-2028) 3.3
core 1 and 2). The draw is the end asked for (the source's lowest frequency, or
the highest frequency, longest or shortest wavelength) and the order of the
seven options, shuffled so that it gives nothing away. Every draw is well posed.
One mark.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# the regions in the order of rising frequency (falling wavelength)
REGIONS = (
    "radio waves",
    "microwaves",
    "infrared",
    "visible light",
    "ultraviolet",
    "X-rays",
    "gamma rays",
)
# (key): the end as the question names it, and its region's place in REGIONS
ENDS = {
    "low_f": ("lowest frequency", 0),
    "high_f": ("highest frequency", -1),
    "long_l": ("longest wavelength", 0),
    "short_l": ("shortest wavelength", -1),
}


def _gen(rng: random.Random) -> dict:
    key = rng.choice(sorted(ENDS))
    options = list(REGIONS)
    rng.shuffle(options)
    answer = REGIONS[ENDS[key][1]]
    return {"end": key, "blanks": [{"options": options, "accepted": [answer]}]}


em_spectrum_end_tap = Problem(
    id="em_spectrum_end_tap",
    type_id="em_spectrum_end_tap",
    name="Name the electromagnetic region at one end of the spectrum",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "choices", "marks_possible": 1},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="6(c)", marks=1
    ),
)
