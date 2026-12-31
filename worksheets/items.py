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
- ``Explain``: a written explanation, marked against the memo's points. The
  student copy gives ruled lines (a text box on screen); the memo lists the points
  in groups ("any two of"), and on screen the student ticks the points they made,
  which the engine's ``points`` kind turns into marks.
- ``Drawn``: a drawing, marked against the memo's points as an explanation is. The
  card shows a setup figure to draw on (on paper: the site takes no drawing); the
  memo shows a model drawing and the points to tick.
- ``Quantity``: a calculation whose answer is a number with its unit, both asked
  for. The usual working space, then a line for the two (on screen a box for the
  number and the units to tap); the engine's ``quantity`` kind marks them.
- ``Placeholder``: an item the site can't ask yet. A paper keeps
  its number and marks; the question and the memo print one line, and there is
  nothing to answer or mark.

The marking rules are the engine's (``problem_instantiation_tool.choices`` and
``.points``); this module only lays an item out. Each kind is built from the same
params and verifier spec the engine marks with (``Taps.of``, ``Explain.of``,
``Drawn.of``), so the two can't drift.
"""

from __future__ import annotations

import html
import json
from collections.abc import Callable
from dataclasses import dataclass

from problem_instantiation_tool.choices import (
    Blank,
    blanks_of,
    check_groups,
    check_thresholds,
    full_count,
)
from problem_instantiation_tool.points import PointGroup, check_marks, groups_of
from problem_instantiation_tool.verifier import FIGURES_SHIFT, quantity_ranges
from worksheets.cards import MemoLine


class ExplainLayoutError(ValueError):
    """An explain item can't be laid out: a verifier spec that is not one points
    step, or no lines to write on."""


class DrawnLayoutError(ValueError):
    """A drawn item can't be laid out: a verifier spec that is not one points step,
    a figure that is not an SVG, or a model drawing the same as the setup."""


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
    needs (None: one mark per right pick), or the groups of rows that share a
    mark, each earned with every pick in it right."""

    rows: tuple[TapRow, ...]
    marks: int
    thresholds: tuple[int, ...] | None = None
    groups: tuple[tuple[int, ...], ...] | None = None

    def __post_init__(self) -> None:
        if not self.rows:
            raise TapLayoutError("a tap item has no blanks")
        check_thresholds(self.thresholds, self.marks)
        check_groups(self.groups, self.blanks, self.marks)
        if self.groups is not None and self.thresholds is not None:
            raise TapLayoutError("a tap item has groups or thresholds, not both")

    def __repr__(self) -> str:
        """The dataclass's own, naming ``groups`` only where there are some: the
        pins hash it (``worksheets.pin_outputs``), so an ungrouped item's hash
        stays as it was served."""
        said = f"rows={self.rows!r}, marks={self.marks!r}"
        said += f", thresholds={self.thresholds!r}"
        if self.groups is not None:
            said += f", groups={self.groups!r}"
        return f"Taps({said})"

    @classmethod
    def of(
        cls,
        params: dict,
        verifier_spec: dict | list,
        leads: list[str] | tuple[str, ...],
        tails: list[str] | tuple[str, ...] = (),
        part: str | None = None,
    ) -> Taps:
        """The tap item the engine marks: ``params["blanks"]`` and the one
        ``choices`` step of ``verifier_spec``, with a lead (and optionally a
        tail) per blank. ``part`` keeps only that part's steps of a compound."""
        specs = verifier_spec if isinstance(verifier_spec, list) else [verifier_spec]
        if part is not None:
            specs = [s for s in specs if s.get("part") == part]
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
        split = step.get("groups")
        return cls(
            rows=tuple(
                TapRow(lead, b, tail) for lead, b, tail in zip(leads, blanks, tails)
            ),
            marks=int(step.get("marks_possible", 1)),
            thresholds=None if raw is None else tuple(raw),
            groups=None if split is None else tuple(tuple(g) for g in split),
        )

    @property
    def blanks(self) -> tuple[Blank, ...]:
        return tuple(r.blank for r in self.rows)

    def memo_lines(self) -> list[MemoLine]:
        """The memo: each blank's answer in its words, then how the marks go.
        One mark per right pick puts each blank's ticks on its own line. Under
        thresholds a lone answer carries them all, with the rule as a note under
        it; several answers leave them to the rule's line. Under groups each group
        is one line with its tick, then the rule."""
        if self.groups is not None:
            return [
                *(
                    MemoLine(
                        " ".join(_answer_line(self.rows[i]) for i in g),
                        engine=1,
                        prose=True,
                    )
                    for g in self.groups
                ),
                MemoLine(self.rule_text(), prose=True),
            ]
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
        if self.groups is not None:
            return "<i>One mark for each line, with every word in it right</i>"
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
        if self.groups is not None:
            data["groups"] = [list(g) for g in self.groups]
        return _attr(json.dumps(data, separators=(",", ":")))

    def memo_attr(self) -> str:
        """The memo row's attribute the page marks taps from."""
        return f' data-taps="{self.marking_data()}"'

    def question_html(self, number: str, *, buttons: bool = True) -> str:
        """The student copy: each blank's words and its options, which become
        buttons on screen (the page's script). On paper a one-answer blank prints
        as a line to write the word on, as the source asks it, and its options are
        left off: writing the word is recall, circling it only recognition. A
        pick-every blank keeps its options on paper too, a list to circle from.

        Without ``buttons`` it is a preview, with nothing to press (the front page,
        which shows the memo beside it): the same words and options, the options as
        plain text, with no word on circling."""
        rows = []
        for i, row in enumerate(self.rows):
            gap = (
                ""
                if row.blank.multi or not row.lead
                else ' <span class="tap-gap" aria-hidden="true"></span>'
            )
            tail = _tail(row.tail)
            how = "Circle every one that applies" if row.blank.multi else "Circle one"
            if buttons:
                opts = f'<span class="tap-how">{how}:</span>' + "".join(
                    f'<button type="button" class="tap-opt" data-opt="{j}" '
                    f'aria-pressed="false">{_text(o)}</button>'
                    for j, o in enumerate(row.blank.options)
                )
                group = f' role="group" aria-label="{_attr(how)}"'
            else:
                opts = " ".join(
                    f'<span class="tap-opt">{_text(o)}</span>'
                    for o in row.blank.options
                )
                group = ""
            words = (
                f'<div class="tap-words">{row.lead}{gap}{tail}</div>'
                if row.lead or tail
                else ""
            )
            if not row.blank.multi and not gap:
                words += '<div class="tap-line" aria-hidden="true"></div>'
            rows.append(
                f'<div class="tap-row" data-blank="{i}"'
                f' data-multi="{int(row.blank.multi)}">{words}'
                f'<div class="tap-opts"{group}>{opts}</div></div>'
            )
        return f'<div class="taps" data-num="{_attr(number)}">{"".join(rows)}</div>'


