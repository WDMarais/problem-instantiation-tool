"""In-scope predicate (F1) for ``content.problems.sensor_relay_tap``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.sensor_relay_tap import SENSORS, sensor_relay_tap
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# the chain, written again here: an NTC thermistor's resistance falls as it
# warms and an LDR's as the light brightens, so the series current rises, the
# coil's field gets stronger, and it pulls the relay's switch closed
_CHAIN = ("decreases", "stronger", "switch")
_SIZES = (3, 3, 4)


@in_scope_of(sensor_relay_tap)
def sensor_relay_tap_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a sensor and relay circuit, three gaps. In scope when the
    sensor is a known one and each gap offers its distinct options, its link of
    the chain among them, and accepts only that link."""
    if instance.params.get("sensor") not in SENSORS:
        return [f"no such sensor: {instance.params.get('sensor')!r}"]
    blanks = instance.params.get("blanks") or []
    if len(blanks) != len(_CHAIN):
        return [f"{len(_CHAIN)} gaps, got {len(blanks)}"]
    problems = []
    for n, (blank, word, size) in enumerate(zip(blanks, _CHAIN, _SIZES), 1):
        options = blank["options"]
        if len(options) != size or len(set(options)) != size or word not in options:
            problems.append(f"gap {n} offers {options}")
        if blank.get("multi"):
            problems.append(f"gap {n} takes one word")
        if list(blank["accepted"]) != [word]:
            problems.append(f"gap {n} accepts {blank['accepted']}, wants {word!r}")
    return problems
