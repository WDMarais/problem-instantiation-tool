"""Units, for an answer that is a number with a unit (the verifier's ``quantity``
kind): the units a question may offer, each defined here as a ``sympy.physics.units``
expression, and what one is worth in another.

The student picks a unit from a list, so nothing is parsed from text: a unit is one
of ``UNITS``'s names. A prefixed unit is its factor written out (kPa is 1000 Pa).
Two units measure the same thing when they come to the same SI base units; then one
is a plain number of the other, exactly.
"""

from __future__ import annotations

from functools import lru_cache

import sympy
from sympy.physics import units as si

from .exceptions import ProblemEngineError

UNITS: dict[str, sympy.Expr] = {
    "Pa": si.pascal,
    "kPa": 1000 * si.pascal,
    "N/m²": si.newton / si.meter**2,
    "N/cm²": si.newton / si.centimeter**2,
    "N": si.newton,
    "N/cm": si.newton / si.centimeter,
    "m": si.meter,
    "cm": si.centimeter,
    "mm": si.millimeter,
    "m/s": si.meter / si.second,
    "Hz": 1 / si.second,
    "s": si.second,
}
_BASE = (si.kilogram, si.meter, si.second)


class UnknownUnitError(ProblemEngineError):
    """A unit that is not one of ``UNITS``: an authoring bug in a step's spec."""

    def __init__(self, name: object) -> None:
        super().__init__(f"no unit {name!r}; one of {list(UNITS)}")
        self.name = name


class QuantitySpecError(ProblemEngineError):
    """A ``quantity`` step's spec doesn't hold together: its own unit is not
    offered, its answer is not positive, or its part marks reach the full marks."""


@lru_cache(maxsize=None)
def _in_base(name: str) -> tuple[sympy.Rational, sympy.Expr]:
    """The unit as (a number, SI base units)."""
    if name not in UNITS:
        raise UnknownUnitError(name)
    number, dimensions = si.convert_to(UNITS[name], _BASE).as_coeff_Mul()
    return number, dimensions


def ratio(unit: str, other: str) -> sympy.Rational | None:
    """How many ``other`` one ``unit`` is (1 N/cm² is 10 000 Pa); None where the
    two measure different things."""
    n, dimensions = _in_base(unit)
    m, others = _in_base(other)
    return n / m if dimensions == others else None
