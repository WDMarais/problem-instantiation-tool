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
from content.problems.evaporation_rate_explain import (
    SETTINGS as RATE_SETTINGS,
)
from content.problems.evaporation_rate_explain import (
    evaporation_rate_explain,
)
from content.problems.fission_explain import FUELS, fission_explain
from content.problems.gas_pressure_explain import SETTINGS as GAS_SETTINGS
from content.problems.gas_pressure_explain import gas_pressure_explain
from content.problems.impact_time_explain import SETTINGS as IMPACT_SETTINGS
from content.problems.impact_time_explain import impact_time_explain
from content.problems.impulse_define_explain import impulse_define_explain
from content.problems.light_year_define_explain import light_year_define_explain
from content.problems.nuclear_compare_explain import RIVALS, nuclear_compare_explain
from content.problems.principal_focus_explain import principal_focus_explain
from content.problems.water_heater_explain import HEATERS, water_heater_explain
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


@registers(evaporation_rate_explain)
def template_evaporation_rate_explain(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """State two changes that would make something wet dry faster (0625 2026
    May/June P42 5(b)). The memo gives four points, any two for the two marks."""
    thing, where, _ = RATE_SETTINGS[params["setting"]]
    explain = Explain.of(params, evaporation_rate_explain.verifier_spec, lines=2)
    return ProblemCard(
        instruction=(
            f"{thing[0].upper()}{thing[1:]} {where} is drying as its water "
            "evaporates. State two changes that would make it dry faster."
        ),
        display_math="",
        worked_steps=explain.memo_lines(),
        response=explain,
    )


@registers(principal_focus_explain)
def template_principal_focus_explain(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Define the principal focus of a converging lens (0625 2026 May/June P42
    6(a)). The memo gives two points, a mark each; which rays counts only with
    their meeting at a point."""
    explain = Explain.of(params, principal_focus_explain.verifier_spec, lines=2)
    return ProblemCard(
        instruction=f"Define the principal focus of a {params['lens']} lens.",
        display_math="",
        worked_steps=explain.memo_lines(),
        response=explain,
    )


@registers(impact_time_explain)
def template_impact_time_explain(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Explain, in terms of force, momentum and time, how something that slows a
    stop lowers the force (0625 2026 May/June P42 4(b)(ii)). The memo gives three
    points, a mark each; the smaller force counts only with the same change of
    momentum."""
    what, cushion, _, on = IMPACT_SETTINGS[params["setting"]]
    explain = Explain.of(params, impact_time_explain.verifier_spec, lines=4)
    return ProblemCard(
        instruction=(
            f"{what}. Explain, in terms of force, momentum and time, how {cushion} "
            f"reduces the force {on}."
        ),
        display_math="",
        worked_steps=explain.memo_lines(),
        response=explain,
    )


@registers(impulse_define_explain)
def template_impulse_define_explain(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Define impulse in words (0625 2026 May/June P42 4(a)). The memo gives the
    two ways to say it, either for the mark."""
    explain = Explain.of(params, impulse_define_explain.verifier_spec, lines=2)
    return ProblemCard(
        instruction="Define impulse, in words.",
        display_math="",
        worked_steps=explain.memo_lines(),
        response=explain,
    )


@registers(gas_pressure_explain)
def template_gas_pressure_explain(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Explain, in terms of particles, how a sealed gas exerts a pressure (0625
    2026 May/June P42 2(b)(i)). The memo gives any two of three points, and the
    force at the walls for the third mark."""
    gas, holder, the_holder, _ = GAS_SETTINGS[params["setting"]]
    explain = Explain.of(params, gas_pressure_explain.verifier_spec, lines=4)
    return ProblemCard(
        instruction=(
            f"{holder[0].upper()}{holder[1:]} is filled with {gas} and sealed. "
            f"Explain, in terms of particles, how the {gas} exerts a pressure on "
            f"{the_holder}."
        ),
        display_math="",
        worked_steps=explain.memo_lines(),
        response=explain,
    )


@registers(water_heater_explain)
def template_water_heater_explain(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Suggest one reason why a water heater at the same power now gives hotter
    (or cooler) water (0625 2026 May/June P42 3(b)). The memo gives two reasons,
    either one for the mark."""
    heater, the_heater = HEATERS[params["heater"]]
    explain = Explain.of(params, water_heater_explain.verifier_spec, lines=2)
    return ProblemCard(
        instruction=(
            f"The heater in {heater} works at a fixed power. At another time, the "
            f"water leaves {the_heater} {params['direction']} than before. Suggest "
            "one reason why."
        ),
        display_math="",
        worked_steps=explain.memo_lines(),
        response=explain,
    )


@registers(light_year_define_explain)
def template_light_year_define_explain(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Define a light-year in words (0625 2026 May/June P42 11(c)(i)). The memo
    gives the one point for the mark."""
    explain = Explain.of(params, light_year_define_explain.verifier_spec, lines=2)
    return ProblemCard(
        instruction="Define a light-year, in words.",
        display_math="",
        worked_steps=explain.memo_lines(),
        response=explain,
    )


@registers(fission_explain)
def template_fission_explain(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """Describe what happens when heavy nuclei undergo fission in a power station
    (0625 2026 May/June P42 10(a)(i)). The memo gives three points, a mark each."""
    explain = Explain.of(params, fission_explain.verifier_spec, lines=4)
    return ProblemCard(
        instruction=(
            f"In a nuclear power station, nuclei of {FUELS[params['fuel']]} undergo "
            "fission. Describe what happens in this process."
        ),
        display_math="",
        worked_steps=explain.memo_lines(),
        response=explain,
    )


@registers(nuclear_compare_explain)
def template_nuclear_compare_explain(
    params: dict, detail: str = "full", *, conv: Conventions = NSC
) -> ProblemCard:
    """One advantage and one disadvantage of nuclear power compared with another
    resource (0625 2026 May/June P42 10(a)(iii)). The memo gives the advantages
    and the disadvantages, any one of each for its mark."""
    rival, _, _ = RIVALS[params["rival"]]
    explain = Explain.of(params, nuclear_compare_explain.verifier_spec, lines=4)
    return ProblemCard(
        instruction=(
            f"Electricity can be generated in a nuclear power station or by {rival}. "
            "Give one advantage and one disadvantage of generating it from nuclear "
            f"fuel, compared with {rival}."
        ),
        display_math="",
        worked_steps=explain.memo_lines(),
        response=explain,
    )
