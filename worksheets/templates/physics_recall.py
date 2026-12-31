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
from content.problems.component_symbol_tap import component_symbol_tap
from content.problems.em_spectrum_end_tap import ENDS, em_spectrum_end_tap
from content.problems.field_definition_tap import FIELDS, field_definition_tap
from content.problems.isotope_nuclei_tap import ROWS as ISOTOPE_ROWS
from content.problems.isotope_nuclei_tap import isotope_nuclei_tap
from content.problems.loudspeaker_tap import ROWS as LOUDSPEAKER_ROWS
from content.problems.loudspeaker_tap import loudspeaker_tap
from content.problems.orbit_force_tap import ORBITS, orbit_force_tap
from content.problems.power_station_tap import STATIONS, power_station_tap
from content.problems.sensor_relay_tap import SENSORS, sensor_relay_tap
from content.problems.sound_frequency_tap import SENTENCES as SOUND_SENTENCES
from content.problems.sound_frequency_tap import sound_frequency_tap
from content.problems.space_timescale_match import EVENTS, space_timescale_match
from content.problems.speed_time_motion_tap import LETTERS, speed_time_motion_tap
from content.problems.sun_source_tap import ASKS, sun_source_tap
from content.problems.vector_definition_tap import SENTENCES as VECTOR_SENTENCES
from content.problems.vector_definition_tap import vector_definition_tap
from content.problems.vector_quantity_pick import vector_quantity_pick
from render.cartesian import CartesianScene, Polyline, render_scene
from render.cartesian import Point as ScenePoint
from render.circuit import sensor_relay_svg
from render.circuit_symbols import symbol_svg
from worksheets.cards import ProblemCard
from worksheets.conventions import NSC, Conventions
from worksheets.items import Taps
from worksheets.registration import registers
from worksheets.templates._compound import PartSpec, PartText, compose_parts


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


def _gaps(
    problem, params: dict, instruction: str, leads: list[str], tails: list[str]
) -> ProblemCard:
    """Sentences to complete, a gap each: the words before each gap and after."""
    taps = Taps.of(params, problem.verifier_spec, leads=leads, tails=tails)
    return ProblemCard(
        instruction=instruction,
        display_math="",
        worked_steps=taps.memo_lines(),
        response=taps,
    )


