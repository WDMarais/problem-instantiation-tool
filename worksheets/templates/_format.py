"""
Formatting helpers used by more than one topic module: ``_signed``, ``_par`` and
``_par_tex`` for
LaTeX terms, ``_half_up`` for rounding, and the ``_zar`` / ``_rand`` / ``_dec`` /
``_num`` / ``_numtex`` / ``_dp2tex`` number formatters, and ``_ineq`` for a
solution set in x; ``_calc_long`` / ``_calc_value`` for a calculator
value as a memo writes it, unrounded then rounded to the paper's accuracy.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

import sympy

from problem_instantiation_tool.verifier import rounded_text
from worksheets.conventions import Conventions


def _signed(n) -> str:
    """'+ 5' / '- 3/2' — a signed (possibly Rational) coefficient as a LaTeX term."""
    mag = sympy.latex(abs(n))
    return f"- {mag}" if n < 0 else f"+ {mag}"


def _par(n) -> str:
    """Parenthesise a negative operand so a sum reads '3 + (-6)', not '3+-6'."""
    return f"({n})" if n < 0 else f"{n}"


def _half_up(q: sympy.Rational | float, dp: int = 2) -> float:
    """A number rounded to ``dp`` places the way a calculator and a memo do, a half
    up: 179/40 = 4.475 → 4.48. ``round(float(q), dp)`` rounds a half to even and
    works on the float's binary value, so it prints 4.47, which reads as a rounding
    slip. A float is taken at its shortest repr (4.475, not 4.47499...)."""
    if isinstance(q, float):
        exact = Decimal(repr(q))
    else:
        exact = Decimal(int(q.p)) / Decimal(int(q.q))
    return float(exact.quantize(Decimal(1).scaleb(-dp), ROUND_HALF_UP))


def _par_tex(n) -> str:
    """``_par`` for a possibly Rational number, as LaTeX: '5', '(-\\frac{1}{5})'."""
    tex = sympy.latex(n)
    return f"({tex})" if n < 0 else tex


def _zar(x: float, dp: int = 2) -> str:
    """Rand amount as LaTeX in SA/DBE convention: space-grouped thousands and a
    decimal comma, e.g. ``R1 500,00``. The thousands separator is a math thin
    space; the decimal comma is braced (``{,}``) so KaTeX doesn't add the
    punctuation space that would read as ``1 500, 00``."""
    body = f"{x:,.{dp}f}".replace(",", r"\,").replace(".", "{,}")
    return rf"\text{{R}}\,{body}"


def _rand(x: float, dp: int = 2) -> str:
    """Plain-text Rand amount in SA/DBE convention (space-grouped thousands,
    decimal comma) for prose instructions, e.g. ``R1 500,00``."""
    body = f"{x:,.{dp}f}".replace(",", " ").replace(".", ",")
    return f"R{body}"


def _dec(x: float) -> str:
    """A decimal to at most 6 places, trailing zeros trimmed (for rates i = r/100m),
    in SA convention: decimal comma, braced (``{,}``) so KaTeX omits the
    punctuation space (``0{,}03375``)."""
    return f"{x:.6f}".rstrip("0").rstrip(".").replace(".", "{,}")


def _num(x) -> str:
    """Plain-text number in SA convention (decimal comma) for prose, e.g. a rate
    ``13.5`` → ``13,5``. Integers are unchanged."""
    return f"{x}".replace(".", ",")


def _numtex(x) -> str:
    """A number for LaTeX math in SA convention: decimal comma braced (``{,}``) so
    KaTeX omits the punctuation space, e.g. ``13.5`` → ``13{,}5``."""
    return f"{x}".replace(".", "{,}")


def _dp2tex(x: float) -> str:
    """``_numtex`` to exactly two places, as a memo prints a rounded answer:
    ``28.0`` → ``28{,}00``, not ``28{,}0``."""
    return _numtex(f"{x:.2f}")


def _ineq(s: sympy.Set, var: str = "x") -> str:
    """A solution set as the memo writes it: ``-2 < x < 4``, ``x < -2 or x > 4``;
    ``var`` names the variable (``k``, ``y``)."""
    if isinstance(s, sympy.Union):
        return r" \text{ or } ".join(_ineq(part, var) for part in s.args)
    lo, hi = s.inf, s.sup
    lop = r"<" if s.left_open else r"\le"
    hip = r"<" if s.right_open else r"\le"
    if lo == -sympy.oo:
        return rf"{var} {hip} {hi}"
    if hi == sympy.oo:
        gt = r">" if s.left_open else r"\ge"
        return rf"{var} {gt} {lo}"
    return rf"{lo} {lop} {var} {hip} {hi}"


def _calc_long(x: sympy.Expr, accuracy: tuple[str, int], conv: Conventions) -> str:
    """The working value carried into the next line, unrounded, two figures past
    the answer's with an ellipsis (``49.398\ldots``); just the value where it is
    exact at that length (45, 7.5)."""
    key, n = accuracy
    longer = rounded_text(x, (key, n + 2))
    if sympy.N(x - sympy.Rational(longer), 30) == 0:
        return conv.num_tex(longer.rstrip("0").rstrip(".") if "." in longer else longer)
    return rf"{conv.num_tex(longer)}\ldots"


def _calc_value(
    x: sympy.Expr, accuracy: tuple[str, int], conv: Conventions, unit: str = ""
) -> str:
    """A calculator value as the memo writes it, unrounded and then rounded as the
    paper wants it (``49.398\ldots^\circ = 49.4^\circ``); once, as the exact value
    trimmed, where it is exact at that accuracy (``3.6``)."""
    longer = _calc_long(x, accuracy, conv)
    rounded = rounded_text(x, accuracy)
    if sympy.N(x - sympy.Rational(rounded), 30) == 0:
        return f"{longer}{unit}"  # exact at the paper's accuracy: 3.6, not 3.60
    return f"{longer}{unit} = {conv.num_tex(rounded)}{unit}"


class NonTerminatingDecimalError(ValueError):
    """A value asked for as an exact decimal has no terminating decimal form."""


def _dec_exact(q, conv: Conventions) -> str:
    """A terminating rational as its exact decimal in math, trailing zeros trimmed
    (``1.025``, ``2``; ``2{,}5`` for NSC). Raises if it does not terminate."""
    q = sympy.Rational(q)
    den = int(q.q)
    for p in (2, 5):
        while den % p == 0:
            den //= p
    if den != 1:
        raise NonTerminatingDecimalError(f"{q} has no exact decimal form")
    text = format(Decimal(int(q.p)) / Decimal(int(q.q)), "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return conv.num_tex(text)
