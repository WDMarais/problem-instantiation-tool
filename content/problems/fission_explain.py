"""
``fission_explain`` (0625 2026 May/June P42 10(a)(i)): describe what happens when
heavy nuclei undergo fission in a nuclear power station.

Three marks, one for each of three points (the source's three B1, each standing
alone): a neutron is absorbed by a heavy nucleus, the nucleus splits into two
smaller nuclei, and a large amount of energy is released. The points are ours,
written from the 0625 syllabus (2026-2028) 5.1.2 supplement 6 (fission as the
splitting of nuclei, with a qualitative account of mass and energy).

The draw is the fuel: the source's uranium-235, or plutonium-239, the other
fissile fuel of power reactors. Every draw is well posed.
"""

from __future__ import annotations

import random

from problem_instantiation_tool.schemas import CorpusAnchor, Problem

# (key): the fuel's nuclide, as the question names it
FUELS = {
    "uranium": "uranium-235",
    "plutonium": "plutonium-239",
}


def points_for(fuel: str) -> list[dict]:
    """The three marking points, a mark each, for nuclei of *fuel*."""
    return [
        {
            "points": [
                f"A slow-moving neutron is absorbed by a {fuel} nucleus.",
                "The nucleus becomes unstable and splits into two smaller nuclei, "
                "giving out two or three more neutrons.",
                "A large amount of energy is released, as the kinetic energy of the "
                "fragments: the products have slightly less mass than before.",
            ],
            "cap": 3,
        }
    ]


def _gen(rng: random.Random) -> dict:
    key = rng.choice(sorted(FUELS))
    return {"fuel": key, "points": points_for(FUELS[key])}


fission_explain = Problem(
    id="fission_explain",
    type_id="fission_explain",
    name="Describe nuclear fission in a power station",
    artifact_type="practice",
    problem_spec=_gen,
    verifier_spec={"kind": "points", "marks_possible": 3},
    corpus_anchor=CorpusAnchor(
        paper="0625 2026 May/June P42", question="10(a)(i)", marks=3
    ),
)