def _points_of(
    kind: str, params: dict, verifier_spec: dict | list, error: type[ValueError]
) -> tuple[tuple[PointGroup, ...], int]:
    """The point groups and marks of an item the engine marks by points:
    ``params["points"]`` and the one ``points`` step of ``verifier_spec``. Raises
    *error*, naming the item *kind*, for a spec that is anything else."""
    specs = verifier_spec if isinstance(verifier_spec, list) else [verifier_spec]
    if len(specs) != 1 or specs[0].get("kind") != "points":
        raise error(
            f"{kind} item is one points step, got {[s.get('kind') for s in specs]}"
        )
    step = specs[0]
    return (
        groups_of(params[step.get("param_key", "points")]),
        int(step.get("marks_possible", 1)),
    )


@dataclass(frozen=True)
class _Pointed:
    """What the items marked against the memo's points share: the point groups
    (the engine's), the marks, the memo's lines and what the page marks with."""

    groups: tuple[PointGroup, ...]
    marks: int

    def __post_init__(self) -> None:
        check_marks(self.groups, self.marks)

    @property
    def caps_are_marks(self) -> bool:
        """Whether each group's cap is its share of the marks (the caps add up to
        the marks), so each group's line can carry its own ticks."""
        return sum(g.cap for g in self.groups) == self.marks

    def memo_lines(self) -> list[MemoLine]:
        """The memo: the points, each with the box the page puts a tick in.

        A group of which only some count ("any two of") opens with a line saying
        so, which carries the group's ticks; its points follow, quiet. A group
        whose every point counts gives each point its own tick. Where the caps
        add up to more than the marks, the groups carry none and a closing line
        says the most the item earns, with all the ticks."""
        own = self.caps_are_marks
        lines: list[MemoLine] = []
        n = 0
        for g in self.groups:
            some = g.cap < len(g.points)
            if some:
                lines.append(
                    MemoLine(
                        f"<i>Any {_count_word(g.cap)} of:</i>",
                        engine=g.cap if own else 0,
                        prose=True,
                    )
                )
            for p in g.points:
                text = f'<span class="ex-pt" data-pt="{n}"></span>{_text(p.text)}'
                if p.needs is not None:
                    text += f" <i>({_needs_words(self, n, p.needs)})</i>"
                lines.append(
                    MemoLine(text, engine=1 if own and not some else 0, prose=True)
                )
                n += 1
        if not own:
            lines.append(
                MemoLine(
                    f"<i>{_marks(self.marks).capitalize()} at most</i>",
                    engine=self.marks,
                    prose=True,
                )
            )
        return lines

    def marking_data(self) -> str:
        """What the page marks ticks with, for the memo row's ``data-explain``:
        each group's size and cap, each point's need, and the marks; never the
        points' words. Escaped for an attribute, ``$`` included."""
        data = {
            "groups": [{"size": len(g.points), "cap": g.cap} for g in self.groups],
            "needs": [p.needs for g in self.groups for p in g.points],
            "marks": self.marks,
        }
        return _attr(json.dumps(data, separators=(",", ":")))

    def memo_attr(self) -> str:
        """The memo row's attribute the page marks ticks from."""
        return f' data-explain="{self.marking_data()}"'


