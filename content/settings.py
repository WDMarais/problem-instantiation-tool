"""
Settings: the situations an applied family's numbers come from.

A physics calculation is one formula, but the same formula holds for a person
on their shoes and a drawing pin on a board, and each situation has its own
magnitudes and the units those are naturally written in (a student's weight in
hundreds of newtons on square centimetres; a pin's few newtons on fractions of a
square millimetre). A **setting** is one such situation: a name, and for each given
a grid of values in that setting's own unit.

A family's generator picks a setting, then draws each given from its grid. The
source's situation is one setting; a paper slot's problem draws only that one (so
its draws are exactly the single-situation family's), and a practice problem draws
over all of them, uniformly (the user, 2026-12-21).

The words a card prints for a setting are the template's business, keyed by the
setting's ``name``; what lives here is what the generator and the predicate need:
the ranges and the units.
"""

from __future__ import annotations

import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction

import sympy


class SettingError(ValueError):
    """A setting or a grid that cannot be drawn from: an empty or uneven grid, a
    family with no settings, or two settings of one name."""


def _exact(x: int | str) -> Fraction:
    return Fraction(x)


def _written_places(x: int | str) -> int:
    """The decimal places ``x`` is written with: ``"0.080"`` has 3, ``12`` none."""
    text = str(x)
    return len(text.split(".")[1]) if "." in text else 0


@dataclass(frozen=True)
class Grid:
    """The values ``lo``, ``lo + step``, … up to ``hi``, both ends included, in a
    setting's own unit. Decimals are given as strings (``"0.25"``) so they are
    exact. A grid of whole numbers draws ``int``; any other draws
    ``sympy.Rational``."""

    lo: int | str
    hi: int | str
    step: int | str = 1

    def __post_init__(self) -> None:
        lo, hi, step = _exact(self.lo), _exact(self.hi), _exact(self.step)
        if step <= 0 or hi < lo:
            raise SettingError(f"grid {self}: needs lo ≤ hi and a positive step")
        if ((hi - lo) / step).denominator != 1:
            raise SettingError(f"grid {self}: hi is not a whole number of steps")

    @property
    def places(self) -> int:
        """The decimal places a drawn value is printed with: the most any of
        ``lo``, ``hi`` and ``step`` is written with, so ``Grid("0.30", "0.70",
        "0.05")`` prints 0.50, not 0.5 (a trailing zero is a significant figure)."""
        return max(_written_places(x) for x in (self.lo, self.hi, self.step))

    @property
    def size(self) -> int:
        return int((_exact(self.hi) - _exact(self.lo)) / _exact(self.step)) + 1

    def draw(self, rng: random.Random):
        """One value, uniform over the grid. It takes one ``rng.choice`` over
        ``range(size)``, so a grid of step 1 draws exactly as
        ``rng.choice(range(lo, hi + 1))`` does."""
        x = _exact(self.lo) + rng.choice(range(self.size)) * _exact(self.step)
        if x.denominator == 1 and _exact(self.step).denominator == 1:
            return int(x)
        return sympy.Rational(x.numerator, x.denominator)

    def __contains__(self, x) -> bool:
        x = Fraction(str(x)) if isinstance(x, sympy.Rational) else Fraction(x)
        lo, hi, step = _exact(self.lo), _exact(self.hi), _exact(self.step)
        return lo <= x <= hi and ((x - lo) / step).denominator == 1


@dataclass(frozen=True)
class Setting:
    """One situation: its ``name`` (the key the template's words and the memo
    read), a grid for each given in the order they are drawn, and the unit each
    given is printed in."""

    name: str
    grids: Mapping[str, Grid]
    units: Mapping[str, str]

    def __post_init__(self) -> None:
        if set(self.grids) != set(self.units):
            raise SettingError(
                f"setting {self.name!r}: grids {sorted(self.grids)} but units "
                f"{sorted(self.units)}"
            )

    def draw(self, rng: random.Random) -> dict:
        """Each given from its grid, in the grids' order."""
        return {key: grid.draw(rng) for key, grid in self.grids.items()}


def pick(settings: Sequence[Setting], rng: random.Random) -> Setting:
    """A setting, uniformly. A family of one setting takes nothing from ``rng``, so
    its draws are those of the same family written without settings."""
    if not settings:
        raise SettingError("a family needs at least one setting")
    names = [s.name for s in settings]
    if len(set(names)) != len(names):
        raise SettingError(f"two settings share a name: {names}")
    if len(settings) == 1:
        return settings[0]
    return rng.choice(list(settings))
