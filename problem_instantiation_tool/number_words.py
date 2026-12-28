"""Whole numbers written in words: the wording a memo prints, and whether an answer
says the same number.

The wording is ``num2words``' English: "seventeen thousand, eight hundred and
seventy-five". An answer is compared word by word, so what markers let pass does not
count: capitals, commas, hyphens, spaces inside a compound ("seventy five",
"seventyfive") and every "and". Spelling does count, and so do digits: "17 thousand"
is not in words. ``number_said`` reads the words back as a number, to tell a student
what a wrong answer says; the marks never depend on it.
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


_DIGITS = "one two three four five six seven eight nine".split()
_TEENS = (
    "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen"
).split()
_TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
_VALUE = (
    {w: n for n, w in enumerate(_DIGITS, 1)}
    | {w: n for n, w in enumerate(_TEENS, 10)}
    | {w: 10 * n for n, w in enumerate(_TENS, 2)}
)
_DIGIT = "|".join(_DIGITS)


def _under_1000(name: str) -> str:
    """The pattern of 1 to 999 in words (or nothing), its groups named for ``name``."""
    return (
        rf"(?:(?P<{name}_hundreds>{_DIGIT})hundred)?"
        rf"(?:(?P<{name}_tens>{'|'.join(_TENS)})?(?P<{name}_ones>{_DIGIT})?"
        rf"|(?P<{name}_teens>{'|'.join(_TEENS)}))"
    )


_SCALES = {"millions": 1_000_000, "thousands": 1000, "units": 1}
_NUMBER = re.compile(
    rf"(?:{_under_1000('millions')}(?<!^)million)?"
    rf"(?:{_under_1000('thousands')}(?<!^)(?<!million)thousand)?"
    rf"{_under_1000('units')}"
)


def number_said(answer: object) -> int:
    """The number ``answer``'s words say, up to 999 999 999, with the leeway ``spoken``
    gives. Raises ``NumberWordsReadError`` where they don't make one number: "nineteen
    three hundred", or a word misspelt."""
    said = spoken(answer)
    if said == "zero":
        return 0
    if not (read := _NUMBER.fullmatch(said)):
        raise NumberWordsReadError(f"{answer!r} does not make a number")
    return sum(
        scale
        * (
            100 * _VALUE.get(read[f"{name}_hundreds"], 0)
            + sum(_VALUE.get(read[f"{name}_{k}"], 0) for k in ("tens", "ones", "teens"))
        )
        for name, scale in _SCALES.items()
    )
