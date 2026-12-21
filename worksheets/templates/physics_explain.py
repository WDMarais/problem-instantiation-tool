"""
Physics explain templates: items answered in words and marked against the memo's
points (``worksheets.items.Explain``), for Cambridge IGCSE Physics 0625 Paper 4.
The points are ours, written from the physics; the student ticks the ones they
made.
"""

from __future__ import annotations

from content.problems.evaporation_cooling_explain import (
    SETTINGS,
    evaporation_cooling_explain,
)
from worksheets.cards import ProblemCard
from worksheets.conventions import NSC, Conventions
from worksheets.items import Explain
from worksheets.registration import registers


@registers(evaporation_cooling_explain)
def template_evaporation_cooling_explain(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Explain, in terms of particles, why something cools as a liquid evaporates
    from it (0625 2026 May/June P42 5(a)). The memo gives the three points, a mark
    each."""
    liquid, where, thing = SETTINGS[params["setting"]]
    explain = Explain.of(params, evaporation_cooling_explain.verifier_spec, lines=4)
    return ProblemCard(
        instruction=(
            f"Some {liquid} {where} evaporates, and {thing} cools down. Explain, in "
            f"terms of particles, why the temperature of {thing} falls."
        ),
        display_math="",
        worked_steps=explain.memo_lines(),
        response=explain,
    )
