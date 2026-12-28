"""Two algebra answers that one expression can't hold.

**A common factor taken out**, ``3(3x + 4)``. SymPy multiplies a number into a bracket
as soon as it is built, so 3(3x + 4) and 9x + 12 are the same object there; the factor
and the bracket are kept apart as a pair ``(3, 3x + 4)``.

**Named values**, ``x = 4, y = -2``: the solution of simultaneous equations as one
answer, because a mark scheme pays for the pair (both right, or one right), not per
letter.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import sympy
from sympy.polys.polyerrors import BasePolynomialError

from .exceptions import ProblemEngineError


class AlgebraAnswerSpecError(ProblemEngineError):
    """A ``common_factor`` or ``named_values`` step's own answer is not one: a bracket
    with a factor left in it, or values that miss their own equations. An authoring
    bug in the content, raised when the step is built."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


# ── a common factor taken out ────────────────────────────────────────────────

_TIMES = r"\s*[*\u00d7\u00b7]?\s*"
_FACTOR_FIRST = re.compile(rf"\s*([+\-\u2212]?\s*\d+){_TIMES}\((.*)\)\s*")
_FACTOR_LAST = re.compile(rf"\s*\((.*)\){_TIMES}(\d+)\s*")


def split_factor(text: str) -> tuple[int, str] | None:
    """Typed ``3(3x + 4)`` as its whole-number factor and the text in the bracket
    (``(3x + 4) x 3`` too), or None where the text has no such shape: that is a
    plain expression, to be read as one."""
    text = text.rpartition("=")[2]
    if m := _FACTOR_FIRST.fullmatch(text):
        return int(re.sub(r"\s", "", m[1]).replace("\u2212", "-")), m[2]
    if m := _FACTOR_LAST.fullmatch(text):
        return int(m[2]), m[1]
    return None


def factored_pair(canonical: Any) -> tuple[int, sympy.Expr]:
    """A ``common_factor`` step's own answer, checked: a factor from 2 and a bracket
    with whole-number coefficients that share nothing."""
    try:
        factor, bracket = canonical
        content = sympy.Poly(bracket).content()
        whole = all(c.is_Integer for c in sympy.Poly(bracket).coeffs())
    except (TypeError, ValueError, BasePolynomialError) as exc:
        raise AlgebraAnswerSpecError(
            f"{canonical!r} is not a factor and a bracket"
        ) from exc
    if type(factor) is not int or factor < 2 or not whole or content != 1:
        raise AlgebraAnswerSpecError(f"{canonical!r} is not fully factorised")
    return factor, bracket


def factored_text(pair: tuple[int, sympy.Expr]) -> str:
    return f"{pair[0]}*({pair[1]})"


# ── named values ─────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class NamedValues:
    """The values asked for, by letter, and the equations they solve, each as an
    expression that is 0 there."""

    values: tuple[tuple[str, sympy.Expr], ...]
    equations: tuple[sympy.Expr, ...]

    @property
    def text(self) -> str:
        return ", ".join(f"{name} = {value}" for name, value in self.values)

    def right(self, given: Mapping[str, Any]) -> int:
        """How many of the letters have their right value."""
        return sum(
            sympy.simplify(sympy.sympify(given[name]) - value) == 0
            for name, value in self.values
            if name in given
        )

    def fits_an_equation(self, given: Mapping[str, Any]) -> bool:
        """Whether every letter has a value and together they satisfy one of the
        equations."""
        if set(given) != {name for name, _ in self.values}:
            return False
        at = {sympy.Symbol(name): sympy.sympify(v) for name, v in given.items()}
        return any(sympy.simplify(e.subs(at)) == 0 for e in self.equations)


def named_values(canonical: Any) -> NamedValues:
    """A ``named_values`` step's own answer, ``(((name, value), ...), (equation,
    ...))``, checked against its own equations."""
    try:
        pairs, equations = canonical
        values = tuple((str(name), sympy.sympify(v)) for name, v in pairs)
    except (TypeError, ValueError, sympy.SympifyError) as exc:
        raise AlgebraAnswerSpecError(f"{canonical!r} is not named values") from exc
    at = {sympy.Symbol(name): value for name, value in values}
    if len(at) != len(values) or len(values) < 2:
        raise AlgebraAnswerSpecError(f"{values!r} is not two or more letters")
    if not equations or any(sympy.simplify(e.subs(at)) != 0 for e in equations):
        raise AlgebraAnswerSpecError(f"{values!r} does not solve {equations!r}")
    return NamedValues(values, tuple(equations))


_BETWEEN = re.compile(r"\s*(?:[,;&\n]|\band\b)\s*(?=[A-Za-z]\s*=)|\s+(?=[A-Za-z]\s*=)")
_NAMED = re.compile(r"\s*([A-Za-z])\s*=\s*([^=]+?)\s*")


def split_named(text: str) -> dict[str, str] | None:
    """Typed ``x = 4, y = -2`` as each letter's text, or None where the text is not
    letters with values, or gives a letter twice."""
    pieces = [_NAMED.fullmatch(p) for p in _BETWEEN.split(text.strip())]
    if not all(pieces) or len({m[1] for m in pieces}) != len(pieces):
        return None
    return {m[1]: m[2] for m in pieces}
