"""
The card types templates produce and the worksheet and paper layers consume.

``WorksheetEntry`` pairs a problem with its template; the template turns an
instance's params into a ``ProblemCard`` — and, for a compound (shared-stem)
problem, the card carries its numbered ``SubPart`` list.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from worksheets.items import Drawn, Explain, Quantity, Taps


class TickAnchorError(ValueError):
    """A memo line's term ticks (``at``) don't fit the line: an offset off the
    text or out of order, an empty anchor, or more ticks placed than it carries."""


@dataclass(frozen=True)
class Ticked:
    """A part of a ``MemoLine.of`` line that earns ticks, shown straight after it."""

    text: str
    engine: int = 0
    hand: int = 0


class MemoLine(str):
    """A memo line that earns marks: its LaTeX body, plus the ticks it carries.

    ``engine`` ticks are marks a verifier step grades (the answer this line
    shows); ``hand`` ticks are marks the paper gives for the line that no verifier
    step covers, marked by hand. A plain ``str`` line earns nothing: fine to
    write, no tick.

    It is a ``str`` so every consumer of memo lines (rendering, KaTeX, the API,
    the pins' ``repr``) reads an annotated line exactly as before; only code that
    asks for the ticks (``line_ticks``) sees them. Building a new string from one
    (concatenation, an f-string) drops the ticks, which is the point: the ticks
    belong to the line as the template wrote it.

    ``key`` names a method line whose hand ticks a paper may set differently (a
    slot's ``hand_ticks``): where one paper pays for the factorising and another
    doesn't.

    ``at`` places some of the ticks on the terms that earn them: ``(offset,
    engine, hand)``, the ticks shown at that offset in the text. Ticks not
    placed there show at the end of the line. Build such lines with ``of``.

    ``prose`` marks a line of words (HTML, inline maths in ``$…$``) with no maths
    delimiters in it: an item kind's memo (the picks of a tap item) is prose, where
    a bare line is otherwise read as a LaTeX body."""

    engine: int
    hand: int
    key: str | None
    prose: bool

    at: tuple[tuple[int, int, int], ...]

    def __new__(
        cls,
        text: str,
        *,
        engine: int = 0,
        hand: int = 0,
        key: str | None = None,
        at: tuple[tuple[int, int, int], ...] = (),
        prose: bool = False,
    ) -> MemoLine:
        if engine < 0 or hand < 0:
            raise ValueError(f"negative ticks on memo line {text!r}")
        at = tuple(at)
        offsets = [o for o, _, _ in at]
        if offsets != sorted(offsets) or any(not 0 <= o <= len(text) for o in offsets):
            raise TickAnchorError(f"anchors {offsets} out of order or off {text!r}")
        if any(e < 0 or h < 0 or not e + h for _, e, h in at):
            raise TickAnchorError(f"an anchor on {text!r} carries no ticks: {at}")
        if sum(e for _, e, _ in at) > engine or sum(h for _, _, h in at) > hand:
            raise TickAnchorError(
                f"anchors {at} place more ticks than {text!r} carries "
                f"(engine {engine}, hand {hand})"
            )
        line = super().__new__(cls, text)
        line.engine = engine
        line.hand = hand
        line.key = key
        line.at = at
        line.prose = prose
        return line

    @classmethod
    def of(
        cls,
        *parts: str | Ticked,
        engine: int = 0,
        hand: int = 0,
        key: str | None = None,
    ) -> MemoLine:
        """A line built from parts: its text is the parts joined, and each
        ``Ticked`` part's ticks sit straight after it (the term that earns them).
        ``engine``/``hand`` add ticks with no term of their own, shown at the end."""
        text, at = "", []
        for part in parts:
            if isinstance(part, Ticked):
                text += part.text
                at.append((len(text), part.engine, part.hand))
            else:
                text += part
        return cls(
            text,
            engine=engine + sum(e for _, e, _ in at),
            hand=hand + sum(h for _, _, h in at),
            key=key,
            at=tuple(at),
        )

    def __getnewargs_ex__(self):  # pickle (xdist, multiprocessing) keeps the ticks
        return (str(self),), {
            "engine": self.engine,
            "hand": self.hand,
            "key": self.key,
            "at": self.at,
            "prose": self.prose,
        }

    @property
    def ticks(self) -> int:
        return self.engine + self.hand


def line_ticks(line: str) -> tuple[int, int]:
    """``(engine, hand)`` ticks on a memo line; ``(0, 0)`` for a plain string."""
    if isinstance(line, MemoLine):
        return line.engine, line.hand
    return 0, 0


@dataclass
class WorksheetEntry:
    problem: object  # Problem
    template: Callable[[dict], "ProblemCard"]
    sequence_fn: Callable | None = None  # opt-in O(n) generation; None → retry fallback


@dataclass
class SubPart:
    """One sub-question of a *compound* problem (e.g. 4.1 of a shared-stem Q4).

    The parent ``ProblemCard`` carries the shared stem (instruction, display_math,
    graph_svg — rendered once); each ``SubPart`` is a numbered item beneath it with
    its own instruction, headline ``marks`` and memo. ``auto_marks`` is the
    engine-graded portion (the verifier steps behind this sub-part's answer); the
    remainder ``marks − auto_marks`` are hand-marked method lines. The sum of every
    sub-part's ``auto_marks`` must equal the generator's canonical verifier total —
    the paper layer enforces that, the same honest split it applies per slot.

    ``part`` names the sub-part within its compound. Each verifier step it owns
    carries the same key under ``"part"``, and its ``auto_marks`` is derived
    from those steps' marks (``worksheets.templates._compound``)."""

    suffix: str  # dotted tail, e.g. "1" → renders as 4.1 under a parent numbered "4"
    instruction: str  # plain text; inline math in $...$
    marks: int  # headline part-mark for this sub-question
    memo_steps: list[str]  # LaTeX bodies (no $ delimiters)
    auto_marks: int  # engine-graded portion (0..marks)
    display_math: str = ""  # optional per-sub-part givens (LaTeX body)
    # key within the compound (e.g. "M", "f_le_0"); the verifier steps this
    # sub-part owns carry the same key as "part"
    part: str | None = None
    # a figure the memo shows under its lines (kept by the short memo too: for a
    # part answered on a diagram, the filled diagram is the answer)
    memo_svg: str | None = None
    # another form of a part already on the card (one mark where the usual part
    # gives two, or its "show that", which prints the result): only a paper that
    # picks it shows it, never a worksheet
    paper_only: bool = False
    # the kind of answer it takes (worksheets.items); None → working space
    response: Taps | Explain | Drawn | Quantity | None = None


@dataclass
class ProblemCard:
    instruction: str  # plain text; inline math in $...$
    display_math: str  # LaTeX body for the display equation (without $$ delimiters)
    worked_steps: list[
        str
    ]  # LaTeX bodies for each solution step (without $ delimiters)
    graph_svg: str | None = None  # inline SVG string; None if no graph
    marks: int | None = None  # total marks; set by _generate_cards from the spec
    subparts: list[SubPart] | None = None  # set → this is a compound (shared-stem)
    # the compound's paper-only parts, kept off ``subparts`` (see SubPart)
    paper_parts: list[SubPart] = field(default_factory=list)
    # a figure the memo shows under its lines, as SubPart.memo_svg does for a part:
    # for a single question answered on a diagram (a construction), the finished
    # diagram is the answer
    memo_svg: str | None = None
    # the kind of answer it takes (worksheets.items); None → working space
    response: Taps | Explain | Drawn | Quantity | None = None

    def __post_init__(self) -> None:
        if self.subparts and any(sp.paper_only for sp in self.subparts):
            self.paper_parts = [sp for sp in self.subparts if sp.paper_only]
            self.subparts = [sp for sp in self.subparts if not sp.paper_only]
