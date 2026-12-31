"""
``component_symbol_tap`` (0625 2026 May/June P42 8(b)(i)): name the component a
circuit symbol stands for, from four names.

The method is one recall: the symbol's shape names it (the 0625 syllabus
(2026-2028), its list of electrical symbols). The source asks for one component in a
circuit, and its paper slot is ``sensor_relay_tap``'s; here, for practice over every
symbol, the symbol is drawn alone and four names are offered, the others mostly
symbols that look like it (boxes on a wire, circles on a wire, diodes, cells), which
is the confusion the item is for. The source's component, the fuse, is one of the
draws. The draw is the symbol, the three other names and their order. Every draw is
well posed. One mark.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# symbols that look alike, so each other's best distractors
LOOKALIKES = (
    (
        "fixed resistor",
        "variable resistor",
        "thermistor",
        "light-dependent resistor",
        "fuse",
        "heater",
    ),
    ("lamp", "motor", "generator", "ammeter", "voltmeter"),
    ("diode", "light-emitting diode"),
    ("cell", "battery"),
    ("switch",),
)
COMPONENTS = tuple(c for group in LOOKALIKES for c in group)


def _gen(rng: random.Random) -> dict:
    component = rng.choice(COMPONENTS)
    group = next(g for g in LOOKALIKES if component in g)
    near = [c for c in group if c != component]
    others = rng.sample(near, min(3, len(near)))
    far = [c for c in COMPONENTS if c not in group]
    others += rng.sample(far, 3 - len(others))
    options = [component, *others]
    rng.shuffle(options)
    return {
        "component": component,
        "blanks": [{"options": options, "accepted": [component]}],
    }


component_symbol_tap = Problem(
    id="component_symbol_tap",
    type_id="component_symbol_tap",
    name="Name the component from its circuit symbol",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "choices", "marks_possible": 1},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="8(b)(i)", marks=1
    ),
)
