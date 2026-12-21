"""
Item kinds: what kind of answer a card takes, beyond working in a space.

A card's ``response`` is None for the usual item (working space on the paper, a
memo marked by hand). Otherwise it names the kind, and the kind decides three
things: what the student copy prints in place of the working space, what the memo
prints, and how the page helps mark it.

- ``Taps``: blanks, each a closed set of options to pick from (a word for a gap, a
  statement's match, every vector in a list). The engine marks them (the
  ``choices`` verifier kind), so the page can mark a student's taps itself once
  the memo is open.

The marking rule is the engine's (``problem_instantiation_tool.choices``); this
module only lays an item out. A ``Taps`` is built from the same params and
verifier spec the engine marks with (``Taps.of``), so the two can't drift.
"""

from __future__ import annotations

import html
import json
from dataclasses import dataclass

from problem_instantiation_tool.choices import (
    Blank,
    blanks_of,
    check_thresholds,
    full_count,
)
from worksheets.cards import MemoLine


class TapLayoutError(ValueError):
    """A tap item's words don't fit its blanks: a lead or tail for a blank it
    doesn't have, or a verifier spec that is not one choices step."""


@dataclass(frozen=True)
class TapRow:
    """One blank with the words around it: ``lead`` before the gap, ``tail``
    after it (plain text, inline maths in ``$…$``). A list to pick from has no
    gap: its lead says what to pick."""

    lead: str
    blank: Blank
    tail: str = ""


@dataclass(frozen=True)
class Taps:
    """An item answered by picking: its rows, its marks and the counts each mark
    needs (None: one mark per right pick)."""

    rows: tuple[TapRow, ...]
    marks: int
    thresholds: tuple[int, ...] | None = None

    def __post_init__(self) -> None:
        if not self.rows:
            raise TapLayoutError("a tap item has no blanks")
        check_thresholds(self.thresholds, self.marks)

    @classmethod
    def of(
        cls,
        params: dict,
        verifier_spec: dict | list,
        leads: list[str] | tuple[str, ...],
        tails: list[str] | tuple[str, ...] = (),
    ) -> Taps:
        """The tap item the engine marks: ``params["blanks"]`` and the one
        ``choices`` step of ``verifier_spec``, with a lead (and optionally a
        tail) per blank."""
        specs = verifier_spec if isinstance(verifier_spec, list) else [verifier_spec]
        steps = [s for s in specs if s.get("kind") == "choices"]
        if len(steps) != 1 or len(specs) != 1:
            raise TapLayoutError(
                f"a tap item is one choices step, got {[s.get('kind') for s in specs]}"
            )
        step = steps[0]
        blanks = blanks_of(params[step.get("param_key", "blanks")])
        tails = tuple(tails) or ("",) * len(blanks)
        if len(leads) != len(blanks) or len(tails) != len(blanks):
            raise TapLayoutError(
                f"{len(blanks)} blanks, but {len(leads)} leads and {len(tails)} tails"
            )
        raw = step.get("thresholds")
        return cls(
            rows=tuple(
                TapRow(lead, b, tail) for lead, b, tail in zip(leads, blanks, tails)
            ),
            marks=int(step.get("marks_possible", 1)),
            thresholds=None if raw is None else tuple(raw),
        )

    @property
    def blanks(self) -> tuple[Blank, ...]:
        return tuple(r.blank for r in self.rows)

    def memo_lines(self) -> list[MemoLine]:
        """The memo: each blank's answer in its words, then how the marks go.
        One mark per right pick puts each blank's ticks on its own line. Under
        thresholds a lone answer carries them all, with the rule as a note under
        it; several answers leave them to the rule's line."""
        per_pick = self.thresholds is None and self.marks == full_count(self.blanks)
        lone = len(self.rows) == 1
        lines = [
            MemoLine(
                _answer_line(row),
                engine=(
                    _row_count(row.blank) if per_pick else self.marks if lone else 0
                ),
                prose=True,
            )
            for row in self.rows
        ]
        if not per_pick:
            rule = 0 if lone else self.marks
            lines.append(MemoLine(self.rule_text(), engine=rule, prose=True))
        return lines

    def rule_text(self) -> str:
        """How the marks go, in words, where they are not one per right pick."""
        if self.thresholds is None:
            parts = [f"one mark per right pick, up to {self.marks}"]
        else:
            parts = [
                f"{_marks(i + 1)} for {t} right"
                for i, t in reversed(list(enumerate(self.thresholds)))
            ]
        rule = "; ".join(parts)
        if any(b.multi for b in self.blanks):
            rule += " (a wrong pick cancels a right one)"
        return f"<i>{rule[:1].upper()}{rule[1:]}</i>"

    def marking_data(self) -> str:
        """What the page marks taps with, for the memo row's ``data-taps``: the
        accepted options of each blank (by position), the marks and the
        thresholds. Escaped for an attribute, ``$`` included, so the page's maths
        pass never reads it."""
        data = {
            "blanks": [
                {
                    "accepted": [i for i, o in enumerate(b.options) if o in b.accepted],
                    "multi": b.multi,
                }
                for b in self.blanks
            ],
            "marks": self.marks,
            "thresholds": list(self.thresholds) if self.thresholds else None,
        }
        return _attr(json.dumps(data, separators=(",", ":")))

    def question_html(self, number: str) -> str:
        """The student copy: each blank's words and its options, which print as
        words to circle and become buttons on screen (the page's script)."""
        rows = []
        for i, row in enumerate(self.rows):
            gap = (
                ""
                if row.blank.multi or not row.lead
                else ' <span class="tap-gap" aria-hidden="true"></span>'
            )
            tail = _tail(row.tail)
            how = "Circle every one that applies" if row.blank.multi else "Circle one"
            opts = "".join(
                f'<button type="button" class="tap-opt" data-opt="{j}" '
                f'aria-pressed="false">{_text(o)}</button>'
                for j, o in enumerate(row.blank.options)
            )
            words = (
                f'<div class="tap-words">{row.lead}{gap}{tail}</div>'
                if row.lead or tail
                else ""
            )
            rows.append(
                f'<div class="tap-row" data-blank="{i}"'
                f' data-multi="{int(row.blank.multi)}">{words}'
                f'<div class="tap-opts" role="group" aria-label="{_attr(how)}">'
                f'<span class="tap-how">{how}:</span>{opts}</div></div>'
            )
        return f'<div class="taps" data-num="{_attr(number)}">{"".join(rows)}</div>'


def _row_count(blank: Blank) -> int:
    return len(blank.accepted) if blank.multi else 1


def _answer_line(row: TapRow) -> str:
    picked = [o for o in row.blank.options if o in row.blank.accepted]
    words = ", ".join(_text(o) for o in picked)
    if len(picked) > 1 and not row.blank.multi:
        words = " / ".join(_text(o) for o in picked) + " (any one)"
    answer = f"<b>{words}</b>"
    if not row.lead:
        return answer
    if row.blank.multi:
        return f"{row.lead} {answer}"
    return f"{row.lead} {answer}{_tail(row.tail)}"


def _tail(tail: str) -> str:
    """The words after a gap: a space before them unless they start with
    punctuation."""
    if not tail:
        return ""
    return tail if tail[0] in ".,;:!?)" else f" {tail}"


def _marks(n: int) -> str:
    return f"{n} mark" + ("" if n == 1 else "s")


def _text(s: str) -> str:
    """An option's words in HTML: escaped, its ``$…$`` maths kept for KaTeX."""
    return html.escape(s, quote=False)


def _attr(s: str) -> str:
    return html.escape(s, quote=True).replace("$", "&#36;")
