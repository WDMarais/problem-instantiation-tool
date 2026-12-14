"""A paper slot's printed number, parsed once.

A number is a question, then any dotted levels, then any bracketed levels:

    "4"            question 4
    "6.2.2"        NSC: question 6, dotted levels 2, 2
    "6.2.2(a)"     NSC, a part the paper prints lettered
    "14(a)(i)"     Cambridge: question 14, bracketed levels a, i

Code that needs the question, the depth, or whether one number is a part of
another reads it from a SlotNumber, not by splitting the string.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_NUMBER = re.compile(r"(\d+)((?:\.\d+)*)((?:\([a-z]+\))*)")
_DOTTED = re.compile(r"\d+(?:\.\d+)*")
_BRACKETED = re.compile(r"(?:\([a-z]+\))+")


class BadSlotNumber(ValueError):
    """A slot number (or a part suffix) that is not a question followed by dotted
    and then bracketed levels."""


@dataclass(frozen=True)
class SlotNumber:
    question: str
    dotted: tuple[str, ...] = ()
    bracketed: tuple[str, ...] = ()

    @classmethod
    def parse(cls, text: str) -> SlotNumber:
        m = _NUMBER.fullmatch(text)
        if m is None:
            raise BadSlotNumber(
                f"{text!r} is not a slot number: a question, then dotted levels "
                f"(.1.2), then bracketed ones ((a)(i))"
            )
        return cls(m[1], _dotted(m[2]), _bracketed(m[3]))

    def __str__(self) -> str:
        return (
            self.question
            + "".join(f".{d}" for d in self.dotted)
            + "".join(f"({b})" for b in self.bracketed)
        )

    @property
    def levels(self) -> tuple[str, ...]:
        """Every level below the question, outermost first."""
        return self.dotted + self.bracketed

    def is_part_of(self, parent: SlotNumber) -> bool:
        """True when this number sits strictly below *parent*: ``4.1`` and
        ``4.1(a)`` are parts of ``4``; ``4`` is not a part of itself, and ``41``
        is not a part of ``4``."""
        if self.question != parent.question or len(self.levels) <= len(parent.levels):
            return False
        if parent.bracketed:
            return (
                self.dotted == parent.dotted
                and self.bracketed[: len(parent.bracketed)] == parent.bracketed
            )
        return self.dotted[: len(parent.dotted)] == parent.dotted

    def child(self, suffix: str) -> SlotNumber:
        """The part numbered *suffix* below this one: ``4`` + ``"1"`` → ``4.1``,
        and a lettered suffix joins as written, ``6.2.2`` + ``"(a)"`` →
        ``6.2.2(a)``. A dotted level can't follow a bracketed one."""
        if _BRACKETED.fullmatch(suffix):
            return SlotNumber(
                self.question, self.dotted, self.bracketed + _bracketed(suffix)
            )
        if _DOTTED.fullmatch(suffix):
            if self.bracketed:
                raise BadSlotNumber(
                    f"{self}: a dotted part {suffix!r} can't follow a bracketed level"
                )
            return SlotNumber(self.question, self.dotted + tuple(suffix.split(".")))
        raise BadSlotNumber(
            f"{suffix!r} is not a part suffix: dotted (1, 1.2) or bracketed ((a))"
        )


def _dotted(text: str) -> tuple[str, ...]:
    return tuple(text[1:].split(".")) if text else ()


def _bracketed(text: str) -> tuple[str, ...]:
    return tuple(re.findall(r"\(([a-z]+)\)", text))
