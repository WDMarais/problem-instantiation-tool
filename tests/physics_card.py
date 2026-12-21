"""
Reading a physics card back, for the 0625 families' tests: the numbers its
instruction prints (``1.5 \\times 10^{4}``, ``43\\,000``, ``0.0045``) as exact
fractions, and a value rounded to n significant figures, half up. Written apart
from the templates' formatting, so a test reads what the card says, not what the
code meant.
"""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

_NUMBER = re.compile(
    r"(?<![\w^{])(-?\d+(?:\\,\d{3})*(?:\.\d+)?)(?:\s*\\times\s*10\^\{(-?\d+)\})?"
)


def numbers(text: str) -> list[Fraction]:
    """Every number ``text`` prints, in order, standard form read as one number.
    Digits inside an exponent are part of their number, not numbers of their
    own."""
    out = []
    for m in _NUMBER.finditer(text):
        value = Fraction(m[1].replace("\\,", ""))
        if m[2] is not None:
            value *= Fraction(10) ** int(m[2])
        out.append(value)
    return out


def last_number(text: str) -> Fraction:
    """The last number a memo line prints: its answer."""
    return numbers(text)[-1]


def sf(x, n: int) -> Fraction:
    """``x`` rounded half up to ``n`` significant figures."""
    x = Fraction(x)
    d = Decimal(x.numerator) / Decimal(x.denominator)
    return Fraction(
        d.quantize(Decimal(1).scaleb(d.adjusted() - n + 1), rounding=ROUND_HALF_UP)
    )
