"""Whole numbers written in words: the wording a memo prints, and whether an answer
says the same number.

The wording is ``num2words``' English: "seventeen thousand, eight hundred and
seventy-five". An answer is compared word by word, so what markers let pass does not
count: capitals, commas, hyphens, spaces inside a compound ("seventy five",
"seventyfive") and every "and". Spelling does count, and so do digits: "17 thousand"
is not in words.
"""

from __future__ import annotations

import re
import unicodedata

from num2words import num2words

from .exceptions import ProblemEngineError


class NumberWordsSpecError(ProblemEngineError):
    """A number-in-words step's own answer is not a whole number from 0. An authoring
    bug in the content, raised when the step is built."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class NumberWordsReadError(ProblemEngineError):
    """An answer that is not made of words: empty, or with a digit or a sign in it."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


_BETWEEN = re.compile(r"[\s,.\-\u2010-\u2014]+")


def number_in_words(n: int) -> str:
    """``n`` as the memo writes it."""
    if isinstance(n, bool) or not isinstance(n, int) or n < 0:
        raise NumberWordsSpecError(f"{n!r} is not a whole number from 0")
    return num2words(n, lang="en")


def spoken(answer: object) -> str:
    """The letters of ``answer``'s number words, run together, with each "and" left
    out: what two wordings of one number share."""
    if not isinstance(answer, str):
        raise NumberWordsReadError(f"{answer!r} is not words")
    text = unicodedata.normalize("NFKC", answer).casefold()
    words = [w for w in _BETWEEN.split(text) if w and w != "and"]
    if not words or not all(w.isalpha() for w in words):
        raise NumberWordsReadError(f"{answer!r} is not a number in words")
    return "".join(words)
