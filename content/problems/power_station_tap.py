"""
``power_station_tap`` (0625 2026 May/June P42 10(a)(ii)): complete how a thermal
power station turns its thermal energy into electricity, a word for each gap.

The method is the chain of the syllabus (0625 (2026-2028) 1.7.3 core 1, with its
boiler, turbine and generator): the thermal energy boils water into steam at
high pressure, and the steam turns a turbine, which drives the generator. The
source's two marks are the water-and-steam pair and the turbine; the item asks
for the steam and the turbine, with the water printed, for the same two marks.
The draw is the station (the source's nuclear reactor, or burning coal or gas)
and the order of the options. Every draw is well posed.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# (key): where the thermal energy comes from, as the sentence names it
STATIONS = {
    "nuclear": "fission in the reactor",
    "coal": "burning coal",
    "gas": "burning natural gas",
}
STEAM_OPTIONS = ("steam", "smoke", "oil", "ice")
TURBINE_OPTIONS = ("turbine", "transformer", "pump", "battery")


def _gen(rng: random.Random) -> dict:
    key = rng.choice(sorted(STATIONS))
    steam, turbine = list(STEAM_OPTIONS), list(TURBINE_OPTIONS)
    rng.shuffle(steam)
    rng.shuffle(turbine)
    return {
        "station": key,
        "blanks": [
            {"options": steam, "accepted": ["steam"]},
            {"options": turbine, "accepted": ["turbine"]},
        ],
    }


power_station_tap = Problem(
    id="power_station_tap",
    type_id="power_station_tap",
    name="Complete how a power station turns thermal energy into electricity",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "choices", "marks_possible": 2},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="10(a)(ii)", marks=2
    ),
)
