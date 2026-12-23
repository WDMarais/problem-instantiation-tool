"""In-scope predicate (F1) for ``content.problems.flow_heating``.

The registry is ``content/scope/__init__.py``."""

from __future__ import annotations

from fractions import Fraction

from content.problems.flow_heating import flow_heating
from content.scope import in_scope_of
from problem_instantiation_tool.schemas import ProblemInstance

# each heater's flow rate (m³/min), time (min) and temperatures in and out (°C),
# each as (least, most, step); written apart from the generator's grids
_RANGES = {
    "shower": {
        "rate": ("0.0020", "0.0099", "0.0001"),
        "minutes": (2, 9, 1),
        "t_in": (5, 25, 1),
        "t_out": (30, 50, 1),
    },
    "tap heater": {
        "rate": ("0.0020", "0.0040", "0.0001"),
        "minutes": (1, 5, 1),
        "t_in": (10, 20, 1),
        "t_out": (35, 45, 1),
    },
    "combi boiler": {
        "rate": ("0.009", "0.013", "0.001"),
        "minutes": (2, 9, 1),
        "t_in": (5, 15, 1),
        "t_out": (40, 50, 1),
    },
    "pool heater": {
        "rate": ("0.12", "0.30", "0.01"),
        "minutes": (10, 60, 5),
        "t_in": (24, 27, 1),
        "t_out": (28, 30, 1),
    },
}


def _on(x, least, most, step) -> bool:
    x = Fraction(str(x))
    least, most, step = Fraction(least), Fraction(most), Fraction(step)
    return least <= x <= most and ((x - least) / step).denominator == 1


@in_scope_of(flow_heating)
def flow_heating_in_scope(instance: ProblemInstance) -> list[str]:
    """Presented: a heater, the water's flow rate through it (m³/min, 2 sf), a
    time in minutes and the water's temperatures in and out. The tutee shows the
    mass, then finds the energy and the power. In scope when the heater is one of
    the four and each given is on its range (a shower: 0.0020 to 0.0099 m³/min, 2
    to 9 minutes, in at 5 to 25 °C, out at 30 to 50 °C; and so on), so the water
    is heated — checked independently of the generator."""
    p = instance.params
    if p["setting"] not in _RANGES:
        return [f"setting {p['setting']!r} is not one of {sorted(_RANGES)}"]
    reasons = [
        f"{p['setting']}: {key} {p[key]} is not on {span}"
        for key, span in _RANGES[p["setting"]].items()
        if not _on(p[key], *span)
    ]
    if p["t_out"] <= p["t_in"]:
        reasons.append(f"the water is not heated: {p['t_in']} °C to {p['t_out']} °C")
    return reasons
