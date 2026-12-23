"""
Physics recall templates: items answered by tapping (``worksheets.items.Taps``),
a pick from a list, a match, or a word from a small closed set, for Cambridge
IGCSE Physics 0625 Paper 4.
"""

from __future__ import annotations

from content.problems.background_radiation_tap import (
    SENTENCES as BACKGROUND_SENTENCES,
)
from content.problems.background_radiation_tap import background_radiation_tap
from content.problems.background_source_tap import background_source_tap
from content.problems.em_spectrum_end_tap import ENDS, em_spectrum_end_tap
from content.problems.orbit_force_tap import ORBITS, orbit_force_tap
from content.problems.sound_frequency_tap import SENTENCES as SOUND_SENTENCES
from content.problems.sound_frequency_tap import sound_frequency_tap
from content.problems.space_timescale_match import EVENTS, space_timescale_match
from content.problems.sun_source_tap import ASKS, sun_source_tap
from content.problems.vector_definition_tap import SENTENCES as VECTOR_SENTENCES
from content.problems.vector_definition_tap import vector_definition_tap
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


def _complete(problem, params: dict, sentences: dict) -> ProblemCard:
    """A one-gap sentence to complete: the words before the gap and after it are
    ``sentences[params["sentence"]]``'s first two."""
    lead, tail = sentences[params["sentence"]][:2]
    taps = Taps.of(params, problem.verifier_spec, leads=[lead], tails=[tail])
    return ProblemCard(
        instruction="Complete the sentence.",
        display_math="",
        worked_steps=taps.memo_lines(),
        response=taps,
    )


@registers(vector_definition_tap)
def template_vector_definition_tap(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Complete what a vector has, or a scalar lacks (0625 2026 May/June P42
    1(b)(i)). The memo gives the word."""
    return _complete(vector_definition_tap, params, VECTOR_SENTENCES)


@registers(em_spectrum_end_tap)
def template_em_spectrum_end_tap(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Name the region at one end of the electromagnetic spectrum (0625 2026
    May/June P42 6(c)). The memo gives the region."""
    taps = Taps.of(params, em_spectrum_end_tap.verifier_spec, leads=[""])
    return ProblemCard(
        instruction=(
            "Which region of the electromagnetic spectrum has the "
            f"{ENDS[params['end']][0]}?"
        ),
        display_math="",
        worked_steps=taps.memo_lines(),
        response=taps,
    )


@registers(sound_frequency_tap)
def template_sound_frequency_tap(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Complete a sentence on the frequencies of hearing or ultrasound (0625 2026
    May/June P42 7(b)). The memo gives the frequency."""
    return _complete(sound_frequency_tap, params, SOUND_SENTENCES)


@registers(background_radiation_tap)
def template_background_radiation_tap(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Complete the name of the radiation always around us (0625 2026 May/June
    P42 9(b)). The memo gives the word."""
    return _complete(background_radiation_tap, params, BACKGROUND_SENTENCES)


def _pick_one(problem, params: dict, question: str) -> ProblemCard:
    """A question with one list of options to pick one from."""
    taps = Taps.of(params, problem.verifier_spec, leads=[""])
    return ProblemCard(
        instruction=question,
        display_math="",
        worked_steps=taps.memo_lines(),
        response=taps,
    )


@registers(background_source_tap)
def template_background_source_tap(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Pick the significant source of background radiation from four (0625 2026
    May/June P42 9(c)). The memo gives the source."""
    return _pick_one(
        background_source_tap,
        params,
        "Which one of these is a significant source of background radiation?",
    )


@registers(sun_source_tap)
def template_sun_source_tap(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Pick the energy resource that does, or does not, have the Sun as its main
    source (0625 2026 May/June P42 10(b)). The memo gives the resource."""
    return _pick_one(
        sun_source_tap,
        params,
        f"Which one of these energy resources {ASKS[params['ask']]}?",
    )


@registers(orbit_force_tap)
def template_orbit_force_tap(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Pick the direction of the force on something in a circular orbit (0625
    2026 May/June P42 2(a)(i)). The memo gives the direction."""
    body, centre = ORBITS[params["orbit"]]
    return _pick_one(
        orbit_force_tap,
        params,
        f"{body} moves in a circular orbit around {centre}. In which direction is "
        "the resultant force on it?",
    )
