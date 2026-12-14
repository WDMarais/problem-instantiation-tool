"""
The card types templates produce and the worksheet and paper layers consume.

``WorksheetEntry`` pairs a problem with its template; the template turns an
instance's params into a ``ProblemCard`` — and, for a compound (shared-stem)
problem, the card carries its numbered ``SubPart`` list.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable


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
    doesn't."""

    engine: int
    hand: int
    key: str | None

    def __new__(
        cls, text: str, *, engine: int = 0, hand: int = 0, key: str | None = None
    ) -> MemoLine:
        if engine < 0 or hand < 0:
            raise ValueError(f"negative ticks on memo line {text!r}")
        line = super().__new__(cls, text)
        line.engine = engine
        line.hand = hand
        line.key = key
        return line

    def __getnewargs_ex__(self):  # pickle (xdist, multiprocessing) keeps the ticks
        return (str(self),), {"engine": self.engine, "hand": self.hand, "key": self.key}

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
    # another paper's marking of a part already on the card (one mark where the
    # usual part gives two): only a paper that picks it shows it, never a worksheet
    paper_only: bool = False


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

    def __post_init__(self) -> None:
        if self.subparts and any(sp.paper_only for sp in self.subparts):
            self.paper_parts = [sp for sp in self.subparts if sp.paper_only]
            self.subparts = [sp for sp in self.subparts if not sp.paper_only]
