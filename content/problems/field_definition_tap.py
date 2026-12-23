"""
``field_definition_tap`` (0625 2026 May/June P42 8(a)(i)): complete the
definition of a field, what experiences it and what it experiences.

The method is one recall: an electric field is a region in which an electric
charge experiences a force (the 0625 syllabus (2026-2028) 4.2.1 supplement 8),
and a magnetic field one in which a magnetic pole does (4.1 core 5). The draw is
the field, the source's electric field or the magnetic one, and the order of
the options. The distractors for what feels the field are things that feel
neither (a neutron, a piece of copper) or feel a different field (a mass, and a
magnetic pole in an electric field). A charge is not offered for the magnetic
field, since a moving charge does feel one. Every draw is well posed. A mark a
gap, as in the source.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

FORCE_OPTIONS = ("force", "current", "resistance", "voltage")
# (key): the field's name, what experiences the force, and the options for it
FIELDS = {
    "electric": (
        "An electric",
        "charge",
        ("charge", "mass", "neutron", "magnetic pole"),
    ),
    "magnetic": (
        "A magnetic",
        "magnetic pole",
        ("magnetic pole", "mass", "neutron", "piece of copper"),
    ),
}


def _gen(rng: random.Random) -> dict:
    key = rng.choice(sorted(FIELDS))
    _, feels, options = FIELDS[key]
    what, force = list(options), list(FORCE_OPTIONS)
    rng.shuffle(what)
    rng.shuffle(force)
    return {
        "field": key,
        "blanks": [
            {"options": what, "accepted": [feels]},
            {"options": force, "accepted": ["force"]},
        ],
    }


field_definition_tap = Problem(
    id="field_definition_tap",
    type_id="field_definition_tap",
    name="Complete the definition of an electric or magnetic field",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "choices", "marks_possible": 2},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="8(a)(i)", marks=2
    ),
)
