"""In-scope predicate (F1) for ``content.problems.power_station_tap``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.power_station_tap import STATIONS, power_station_tap
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# the chain, written again here: water boils to steam, and steam at high
# pressure turns a turbine, which turns the generator
_CHAIN = ("water", "steam", "turbine")


@in_scope_of(power_station_tap)
def power_station_tap_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: how a thermal power station works, with gaps for the water,
    the steam and the turbine. In scope when the station is a known one and each
    gap offers four distinct words, its link among them, and accepts only that
    link."""
    if instance.params.get("station") not in STATIONS:
        return [f"no such station: {instance.params.get('station')!r}"]
    blanks = instance.params.get("blanks") or []
    if len(blanks) != len(_CHAIN):
        return [f"{len(_CHAIN)} gaps, got {len(blanks)}"]
    problems = []
    for n, (blank, word) in enumerate(zip(blanks, _CHAIN), 1):
        options = blank["options"]
        if len(options) != 4 or len(set(options)) != 4 or word not in options:
            problems.append(f"gap {n} offers {options}")
        if blank.get("multi"):
            problems.append(f"gap {n} takes one word")
        if list(blank["accepted"]) != [word]:
            problems.append(f"gap {n} accepts {blank['accepted']}, wants {word!r}")
    return problems
