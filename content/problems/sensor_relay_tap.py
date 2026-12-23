"""
``sensor_relay_tap`` (0625 2026 May/June P42 8(b)(ii)): a sensor and a relay
coil are in series with a battery, and the relay's switch is in a lamp's
circuit; complete why the lamp comes on, a word for each gap.

The method is the chain the source marks (the 0625 syllabus (2026-2028) 4.3.1
core 1, with thermistors (NTC) and LDRs, and 4.5.3 core 3 on relays): the
sensor's resistance decreases, so the current through the coil, and so its
magnetic field, gets stronger, and the coil pulls the switch closed. A mark a
gap, as in the source. The draw is the sensor, the source's thermistor as the
temperature rises or an LDR as the light gets brighter, and the order of the
options. Every draw is well posed.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# (key): the sensor's short name, its first mention, and the change it senses
SENSORS = {
    "thermistor": ("thermistor", "A thermistor", "the temperature rises"),
    "ldr": ("LDR", "An LDR (light-dependent resistor)", "the light gets brighter"),
}
CHANGE_OPTIONS = ("decreases", "increases", "stays the same")
FIELD_OPTIONS = ("stronger", "weaker", "the same")
PULL_OPTIONS = ("switch", "lamp", "battery", "sensor")
ANSWERS = ("decreases", "stronger", "switch")


def _gen(rng: random.Random) -> dict:
    key = rng.choice(sorted(SENSORS))
    blanks = []
    for options, answer in zip((CHANGE_OPTIONS, FIELD_OPTIONS, PULL_OPTIONS), ANSWERS):
        shown = list(options)
        rng.shuffle(shown)
        blanks.append({"options": shown, "accepted": [answer]})
    return {"sensor": key, "blanks": blanks}


sensor_relay_tap = Problem(
    id="sensor_relay_tap",
    type_id="sensor_relay_tap",
    name="Complete why a sensor and a relay switch a lamp on",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "choices", "marks_possible": 3},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="8(b)(ii)", marks=3
    ),
)
