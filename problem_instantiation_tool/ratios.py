"""Ratio answers: ``a : b`` (or ``a : b : c``) in lowest terms.

A ratio is not the fraction a/b: a question that asks for a ratio in its simplest
form wants whole numbers with no common factor, in the order asked. So an equal
ratio left uncancelled (6 : 8 for 3 : 4) is told apart from a wrong one, and the
same numbers the other way round are wrong.

Pure data: typed text is matched by a pattern and never evaluated.
"""

from __future__ import annotations

import math
import re
import unicodedata
from collections.abc import Sequence
from fractions import Fraction
from typing import Any

from .exceptions import ProblemEngineError


class RatioSpecError(ProblemEngineError):
    """A ratio step's own answer is not two or more positive whole numbers in
    lowest terms, so no right answer could earn its marks. An authoring bug in the
    content, raised when the step is built."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class RatioReadError(ProblemEngineError):
    """An answer that is not a ratio of positive whole numbers."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


# the ratio sign (U+2236) for the colon; NFKC already folds the full-width one
_COLONS = str.maketrans({"\u2236": ":"})
_RATIO = re.compile(r"\s*[0-9]+(?:\s*:\s*[0-9]+)+\s*")


def _parts(values: Sequence[Any]) -> tuple[int, ...]:
    if len(values) < 2:
        raise RatioReadError(f"{values!r}: a ratio has at least two parts")
    if any(isinstance(v, bool) or not isinstance(v, int) or v < 1 for v in values):
        raise RatioReadError(f"{values!r}: a ratio's parts are whole numbers from 1")
    return tuple(values)


def read_ratio(answer: Any) -> tuple[int, ...]:
    """``answer`` as its parts: typed text (``3 : 4``, ``3:4``, or with the working
    before it, ``90 : 120 = 3 : 4``) or a sequence of whole numbers."""
    if isinstance(answer, (tuple, list)):
        return _parts(answer)
    if not isinstance(answer, str):
        raise RatioReadError(f"{answer!r} is not a ratio")
    text = unicodedata.normalize("NFKC", answer).translate(_COLONS)
    text = text.rpartition("=")[2]
    if not _RATIO.fullmatch(text):
        raise RatioReadError(f"{answer!r} is not whole numbers with ':' between")
    return _parts([int(p) for p in text.split(":")])


def lowest_ratio(canonical: Any) -> tuple[int, ...]:
    """A step's own answer, checked to be a ratio in lowest terms."""
    try:
        parts = read_ratio(canonical)
    except RatioReadError as exc:
        raise RatioSpecError(exc.reason) from exc
    if math.gcd(*parts) != 1:
        raise RatioSpecError(f"{ratio_text(parts)} is not in lowest terms")
    return parts


def same_ratio(a: Sequence[int], b: Sequence[int]) -> bool:
    """Whether two ratios are equal, cancelled or not: 6 : 8 and 3 : 4."""
    return len(a) == len(b) and len({Fraction(x, y) for x, y in zip(a, b)}) == 1


def ratio_text(parts: Sequence[int]) -> str:
    """The ratio as the paper writes it: ``3 : 4``."""
    return " : ".join(str(p) for p in parts)
