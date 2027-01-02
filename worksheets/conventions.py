"""
A syllabus's display conventions: how its papers print money, decimals and the
inclusive inequality signs. A template takes one as ``conv`` and prints through it,
so one family serves every syllabus; the paper's ``curriculum`` picks it
(``for_curriculum``). Nothing here draws or grades: the same numbers, printed the
way the student's own papers print them.

    NSC        R1 500,00   13{,}5   x \\le 3      (DBE: space-grouped, decimal comma)
    Cambridge  $1500.00    13.5     x \\leqslant 3 (point; groups from 10 000)
"""

from __future__ import annotations

from dataclasses import dataclass

import sympy


class UnknownCurriculumError(KeyError):
    """A paper names a curriculum that has no display conventions."""


@dataclass(frozen=True)
class Conventions:
    """How one syllabus prints numbers. ``*_tex`` is for KaTeX math, ``*_text`` for
    prose instructions (the paper's text, where a bare ``$`` would open math)."""

    name: str
    currency_tex: str  # before the amount in math: r"\text{R}\,"
    currency_text: str  # before the amount in prose: "R"
    decimal_tex: str  # the decimal mark in math; NSC braces its comma: "{,}"
    decimal_text: str  # the decimal mark in prose
    group_tex: str  # the thousands separator in math
    group_text: str  # the thousands separator in prose
    group_from: int  # the least integer part that is grouped: 1000 or 10000
    le: str  # the inclusive signs in math
    ge: str
    point_sep: str  # between a point's coordinates in math: ";" (NSC), ", "

    def pt(self, x, y) -> str:
        """A point in math, fractions and all: ``(3;\\frac{7}{2})`` (NSC),
        ``(3, \\frac{7}{2})`` (Cambridge)."""
        return f"({sympy.latex(x)}{self.point_sep}{sympy.latex(y)})"

    def _grouped(self, x: float, dp: int, group: str, mark: str) -> str:
        whole, _, frac = f"{x:.{dp}f}".partition(".")
        sign = "-" if whole.startswith("-") else ""
        digits = whole.lstrip("-")
        if abs(int(digits)) >= self.group_from:
            digits = f"{int(digits):,}".replace(",", group)
        return sign + digits + (mark + frac if frac else "")

    def money_tex(self, x: float, dp: int = 2) -> str:
        """An amount in math, e.g. ``\\text{R}\\,1\\,500{,}00`` (NSC)."""
        return self.currency_tex + self._grouped(
            x, dp, self.group_tex, self.decimal_tex
        )

    def money_text(self, x: float, dp: int = 2) -> str:
        """An amount in prose, e.g. ``R1 500,00`` (NSC)."""
        return self.currency_text + self._grouped(
            x, dp, self.group_text, self.decimal_text
        )

    def dec(self, x: float) -> str:
        """A decimal to at most 6 places in math, trailing zeros trimmed (a rate
        i = r/100m): ``0{,}03375`` (NSC)."""
        return f"{x:.6f}".rstrip("0").rstrip(".").replace(".", self.decimal_tex)

    def num_text(self, x) -> str:
        """A number as Python prints it, in prose with this syllabus's decimal
        mark: ``13.5`` → ``13,5`` (NSC). Integers are unchanged."""
        return f"{x}".replace(".", self.decimal_text)

    def num_tex(self, x) -> str:
        """``num_text`` for math: ``13.5`` → ``13{,}5`` (NSC)."""
        return f"{x}".replace(".", self.decimal_tex)

    def dp2tex(self, x: float) -> str:
        """``num_tex`` to exactly two places, as a memo prints a rounded answer."""
        return self.num_tex(f"{x:.2f}")

    def dp2_trim(self, x: float) -> str:
        """A number in math to at most two places, a whole one printed whole:
        ``45``, ``53{,}13`` (NSC). How a memo prints an angle worked out from a
        gradient; the degree sign is the caller's."""
        return self.num_tex(f"{round(float(x), 2):.2f}".rstrip("0").rstrip("."))

    def ineq(self, s: sympy.Set, var: str = "x") -> str:
        """A solution set as the memo writes it: ``-2 < x < 4``, ``x < -2 or
        x > 4``; ``var`` names the variable."""
        if isinstance(s, sympy.Union):
            return r" \text{ or } ".join(self.ineq(part, var) for part in s.args)
        lo, hi = s.inf, s.sup
        lop = "<" if s.left_open else self.le
        hip = "<" if s.right_open else self.le
        if lo == -sympy.oo:
            return rf"{var} {hip} {hi}"
        if hi == sympy.oo:
            gt = ">" if s.left_open else self.ge
            return rf"{var} {gt} {lo}"
        return rf"{lo} {lop} {var} {hip} {hi}"


NSC = Conventions(
    name="nsc",
    currency_tex=r"\text{R}\,",
    currency_text="R",
    decimal_tex="{,}",
    decimal_text=",",
    group_tex=r"\,",
    group_text="\u00a0",  # a no-break space: the amount never wraps
    group_from=1000,
    le=r"\le",
    ge=r"\ge",
    point_sep=";",
)

CAMBRIDGE = Conventions(
    name="cambridge",
    currency_tex=r"\text{\textdollar}",
    currency_text="&#36;",  # a bare $ in an instruction would open KaTeX math
    decimal_tex=".",
    decimal_text=".",
    group_tex=r"\,",
    group_text="\u00a0",  # a no-break space: the amount never wraps
    group_from=10000,
    le=r"\leqslant",
    ge=r"\geqslant",
    point_sep=", ",
)

_BY_CURRICULUM = {c.name: c for c in (NSC, CAMBRIDGE)}


def for_curriculum(curriculum: str) -> Conventions:
    """The conventions a paper of this curriculum prints with."""
    try:
        return _BY_CURRICULUM[curriculum]
    except KeyError:
        raise UnknownCurriculumError(
            f"no display conventions for curriculum {curriculum!r}; "
            f"known: {', '.join(sorted(_BY_CURRICULUM))}"
        ) from None