@dataclass(frozen=True)
class Explain(_Pointed):
    """An item answered in words and marked against the memo's points: its point
    groups (the engine's), its marks, and how many lines the student copy gives."""

    lines: int

    def __post_init__(self) -> None:
        if self.lines < 1:
            raise ExplainLayoutError(f"an explain item needs lines, got {self.lines}")
        super().__post_init__()

    @classmethod
    def of(cls, params: dict, verifier_spec: dict | list, lines: int) -> Explain:
        """The explain item the engine marks: ``params["points"]`` and the one
        ``points`` step of ``verifier_spec``."""
        groups, marks = _points_of(
            "an explain", params, verifier_spec, ExplainLayoutError
        )
        return cls(groups=groups, marks=marks, lines=lines)

    def question_html(self, number: str) -> str:
        """The student copy: ruled lines to write on (a text box on screen, which
        the page keeps in the browser only)."""
        label = _attr(f"Your answer to {number}")
        return (
            f'<div class="explain" data-num="{_attr(number)}">'
            f'<div class="explain-lines" style="--lines:{self.lines}"></div>'
            f'<textarea class="explain-text" rows="{self.lines}"'
            f' aria-label="{label}"></textarea></div>'
        )


DRAWN_HOW = (
    "Draw it on paper, or print this page and draw on the figure. Then open the "
    "memo and tick the points your drawing makes."
)


@dataclass(frozen=True)
class Drawn(_Pointed):
    """An item answered by drawing, and marked by the student against the memo's
    points: the setup figure the card prints, with the room to draw in it, and
    the model drawing the memo shows. ``working_mm`` is the space the student copy
    leaves under the figure for working (0: none).

    The template prints the setup as the card's ``graph_svg`` and the model as its
    ``memo_svg``, where every page already looks for a figure."""

    setup_svg: str
    model_svg: str
    working_mm: int = 0

    def __post_init__(self) -> None:
        for name, svg in (("setup", self.setup_svg), ("model", self.model_svg)):
            if not svg.lstrip().startswith("<svg"):
                raise DrawnLayoutError(f"the {name} figure is not an SVG: {svg[:40]!r}")
        if self.setup_svg == self.model_svg:
            raise DrawnLayoutError("the model drawing adds nothing to the setup")
        if self.working_mm < 0:
            raise DrawnLayoutError(f"working space of {self.working_mm} mm")
        super().__post_init__()

    @classmethod
    def of(
        cls,
        params: dict,
        verifier_spec: dict | list,
        *,
        setup: Callable[[dict], str],
        model: Callable[[dict], str],
        working_mm: int = 0,
    ) -> Drawn:
        """The drawn item the engine marks: ``params["points"]`` and the one
        ``points`` step of ``verifier_spec``, with its two figures drawn from the
        same params, so the setup, the model and the points agree."""
        groups, marks = _points_of("a drawn", params, verifier_spec, DrawnLayoutError)
        return cls(
            groups=groups,
            marks=marks,
            setup_svg=setup(params),
            model_svg=model(params),
            working_mm=working_mm,
        )

    def question_html(self, number: str) -> str:
        """Under the setup figure: on screen, how to answer; on paper, the working
        space if there is any."""
        space = (
            f'<div class="work-space" style="height:{self.working_mm}mm"></div>'
            if self.working_mm
            else ""
        )
        return (
            f'<div class="drawn" data-num="{_attr(number)}">'
            f'<p class="drawn-how">{_text(DRAWN_HOW)}</p>{space}</div>'
        )


class QuantityLayoutError(ValueError):
    """A quantity item's verifier spec is not one quantity step."""


