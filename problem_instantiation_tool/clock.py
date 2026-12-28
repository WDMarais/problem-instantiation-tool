"""Times of day and time differences: reading a typed one, and the memo's wording.

A time of day is held as minutes after midnight and written on the 24-hour clock as
Cambridge prints it, ``08 20``. A time difference is a signed whole number of
minutes, + for ahead and - for behind; its size and its direction are read apart,
because a mark scheme pays for the size alone.

Pure data: typed text is matched by patterns and never evaluated.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from fractions import Fraction
from typing import Any

from .exceptions import ProblemEngineError

DAY = 24 * 60


class ClockSpecError(ProblemEngineError):
    """A clock step's own answer is not a time of day, or not a time difference that
    is ahead or behind. An authoring bug in the content, raised when the step is
    built."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class ClockReadError(ProblemEngineError):
    """An answer that is not a time of day, or not a time difference."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


_WEEKDAY = re.compile(
    r"\b(?:on\s+)?(?:mon|tues?|wed(?:nes)?|thu(?:rs?)?|fri|sat(?:ur)?|sun)(?:day)?\b"
)
_CLOCK = re.compile(r"(\d{1,2})\s*[:.h]?\s*(\d{2})\s*(am|pm)?|(\d{1,2})\s*(am|pm)")

_HOURS = r"(?:hours?|hrs?|h)"
_MINUTES = r"(?:minutes?|mins?|m)"
_DIRECTION = re.compile(r"\b(ahead|behind)\b")
_HOURS_MINUTES = re.compile(
    rf"(\d+)\s*{_HOURS}\s*(?:and\b|,)?\s*(\d{{1,2}})\s*{_MINUTES}?"
    rf"|(\d+)(?:\s*:\s*|\s+)(\d{{2}})\s*{_HOURS}?"
)
_ONLY_HOURS = re.compile(rf"(?:(\d+)\s+)?(\d+/\d+|\d+(?:\.\d+)?)\s*{_HOURS}")
_ONLY_MINUTES = re.compile(rf"(\d+)\s*{_MINUTES}")


def _plain(answer: Any, what: str) -> str:
    """Typed text in plain characters and lower case, after any ``=``. A one-character
    fraction is set off from the number before it: 4½ is "4 1/2", not "41/2"."""
    if not isinstance(answer, str):
        raise ClockReadError(f"{answer!r} is not {what}")
    apart = "".join(f" {c}" if unicodedata.category(c) == "No" else c for c in answer)
    text = unicodedata.normalize("NFKC", apart).replace("\u2044", "/").casefold()
    return text.rpartition("=")[2].strip()


def read_clock(answer: Any) -> int:
    """``answer`` as minutes after midnight: ``21 45``, ``21:45``, ``2145`` or
    ``9:45 pm``. A weekday beside it is passed over."""
    text = _WEEKDAY.sub(" ", _plain(answer, "a time of day"))
    text = re.sub(r"\b([ap])\.\s?m\b\.?", r"\1m", text).strip(" ,")
    m = _CLOCK.fullmatch(text)
    if not m:
        raise ClockReadError(f"{answer!r} is not a time of day")
    hour, minute = int(m[1] or m[4]), int(m[2] or 0)
    half = m[3] or m[5]
    if minute > 59 or (not 1 <= hour <= 12 if half else hour * 60 + minute > DAY):
        raise ClockReadError(f"{answer!r} is not a time on the clock")
    if half:
        hour = hour % 12 + (12 if half == "pm" else 0)
    return (hour * 60 + minute) % DAY


def _size(text: str) -> Fraction:
    """A length of time in minutes. A bare number has no unit and is not one."""
    if m := _HOURS_MINUTES.fullmatch(text):
        hours, minutes = int(m[1] or m[3]), int(m[2] or m[4])
        if minutes > 59:
            raise ClockReadError(f"{text!r}: more than 59 minutes beside the hours")
        return Fraction(60 * hours + minutes)
    if m := _ONLY_HOURS.fullmatch(text):
        if m[1] and "/" not in m[2]:
            raise ClockReadError(f"{text!r} is not a length of time")
        try:
            return 60 * (int(m[1] or 0) + Fraction(m[2]))
        except ZeroDivisionError as exc:
            raise ClockReadError(f"{text!r}: a fraction over 0") from exc
    if m := _ONLY_MINUTES.fullmatch(text):
        return Fraction(int(m[1]))
    raise ClockReadError(f"{text!r} is not a length of time")


def read_difference(answer: Any) -> tuple[Fraction, str | None]:
    """``answer`` as its size in minutes and its direction: "ahead", "behind", or
    None where it gives no direction.

    The two can come in either order ("ahead 4 hours 30 min", "4.5 h behind"). Any
    other word leaves it unread: "London is 4 hours behind" turns the direction
    round, so it can't be taken as "behind"."""
    text = _plain(answer, "a time difference")
    named = _DIRECTION.findall(text)
    if len(named) > 1:
        raise ClockReadError(f"{answer!r} gives more than one direction")
    rest = re.sub(r"^by\b", "", _DIRECTION.sub(" ", text).strip(" ,"))
    return _size(rest.strip()), named[0] if named else None


def clock_times(canonical: Any) -> tuple[int, ...]:
    """A ``clock_time`` step's own answers, checked: one time or several, any of which
    is right, the memo's first."""
    times = tuple(canonical) if isinstance(canonical, Iterable) else (canonical,)
    if not times or not all(type(t) is int and 0 <= t < DAY for t in times):
        raise ClockSpecError(f"{canonical!r} is not times of day in minutes")
    return times


def signed_difference(canonical: Any) -> int:
    """A ``time_difference`` step's own answer, checked: 0 is neither ahead nor
    behind, so it can't be asked."""
    if type(canonical) is not int or canonical == 0:
        raise ClockSpecError(f"{canonical!r} is not minutes ahead or behind")
    return canonical


def direction(minutes: int) -> str:
    return "ahead" if minutes > 0 else "behind"


def clock_text(minutes: int) -> str:
    """A time of day on the 24-hour clock: ``08 20``."""
    return f"{minutes // 60 % 24:02d} {minutes % 60:02d}"


def duration_text(minutes: int) -> str:
    """A length of time in words: ``4 hours 30 minutes``, ``1 hour``."""
    named = zip(divmod(minutes, 60), ("hour", "minute"))
    return " ".join(f"{n} {unit}{'' if n == 1 else 's'}" for n, unit in named if n)


def difference_text(minutes: int) -> str:
    """A signed time difference in words: ``4 hours 30 minutes ahead``."""
    return f"{duration_text(abs(minutes))} {direction(minutes)}"
