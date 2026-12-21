"""
Physics recall templates: items answered by tapping (``worksheets.items.Taps``),
a pick from a list, a match, or a word from a small closed set, for Cambridge
IGCSE Physics 0625 Paper 4.
"""

from __future__ import annotations

from content.problems.space_timescale_match import EVENTS, space_timescale_match
from content.problems.vector_quantity_pick import vector_quantity_pick
from worksheets.cards import ProblemCard
from worksheets.conventions import NSC, Conventions
from worksheets.items import Taps
from worksheets.registration import registers


@registers(vector_quantity_pick)
def template_vector_quantity_pick(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Pick every vector in a list of six quantities (0625 2026 May/June P42
    1(b)(ii)). The memo names the three and how the marks go."""
    taps = Taps.of(params, vector_quantity_pick.verifier_spec, leads=[""])
    return ProblemCard(
        instruction="Which of these quantities are vectors? Pick every one.",
        display_math="",
        worked_steps=taps.memo_lines(),
        response=taps,
    )


@registers(space_timescale_match)
def template_space_timescale_match(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Match three events to their times, a fourth given (0625 2026 May/June P42
    11(a)). The memo gives each time and how the marks go."""
    words, time = EVENTS[params["given"]]
    taps = Taps.of(
        params,
        space_timescale_match.verifier_spec,
        leads=[f"The time for {EVENTS[k][0]} is about" for k in params["rows"]],
        tails=["."] * len(params["rows"]),
    )
    return ProblemCard(
        instruction=(
            "Match each event to the time it takes. One is done for you: the time "
            f"for {words} is about {time}."
        ),
        display_math="",
        worked_steps=taps.memo_lines(),
        response=taps,
    )
