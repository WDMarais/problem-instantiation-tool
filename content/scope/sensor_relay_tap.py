"""In-scope predicate (F1) for ``content.problems.sensor_relay_tap``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from content.problems.sensor_relay_tap import sensor_relay_tap
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance
from render.circuit_symbols import DRAW

# the chain, written again here: an NTC thermistor's resistance falls as it warms
# and an LDR's as the light brightens, so the coil in series with it takes more of
# the p.d., its field gets stronger, and it pulls the relay's switch closed
_CHAIN = ("resistance", "decreases", "relay coil", "gets stronger", "switch")
_SIZES = (3, 3, 3, 3, 4)
# what X may be: in series with the coil, each of these passes a current whatever
# its setting, so the lamp still comes on (an open switch or a diode the wrong way
# round would not)
_SERIES_X = {"fuse", "fixed resistor", "variable resistor"}
_SYMBOL_OF = {"thermistor": "thermistor", "ldr": "light-dependent resistor"}


def _gap(where: str, blank: dict, word: str, size: int) -> list[str]:
    options = list(blank["options"])
    problems = []
    if len(options) != size or len(set(options)) != size or word not in options:
        problems.append(f"{where} offers {options}")
    if blank.get("multi"):
        problems.append(f"{where} takes one pick")
    if list(blank["accepted"]) != [word]:
        problems.append(f"{where} accepts {blank['accepted']}, wants {word!r}")
    return problems


@in_scope_of(sensor_relay_tap)
def sensor_relay_tap_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: the circuit, with X to name from four names and five gaps to fill.
    In scope when the sensor is a known one, X is a component that leaves the lamp
    able to come on, X's names all have symbols and none is the sensor's (named on
    the card), and each gap offers its link of the chain and accepts only that."""
    params = instance.params
    sensor, x = params.get("sensor"), params.get("x")
    if sensor not in _SYMBOL_OF:
        return [f"no such sensor: {sensor!r}"]
    if x not in _SERIES_X:
        return [f"X can't be {x!r}"]
    name, why = params.get("component") or [], params.get("why") or []
    if len(name) != 1 or len(why) != len(_CHAIN):
        return [f"one name and {len(_CHAIN)} gaps, got {len(name)} and {len(why)}"]
    problems = _gap("X", name[0], x, 4)
    strays = [o for o in name[0]["options"] if o not in DRAW or o == _SYMBOL_OF[sensor]]
    if strays:
        problems.append(f"X offers {strays}")
    for n, (blank, word, size) in enumerate(zip(why, _CHAIN, _SIZES), 1):
        problems += _gap(f"gap {n}", blank, word, size)
    return problems