@registers(isotope_nuclei_tap)
def template_isotope_nuclei_tap(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Complete what the nuclei of two isotopes share and what differs (0625 2026
    May/June P42 9(a)(i)). The memo gives both particles; one mark for both."""
    rows = ISOTOPE_ROWS[params["order"]]
    return _gaps(
        isotope_nuclei_tap,
        params,
        "Complete the sentences.",
        [lead for lead, _, _ in rows],
        [tail for _, tail, _ in rows],
    )


@registers(field_definition_tap)
def template_field_definition_tap(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Complete the definition of an electric or magnetic field (0625 2026
    May/June P42 8(a)(i)). The memo gives the two words, a mark each."""
    name = FIELDS[params["field"]][0]
    return _gaps(
        field_definition_tap,
        params,
        "Complete the definition.",
        [f"{name} field is a region in which a", "… experiences a"],
        ["…", "."],
    )


@registers(loudspeaker_tap)
def template_loudspeaker_tap(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Complete how a loudspeaker makes sound (0625 2026 May/June P42 7(a)(i)).
    The memo gives the three words, a mark each."""
    return _gaps(
        loudspeaker_tap,
        params,
        "A loudspeaker has a coil fixed to a paper cone, near a permanent magnet. "
        "Complete the sentences to explain how it makes a sound.",
        [lead for lead, _, _, _ in LOUDSPEAKER_ROWS],
        [tail for _, tail, _, _ in LOUDSPEAKER_ROWS],
    )


@registers(power_station_tap)
def template_power_station_tap(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Complete how a thermal power station makes electricity (0625 2026
    May/June P42 10(a)(ii)). The memo gives the three words; water and
    steam share a mark."""
    source = STATIONS[params["station"]]
    return _gaps(
        power_station_tap,
        params,
        "Complete the sentences about a power station.",
        [
            f"The thermal energy from {source} heats up",
            "which becomes",
            "This turns a",
        ],
        [",", "at high pressure.", ", which drives the generator."],
    )


def _relay_component(p: dict) -> PartText:
    taps = Taps.of(p, sensor_relay_tap.verifier_spec, leads=[""], part="component")
    return PartText("Name component X.", taps.memo_lines(), response=taps)


def _relay_why(p: dict) -> PartText:
    short, _, change, _ = SENSORS[p["sensor"]]
    taps = Taps.of(
        p,
        sensor_relay_tap.verifier_spec,
        leads=[
            f"When {change}, the",
            f"of the {short}",
            "This makes the p.d. across the",
            "The magnetic field of the coil",
            "The coil attracts the",
        ],
        tails=["", ".", "increase.", ".", ", and this turns the lamp on."],
        part="why",
    )
    return PartText(
        f"The lamp comes on when {change}. Complete the sentences to explain why, "
        "using resistance and potential difference (p.d.).",
        taps.memo_lines(),
        response=taps,
    )


SENSOR_RELAY_PARTS = (
    PartSpec("component", _relay_component, 1),
    PartSpec("why", _relay_why, 3),
)


@registers(sensor_relay_tap)
def template_sensor_relay_tap(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Compound card on one drawn circuit (0625 2026 May/June P42 8(b)(i) and
    (ii)): name a component from its symbol, then complete why a sensor and a relay
    switch a lamp on. The memo gives the name, then a line for each mark."""
    _, first, _, symbol = SENSORS[params["sensor"]]
    return ProblemCard(
        instruction=(
            f"The circuit has {first}, a component X and a relay. The relay's coil "
            "is in one circuit and its switch is in another, with a lamp."
        ),
        display_math="",
        worked_steps=[],
        graph_svg=sensor_relay_svg(symbol, params["x"]),
        subparts=compose_parts(SENSOR_RELAY_PARTS, sensor_relay_tap, params, detail),
    )


_SAMPLES = 24  # points drawn along each section


def _section_speed(seg: dict, s: float) -> float:
    """The speed a fraction *s* of the way through a section: straight, or a
    parabola whose slope grows (steepening) or shrinks (flattening)."""
    dv = seg["v1"] - seg["v0"]
    ease = {"straight": s, "steepening": s * s, "flattening": 1 - (1 - s) ** 2}
    return seg["v0"] + dv * ease[seg["shape"]]


def speed_time_points(segments: list[dict]) -> tuple[tuple[float, float], ...]:
    """The journey's graph as drawn: each section sampled from its start to its
    end, joined."""
    points = [(0.0, float(segments[0]["v0"]))]
    for seg in segments:
        span = seg["t1"] - seg["t0"]
        for k in range(1, _SAMPLES + 1):
            s = k / _SAMPLES
            points.append((seg["t0"] + span * s, _section_speed(seg, s)))
    return tuple(points)


def speed_time_motion_svg(segments: list[dict]) -> str:
    """The speed-time graph, its section ends lettered A to E."""
    ends = [(segments[0]["t0"], segments[0]["v0"])] + [
        (s["t1"], s["v1"]) for s in segments
    ]
    top = max(v for _, v in ends)
    return render_scene(
        CartesianScene(
            x_min=0,
            x_max=ends[-1][0] * 1.15,
            y_min=0,
            y_max=max(top, 4) * 1.25,
            items=(
                Polyline(speed_time_points(segments)),
                *(ScenePoint(t, v, label=c) for (t, v), c in zip(ends, LETTERS)),
            ),
            x_ticks=tuple(t for t, _ in ends),
            y_ticks=tuple(sorted({0, *(v for _, v in ends)})),
            x_label="time (s)",
            y_label="speed (m/s)",
        ),
        width=400,
        height=250,
    )


@registers(speed_time_motion_tap)
def template_speed_time_motion_tap(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Pick the motion three sections of a speed-time graph show (0625 2026
    May/June P42 1(a)(i)). The memo names each motion, a mark each."""
    taps = Taps.of(
        params,
        speed_time_motion_tap.verifier_spec,
        leads=[f"{LETTERS[i]} to {LETTERS[i + 1]}:" for i in params["asked"]],
    )
    return ProblemCard(
        instruction=(
            f"The graph shows how the speed of a {params['vehicle']} changes during "
            "part of a journey. Describe its motion between each pair of points."
        ),
        display_math="",
        worked_steps=taps.memo_lines(),
        graph_svg=speed_time_motion_svg(params["segments"]),
        response=taps,
    )


@registers(component_symbol_tap)
def template_component_symbol_tap(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Name the component a circuit symbol stands for, from four: 0625
    2026 May/June P42 8(b)(i)'s recall over every symbol. The memo names it."""
    taps = Taps.of(params, component_symbol_tap.verifier_spec, leads=[""])
    return ProblemCard(
        instruction="Which component does this circuit symbol stand for?",
        display_math="",
        worked_steps=taps.memo_lines(),
        graph_svg=symbol_svg(params["component"]),
        response=taps,
    )
