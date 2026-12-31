"""
``sensor_relay_tap`` (0625 2026 May/June P42 8(b)(i) and (ii)): one circuit, drawn: a
sensor, a component X and a relay's coil in series with a supply, and the relay's
switch in a lamp's own circuit. Name X from its symbol, then complete why the lamp
comes on.

The method is a recall, then the chain the source marks (the 0625 syllabus
(2026-2028) 4.3.1 core 1, with thermistors (NTC) and LDRs, 4.3.3 on a potential
divider, and 4.5.3 core 3 on relays): the sensor's resistance decreases, so the coil
gets a larger share of the p.d. and its magnetic field gets stronger, and the coil
pulls the switch closed. The marks are the source's: one for X, one for the
resistance and its change together, one for the coil and its field together, one for
the switch.

The draw is the sensor, the source's thermistor as the temperature rises or an LDR as
the light gets brighter; X, the source's fuse or a fixed or variable resistor, each
of which leaves the chain as it is; and the options and their order. X's other names
are the components drawn as a box too, less the sensor, which the card names. Every
draw is well posed.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# (key): the sensor's short name, its first mention, the change it senses, and the
# name of its symbol
SENSORS = {
    "thermistor": (
        "thermistor",
        "a thermistor",
        "the temperature rises",
        "thermistor",
    ),
    "ldr": (
        "LDR",
        "an LDR (light-dependent resistor)",
        "the light gets brighter",
        "light-dependent resistor",
    ),
}
COMPONENTS_X = ("fuse", "fixed resistor", "variable resistor")
# every component whose symbol is a box on a wire, so each other's distractors
BOXES = (
    "fixed resistor",
    "variable resistor",
    "thermistor",
    "light-dependent resistor",
    "fuse",
    "heater",
)


def _why(sensor: str) -> tuple[tuple[tuple[str, ...], str], ...]:
    """The five gaps: each one's options and its answer."""
    return (
        (("resistance", "charge", "e.m.f."), "resistance"),
        (("decreases", "increases", "stays the same"), "decreases"),
        (("relay coil", sensor, "supply"), "relay coil"),
        (("gets stronger", "gets weaker", "stays the same"), "gets stronger"),
        (("switch", "lamp", "supply", sensor), "switch"),
    )


def _blank(rng: random.Random, options, answer: str) -> dict:
    shown = list(options)
    rng.shuffle(shown)
    return {"options": shown, "accepted": [answer]}


def _gen(rng: random.Random) -> dict:
    key = rng.choice(sorted(SENSORS))
    short, _, _, symbol = SENSORS[key]
    x = rng.choice(COMPONENTS_X)
    others = rng.sample([b for b in BOXES if b not in (x, symbol)], 3)
    return {
        "sensor": key,
        "x": x,
        "component": [_blank(rng, [x, *others], x)],
        "why": [_blank(rng, options, answer) for options, answer in _why(short)],
    }


sensor_relay_tap = Problem(
    id="sensor_relay_tap",
    type_id="sensor_relay_tap",
    name="A sensor, a relay and a lamp: name a component, say why the lamp comes on",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec=[
        {
            "kind": "choices",
            "param_key": "component",
            "marks_possible": 1,
            "part": "component",
        },
        {
            "kind": "choices",
            "param_key": "why",
            "marks_possible": 3,
            "groups": [[0, 1], [2, 3], [4]],
            "part": "why",
        },
    ],
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="8(b)(i)-(ii)", marks=4
    ),
)