@dataclass(frozen=True)
class Quantity:
    """An item answered by a number and its unit: what is asked for (``name``, as
    the answer line says it), the units offered, the numbers taken in each unit
    that fits (``quantity_ranges``) and the marks, all and for the right figures
    alone."""

    name: str
    units: tuple[str, ...]
    ranges: tuple[tuple[str, tuple[str, str, bool]], ...]
    marks: int
    figures_marks: int

    @classmethod
    def of(cls, params: dict, verifier_spec: dict | list, name: str) -> Quantity:
        """The quantity item the engine marks: the one ``quantity`` step of
        ``verifier_spec`` and its answer in ``params``."""
        specs = verifier_spec if isinstance(verifier_spec, list) else [verifier_spec]
        if len(specs) != 1 or specs[0].get("kind") != "quantity":
            raise QuantityLayoutError(
                f"a quantity item is one quantity step, got "
                f"{[s.get('kind') for s in specs]}"
            )
        step = specs[0]
        taken = quantity_ranges(step, params[step["param_key"]])
        return cls(
            name=name,
            units=tuple(step["units"]),
            ranges=tuple(
                (unit, (f"{lo:f}", f"{hi:f}", closed))
                for unit, (lo, hi, closed) in taken.items()
            ),
            marks=int(step["marks_possible"]),
            figures_marks=int(step.get("figures_marks", 0)),
        )

    def marking_data(self) -> str:
        """What the page marks the answer with, for the memo row's
        ``data-quantity``: the numbers taken per unit, and the marks."""
        data = {
            "ranges": dict(self.ranges),
            "marks": self.marks,
            "figures": self.figures_marks,
            "shift": FIGURES_SHIFT,
        }
        return _attr(json.dumps(data, separators=(",", ":"), ensure_ascii=False))

    def memo_attr(self) -> str:
        """The memo row's attribute the page marks the answer from."""
        return f' data-quantity="{self.marking_data()}"'

    def question_html(self, number: str, *, buttons: bool = True) -> str:
        """The answer line under the working space. On paper, a blank for the
        number and one for the unit, the units left off (naming one is part of the
        question); on screen a box and the units to tap. Without ``buttons``, a
        preview: the blanks and the units as text (``Taps.question_html``)."""
        gap = '<span class="qty-gap" aria-hidden="true"></span>'
        name = _text(self.name)
        if not buttons:
            units = " ".join(
                f'<span class="tap-opt">{_text(u)}</span>' for u in self.units
            )
            return (
                f'<div class="quantity"><div class="qty-line">{name} = {gap} '
                f'unit {gap}</div><div class="tap-opts">{units}</div></div>'
            )
        units = "".join(
            f'<button type="button" class="tap-opt" aria-pressed="false">'
            f"{_text(u)}</button>"
            for u in self.units
        )
        return (
            f'<div class="quantity" data-num="{_attr(number)}">'
            f'<div class="qty-line"><label>{name} = <input class="qty-number"'
            f' type="text" autocomplete="off" spellcheck="false"></label>'
            f'{gap}<span class="qty-print">unit {gap}</span></div>'
            f'<div class="tap-opts" role="group" aria-label="Unit">'
            f'<span class="tap-how">Tap the unit:</span>{units}</div>'
            f'<p class="qty-note" role="status" hidden>That isn\'t a number we can '
            f"read. Try 270, 0.045 or 2.7 x 10^2.</p></div>"
        )


_COUNT_WORDS = ("one", "two", "three", "four", "five", "six")


def _count_word(n: int) -> str:
    return _COUNT_WORDS[n - 1] if 1 <= n <= len(_COUNT_WORDS) else str(n)


def _needs_words(item: _Pointed, i: int, needs: int) -> str:
    """Says which point a point counts only with: the one above, or by its
    words."""
    if needs == i - 1:
        return "counts only with the point above"
    flat = [p for g in item.groups for p in g.points]
    return f"counts only with: {_text(flat[needs].text)}"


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


PLACEHOLDER_LINE = "a drawn item; not on the site yet"


@dataclass(frozen=True)
class Placeholder:
    """An item the site can't ask yet, held in its paper's place: the slot keeps
    its number and marks, the question and the memo print ``line``, and there is
    no answer space and nothing to mark. A paper sets one as a slot's ``static``."""

    line: str = PLACEHOLDER_LINE

    def instruction(self) -> str:
        """What the question prints: the line, in italics."""
        return f"<i>{_text(self.line)}</i>"

    def memo_lines(self) -> list[MemoLine]:
        """The memo: the line, earning nothing."""
        return [MemoLine(_text(self.line), prose=True)]

    def question_html(self, number: str) -> str:
        """No answer space: there is nothing to answer yet."""
        return ""

    def memo_attr(self) -> str:
        """Nothing for the page to mark with."""
        return ""
