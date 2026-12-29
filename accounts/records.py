"""One results record, as it may be stored: one thing a student did, never an inference.

The shape is agreed with the report (board: parallel-run-11.md, 2026-12-29):

    {"skill": "node:solve.zero_product", "result": "passed", "date": "2026-12-29",
     "how": "checked", "from": "check/sequences/417"}

with, optionally, ``marks`` ([got, out of], self marks only) and ``scaffolded``.
(from, skill) names a record within a profile. The browser that sends these is not
trusted: anything outside the shape is refused, never tidied.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from accounts.errors import BadRecordError

MAX_PER_PROFILE = 5000
MAX_MARKS = 200  # more than any whole paper

_ID = re.compile(r"[A-Za-z0-9_.:/()\-]{1,120}")
_SKILL = re.compile(r"(node|part):.+")
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
_NEEDED = {"skill", "result", "date", "how", "from"}
_ALLOWED = _NEEDED | {"marks", "scaffolded"}


@dataclass(frozen=True)
class Record:
    skill: str
    result: str  # "passed" | "missed"
    day: str
    how: str  # "self" | "checked"
    source: str  # the record's "from"
    marks: tuple[int, int] | None = None
    scaffolded: bool = False

    def as_json(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "skill": self.skill,
            "result": self.result,
            "date": self.day,
            "how": self.how,
            "from": self.source,
        }
        if self.marks is not None:
            out["marks"] = list(self.marks)
        if self.scaffolded:
            out["scaffolded"] = True
        return out


def _id(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _ID.fullmatch(value):
        raise BadRecordError(f"{field} is not an id")
    return value


def key(raw: Any) -> tuple[str, str]:
    """The (from, skill) of a removal, which holds those two fields and no more."""
    if not isinstance(raw, Mapping) or set(raw) != {"from", "skill"}:
        raise BadRecordError("a removal is {from, skill}")
    return _id(raw["from"], "from"), _id(raw["skill"], "skill")


def _day(value: Any, today: date) -> str:
    if not isinstance(value, str) or not _DAY.fullmatch(value):
        raise BadRecordError("date is not YYYY-MM-DD")
    try:
        day = date.fromisoformat(value)
    except ValueError:
        raise BadRecordError("date is not a day") from None
    # the device's own day, which can be one ahead of the server's
    if day > today + timedelta(days=1):
        raise BadRecordError("date is in the future")
    return value


def _marks(value: Any, how: str, result: str) -> tuple[int, int]:
    # type(), not isinstance(): True is an int
    if (
        how != "self"
        or not isinstance(value, list)
        or len(value) != 2
        or any(type(m) is not int for m in value)
    ):
        raise BadRecordError("marks are [got, out of], on a self mark")
    got, out_of = value
    if not 0 <= got <= out_of <= MAX_MARKS or out_of == 0:
        raise BadRecordError("marks are out of range")
    if (got == out_of) != (result == "passed"):
        raise BadRecordError("passed means full marks, and only full marks")
    return got, out_of


def record(raw: Any, today: date) -> Record:
    """*raw*, a decoded JSON value, as a record; BadRecordError if it isn't one."""
    if not isinstance(raw, Mapping):
        raise BadRecordError("a record is an object")
    if not _NEEDED <= set(raw) <= _ALLOWED:
        raise BadRecordError("a record has other fields than the agreed ones")
    skill = _id(raw["skill"], "skill")
    if not _SKILL.fullmatch(skill):
        raise BadRecordError("skill starts with node: or part:")
    result, how = raw["result"], raw["how"]
    if result not in ("passed", "missed"):
        raise BadRecordError("result is passed or missed")
    if how not in ("self", "checked"):
        raise BadRecordError("how is self or checked")
    scaffolded = raw.get("scaffolded", False)
    if type(scaffolded) is not bool:
        raise BadRecordError("scaffolded is true or false")
    return Record(
        skill=skill,
        result=result,
        day=_day(raw["date"], today),
        how=how,
        source=_id(raw["from"], "from"),
        marks=_marks(raw["marks"], how, result) if "marks" in raw else None,
        scaffolded=scaffolded,
    )
