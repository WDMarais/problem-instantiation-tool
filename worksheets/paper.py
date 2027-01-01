"""
Paper-assembly layer — instantiate a real NSC paper's question skeleton with
fresh variable values, as a self-marking practice paper.

A :class:`PaperSpec` is an ordered manifest of numbered slots mirroring a real
paper's structure (Q-number + part-marks + topic). Each slot is either:

- **generated** — references a wired generator (``worksheets.generate.PROBLEMS``).
  The engine instantiates it and the verifier can mark it, so the slot is *live*:
  it respawns with fresh numbers on every seed and its memo is machine-checked.
- **static** — a fixed passthrough for a *resistant* item (a "prove / interpret /
  draw" question we cannot auto-generate or auto-mark), carrying its own stem and
  worked memo, authored by us.

The manifest **is** the product object ("2025 May/June P1") and the thing later
mixed and matched. It stores only facts — Q-number, marks, topic, and a citation
— never the exam's wording (project corpus-provenance rule): generated slots get
their wording from our own generator; static slots are authored by us. Every
rendered paper carries a "not an official DBE/NSC paper" disclaimer, and the
mathematical skeleton (topics, mark allocation) is the only thing mirrored — never
the paper's text or figures.

The paper is built up one question at a time: the pipeline (manifest →
instantiate → NSC-numbered render + margin marks + self-checked memo, incl.
resistant passthroughs) runs over every render-free question before the plotter
builders unlock the graph-dependent ones.
"""

from __future__ import annotations

import argparse
import random
import re
import shutil
import subprocess
import tempfile
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from pathlib import Path

from problem_instantiation_tool.engine import Engine, select_part_steps
from problem_instantiation_tool.registry import InMemoryRegistry
from render.euclid_theorems import svg_for as _theorem_svg
from worksheets.cards import MemoLine, line_ticks
from worksheets.conventions import for_curriculum
from worksheets.generate import (
    PROBLEMS,
    REGISTRY,
    _generate_cards,
    _memo_step_html,
    _problem_marks,
    _tex_html,
    _working_height_mm,
    html_to_pdf,
    inline_style,
    prerender_body,
)
from worksheets.items import Drawn, Explain, Placeholder, Quantity, Taps
from worksheets.slot_number import SlotNumber
from worksheets.ticks import is_ticked, retick

_DISCLAIMER = (
    "Practice worksheet, not an official DBE/NSC paper. Question numbers and mark "
    "allocations mirror the structure of a past paper for revision only; all wording "
    "and numeric values are independently generated."
)


# ── manifest (pure data) ──────────────────────────────────────────────────────


@dataclass(frozen=True)
class StaticContent:
    """A fixed, hand-authored item — used for a resistant slot the tool cannot
    generate or auto-mark. Wording is ours; nothing is copied from the exam."""

    instruction: str  # plain text; inline math in $…$
    memo_steps: tuple[str, ...]  # LaTeX bodies (no $ delimiters) — the fixed memo
    display_math: str = ""  # optional givens, LaTeX body (no $$ delimiters)
    figure_svg: str = ""  # optional inline SVG (e.g. a theorem-proof diagram)
    # (price, ticks per memo line): where the marks are earned when a slot serves
    # this item at that price. A pool's proofs are served at several prices, so
    # each price the item is served at names its own split (see _tick_pool).
    ticks: tuple[tuple[int, tuple[int, ...]], ...] = ()

    def __post_init__(self) -> None:
        for price, per_line in self.ticks:
            if len(per_line) != len(self.memo_steps) or sum(per_line) != price:
                raise ValueError(
                    f"static item {self.instruction[:40]!r}: ticks {per_line} at "
                    f"{price} marks must give each of its {len(self.memo_steps)} "
                    f"memo lines a count and add up to {price}"
                )

    def memo_at(self, price: int) -> list[str]:
        """The memo lines with the hand ticks this item earns at ``price``; plain
        lines where no split is declared at all. Raises ``UnknownStaticPrice``
        for an item ticked at other prices but not this one."""
        if not self.ticks:
            return list(self.memo_steps)
        split = dict(self.ticks)
        if price not in split:
            raise UnknownStaticPrice(
                f"static item {self.instruction[:40]!r} is served at {price} marks "
                f"but its ticks name only {sorted(split)}"
            )
        return [
            MemoLine(line, hand=n) for line, n in zip(self.memo_steps, split[price])
        ]


class UnknownStaticPrice(LookupError):
    """A static item is served at a price its ``ticks`` don't split."""


@dataclass(frozen=True)
class StaticPool:
    """A small pool of hand-authored variants for one resistant slot; build_paper
    picks one per seed. The content is still fixed and hand-marked (a proof has no
    auto-grader) — the pool only removes the "this part is canned" tell across the
    several papers we ship, by rotating which fixed variant appears. Not a
    generator: no numeric instantiation, nothing engine-graded."""

    variants: tuple[StaticContent, ...]

    def __post_init__(self) -> None:
        if not self.variants:
            raise ValueError("StaticPool needs at least one variant")

    def choose(self, rng: random.Random) -> StaticContent:
        return rng.choice(self.variants)


@dataclass(frozen=True)
class PartPick:
    """One sub-part a compound slot asks for. ``key`` names the part (its verifier
    steps' ``"part"`` tag). ``marks`` is this paper's headline for it — another
    year may give 3 where 2025 gave 2 — defaulting to the part's own; ``suffix``
    numbers it (e.g. ``"4.1"``), defaulting to its 1-based position among the
    picks.

    ``show`` names the part's "show that" form, a paper-only part that prints the
    result: ``SHOW_THAT_SHARE`` of seeds print it in place of ``key``
    (``shows_result``). The part keeps its number, its marks and its name in a
    student's record (``RenderedSlot.part`` stays ``key``) either way."""

    key: str
    marks: int | None = None
    suffix: str | None = None
    stand_in: str | None = None  # a STAND_IN_KINDS entry; None → the slot's own
    # this paper's hand ticks on the part's keyed memo lines (see PaperSlot)
    hand_ticks: tuple[tuple[str, int], ...] = ()
    show: str | None = None  # the "show that" form's key; None → always ``key``


# How many seeds in how many print a part's "show that" form, where it has one: the
# source always does, and "determine" stays common enough to practise (the user,
# 2027-01-01).
SHOW_THAT_SHARE = (2, 3)


def shows_result(source: str, number: str, seed: int | None) -> bool:
    """Whether part ``number`` of the paper ``source`` prints its "show that" form at
    ``seed``. Drawn on a stream of its own, so the choice moves no number in the
    paper, and the same link always prints the same form."""
    shown, of = SHOW_THAT_SHARE
    key = None if seed is None else f"show that|{source}|{number}|{seed}"
    return random.Random(key).randrange(of) < shown


# What a STAND-IN slot differs from its source item in, as ``PaperSlot.stand_in``
# records it. The comment beside the slot says how; this says *that*, so the corpus
# coverage can count a stand-in as drafted for its own paper without crediting its
# generator with the source's (object, asks) everywhere else.
STAND_IN_KINDS = (
    "given",  # the source's givens or presentation differ (a show-that, a term)
    "direction",  # the same relation, asked the other way round
    "context",  # the same maths in another setting
    "object",  # the source slot's skill, asked about our object rather than its
    "figure",  # the same question on another diagram (a rider on our figure)
)


def question_of(number: str) -> str:
    """The question a slot number belongs to: ``"1"`` of ``"1.1.1"``, and, in a
    Cambridge-style number, ``"5"`` of ``"5(a)"`` or ``"14(a)(i)"``."""
    return SlotNumber.parse(number).question


def _check_stand_in(number: str, kind: str | None) -> None:
    if kind is not None and kind not in STAND_IN_KINDS:
        raise ValueError(
            f"slot {number}: stand_in {kind!r} is not one of {STAND_IN_KINDS}"
        )


@dataclass(frozen=True)
class PaperSlot:
    """One numbered exam item. Exactly one of ``problem_id`` / ``static`` is set.

    On a compound slot, ``parts`` picks which sub-parts the paper asks, in its
    order — each a bare key or a ``PartPick``. ``None`` asks every part in the
    compound's default order and numbering.

    ``marks`` is the paper's headline part-mark — the number the page prints. The
    generator's own ``verifier_spec`` total is the *canonical* marking scheme: the
    answer-value marks a verifier step actually covers. When a paper allots more
    than that (an NSC slot's method/setup lines with no verifier behind them — our
    generators grade answer-values only, so those fall outside verifier coverage
    and are marked by hand), the author declares the covered portion via
    ``auto_marks``; the remainder (``marks − auto_marks``) is manual marks, rendered
    honestly as such. A declared ``auto_marks`` must equal the generator's canonical
    total (it's a checkable claim about verifier coverage) and cannot exceed
    ``marks`` — build_paper enforces both. The one exception is a card that grades
    a single answer: a cheaper slot may price it lower (1 or more), since there is
    no part to cut. Leaving it ``None`` on a slot whose marks
    match the generator is the common, fully-covered case; leaving it ``None`` on a
    *divergent* slot is a loud, unacknowledged calibration gap (project house rule:
    never silently reconciled).
    """

    # the printed number: "1.1.1" (NSC), "6.2.2(a)", "14(a)(i)" (Cambridge); read
    # its parts through SlotNumber (worksheets/slot_number.py), not by splitting
    number: str
    marks: int  # the paper's part-mark — authoritative for what the page prints
    topic: str  # short human label (facts only, not the exam's wording)
    problem_id: str | None = (
        None  # generated slot → key in worksheets.generate.PROBLEMS
    )
    # resistant passthrough (or pool), or a placeholder for an item not on the site
    static: StaticContent | StaticPool | Placeholder | None = None
    auto_marks: int | None = None  # engine-graded portion; None → = generator total
    # (a compound slot never sets auto_marks: its parts carry their own)
    parts: tuple[str | PartPick, ...] | None = None  # compound pick; None → all
    # which presentation of the question to print, where the template offers more
    # than one (e.g. "rearrange" — an equation the student must collect to
    # standard form first). The papers differ on this and it is not cosmetic: the
    # rearranging is a mark. None → the template's own default.
    display: str | None = None
    # a STAND_IN_KINDS entry when the slot stands in for its source item rather
    # than setting it; a compound's PartPick can name its own
    stand_in: str | None = None
    # (key, n): this paper's hand ticks on the memo lines keyed ``key``, where it
    # pays for a method line differently from the template's own (worksheets.ticks)
    hand_ticks: tuple[tuple[str, int], ...] = ()

    def __post_init__(self) -> None:
        SlotNumber.parse(self.number)  # BadSlotNumber for a malformed one
        if (self.problem_id is None) == (self.static is None):
            raise ValueError(
                f"slot {self.number}: set exactly one of problem_id / static"
            )
        _check_stand_in(self.number, self.stand_in)
        for p in self.parts or ():
            if isinstance(p, PartPick):
                _check_stand_in(f"{self.number} part {p.key!r}", p.stand_in)
        if self.parts is not None:
            if self.static is not None:
                raise ValueError(
                    f"slot {self.number}: parts is meaningless on a static slot"
                )
            if not self.parts:
                raise ValueError(
                    f"slot {self.number}: parts, when given, picks at least one"
                )
        if self.display is not None and self.static is not None:
            raise ValueError(
                f"slot {self.number}: display is meaningless on a static slot — "
                f"static content is printed as authored"
            )
        if self.auto_marks is not None:
            if self.static is not None:
                raise ValueError(
                    f"slot {self.number}: auto_marks is meaningless on a static slot"
                )
            if not 0 <= self.auto_marks <= self.marks:
                raise ValueError(
                    f"slot {self.number}: auto_marks {self.auto_marks} must be in "
                    f"0..{self.marks} (a slot can't auto-grade more than it is worth)"
                )


CURRICULA = ("nsc", "cambridge")


class UnknownMemoBreak(ValueError):
    """A PaperSpec's memo_page_breaks names a question the paper does not have."""


class UnknownPaperBreak(ValueError):
    """A PaperSpec's paper_page_breaks names a slot the paper does not have."""


@dataclass(frozen=True)
class PaperSpec:
    """An ordered manifest mirroring a real paper's skeleton."""

    title: str  # what the page prints, e.g. "Mathematics P1 · May/June 2026"
    source: str  # citation, provenance only, e.g. "2025 May/June P1"
    slots: tuple[PaperSlot, ...]
    disclaimer: str = _DISCLAIMER
    # Questions whose memo starts a fresh printed page. A class print pads every
    # copy from one page count (PRINTED_PAGES), so a memo whose length straddles a
    # page boundary across seeds needs a break that fixes where its last pages
    # start. Named by question ("11"), not part.
    memo_page_breaks: tuple[str, ...] = ()
    # The student copy's counterpart: slots ("5(c)") that start a fresh printed
    # page, for a question whose last part straddles a page boundary across seeds.
    # Named by the slot's printed number, a picked part's included.
    paper_page_breaks: tuple[str, ...] = ()
    # Whose paper this mirrors: "nsc" (the DBE's NSC) or "cambridge" (IGCSE). What
    # reads it: the NSC corpus tags (corpus/coverage.py), which a Cambridge paper
    # has none of.
    curriculum: str = "nsc"

    def __post_init__(self) -> None:
        if self.curriculum not in CURRICULA:
            raise ValueError(
                f"{self.source}: curriculum {self.curriculum!r} is not one of "
                f"{CURRICULA}"
            )
        heads = {question_of(s.number) for s in self.slots}
        unknown = [q for q in self.memo_page_breaks if q not in heads]
        if unknown:
            raise UnknownMemoBreak(
                f"{self.source}: memo_page_breaks names {unknown}, "
                "which are not questions of this paper"
            )
        numbers = {s.number for s in self.slots} | {
            part_number(s.number, p.suffix if p.suffix is not None else str(i))
            for s in self.slots
            if s.parts
            for i, p in enumerate(_picks(s), start=1)
        }
        unknown = [n for n in self.paper_page_breaks if n not in numbers]
        if unknown:
            raise UnknownPaperBreak(
                f"{self.source}: paper_page_breaks names {unknown}, "
                "which are not slots of this paper"
            )

    @property
    def total_marks(self) -> int:
        return sum(s.marks for s in self.slots)


# ── driver (manifest → instantiated slots) ────────────────────────────────────


@dataclass
class RenderedSlot:
    slot: PaperSlot
    instruction: str
    display_math: str
    memo_steps: list[str]
    graph_svg: str | None = None
    generated: bool = False
    auto_marks: int | None = None  # resolved engine-graded marks (None for static)
    mark_warning: str | None = None  # loud when a divergence is left unacknowledged
    warnings: list[str] = field(default_factory=list)
    is_stem: bool = False  # compound shared stem: instruction + diagram, no marks/memo
    memo_svg: str | None = None  # a figure under the memo lines
    # the kind of answer it takes (worksheets.items); None → working space
    response: Taps | Explain | Drawn | Quantity | Placeholder | None = None
    part: str | None = None  # a compound sub-part's key (SubPart.part)

    @property
    def manual_marks(self) -> int:
        """Paper marks with no verifier step behind them — marked by hand. These are
        typically NSC method/setup lines (e.g. 'squared both sides'); our generators
        grade answer-values only, so these fall outside verifier coverage."""
        if self.auto_marks is None:
            return 0
        return self.slot.marks - self.auto_marks


def _picks(slot) -> list[PartPick]:
    """``slot.parts`` with each bare key read as a default ``PartPick``."""
    return [PartPick(p) if isinstance(p, str) else p for p in slot.parts]


def part_number(parent: str, suffix: str) -> str:
    """A sub-part's printed number: ``"4"`` + ``"1"`` → ``"4.1"``, and a lettered
    suffix joins as written, ``"6.2.2"`` + ``"(a)"`` → ``"6.2.2(a)"``."""
    return str(SlotNumber.parse(parent).child(suffix))


def _is_part_of(number: str, parent: str) -> bool:
    return SlotNumber.parse(number).is_part_of(SlotNumber.parse(parent))


def _pick_number(slot, pick: PartPick, position: int) -> str:
    """A picked part's printed number, by its suffix or else its 1-based position
    among the picks."""
    suffix = pick.suffix if pick.suffix is not None else str(position)
    return part_number(slot.number, suffix)


def _shown_parts(slot, source: str, seed: int | None) -> frozenset[str]:
    """The keys of ``slot``'s picks that print their "show that" form at ``seed``."""
    return frozenset(
        pick.key
        for i, pick in enumerate(_picks(slot), start=1)
        if pick.show is not None
        and shows_result(source, _pick_number(slot, pick, i), seed)
    )


def _pick_subparts(slot, subparts, shown: frozenset[str] = frozenset()) -> list:
    """The sub-parts ``slot.parts`` asks for, in its order, each with the pick's
    marks (default: the part's own) and number (default: its 1-based position
    among the picks — a part's own suffix is its default paper's numbering, not
    this one's). A pick in ``shown`` takes its "show that" form, under the pick's own
    key. Raises for a repeated or unknown key, a pick worth no marks, or
    one worth fewer marks than the engine grades."""
    by_key = {sp.part: sp for sp in subparts}
    keys = [p.key for p in _picks(slot)]
    repeated = sorted({k for k in keys if keys.count(k) > 1})
    if repeated:
        raise ValueError(f"slot {slot.number}: parts {repeated} picked more than once")
    forms = [p.show for p in _picks(slot) if p.show is not None]
    unknown = [k for k in keys + forms if k not in by_key]
    if unknown:
        raise ValueError(
            f"slot {slot.number}: {slot.problem_id} has no parts {unknown}; its "
            f"parts are {list(by_key)}"
        )
    picked = []
    for i, pick in enumerate(_picks(slot), start=1):
        sp = by_key[pick.key]
        if pick.key in shown:
            sp = replace(by_key[pick.show], part=pick.key)
        marks = sp.marks if pick.marks is None else pick.marks
        if marks <= 0:
            raise ValueError(
                f"slot {slot.number}: part {pick.key!r} picked for {marks} marks — "
                f"a pick must be worth something"
            )
        if marks < sp.auto_marks:
            raise ValueError(
                f"slot {slot.number}: part {pick.key!r} picked for {marks} marks, "
                f"but the engine grades {sp.auto_marks} of it"
            )
        suffix = pick.suffix if pick.suffix is not None else str(i)
        picked.append(replace(sp, suffix=suffix, marks=marks))
    return picked


def _picked_marks(problem, slot, shown: frozenset[str] = frozenset()) -> int:
    """The canonical total over ``slot``'s picked parts: the marks on the verifier
    steps the engine keeps for them (``select_part_steps``). A picked part with no
    steps — wholly hand-marked — adds nothing. A pick in ``shown`` counts as its
    "show that" form."""
    spec = problem.verifier_spec
    tagged = {s.get("part") for s in (spec if isinstance(spec, list) else [spec])}
    picked = (p.show if p.key in shown else p.key for p in _picks(slot))
    graded = list(dict.fromkeys(k for k in picked if k in tagged))
    if not graded:
        return 0
    return sum(
        int(s.get("marks_possible", 1)) for s in select_part_steps(problem, graded)
    )


def _prices_single_answer(problem, slot, gen_marks: int) -> bool:
    """Whether ``slot.auto_marks`` prices ``problem``'s one graded answer below its
    own total — e.g. a series sum the library grades for 3, asked in a 2-mark slot.
    With one answer there is nothing to cut, so the slot sets what the answer is
    worth. Several answers are a part pick, not a price, and a price is never
    raised. Raises for a single answer priced at nothing."""
    spec = problem.verifier_spec
    if isinstance(spec, list) and len(spec) != 1:
        return False
    if slot.auto_marks == 0:
        raise ValueError(
            f"slot {slot.number}: {slot.problem_id} grades a single answer, which "
            f"auto_marks=0 would price at nothing — leave it off the paper instead"
        )
    return slot.auto_marks < gen_marks


def _expand_compound(
    slot, card, gen_marks: int | None, shown: frozenset[str] = frozenset()
) -> list[RenderedSlot]:
    """Expand one compound (shared-stem) slot into a stem RenderedSlot (instruction +
    diagram, no marks) followed by one RenderedSlot per sub-part, all from the single
    instantiation ``card``. ``slot.parts`` picks which sub-parts appear
    (``_pick_subparts``), those in ``shown`` as their "show that" form; ``gen_marks``
    is then the picked parts' canonical total.
    The honest mark split is enforced across the sub-parts: every sub-part's
    ``auto_marks`` sums to the generator's canonical verifier total (a checkable
    claim about what the engine grades), and the headline ``marks`` sum to the
    slot's declared total — the compound analogue of the per-slot check."""
    subparts = card.subparts
    if slot.parts is not None:
        # a pick may name a paper-only part, another form of one on the card
        subparts = _pick_subparts(slot, subparts + card.paper_parts, shown)
    auto_sum = sum(sp.auto_marks for sp in subparts)
    marks_sum = sum(sp.marks for sp in subparts)
    if gen_marks is not None and auto_sum != gen_marks:
        raise ValueError(
            f"slot {slot.number}: sub-part auto_marks sum {auto_sum} ≠ generator's "
            f"canonical total {gen_marks} ({slot.problem_id}) — the sub-part split is "
            f"a claim about what the engine grades and must match it"
        )
    if marks_sum != slot.marks:
        raise ValueError(
            f"slot {slot.number}: sub-part marks sum {marks_sum} ≠ slot marks "
            f"{slot.marks} ({slot.problem_id}) — the headline total must reconcile"
        )
    picks = {p.key: p for p in _picks(slot)} if slot.parts is not None else {}
    stem = RenderedSlot(
        slot=PaperSlot(slot.number, 0, slot.topic, problem_id=slot.problem_id),
        instruction=card.instruction,
        display_math=card.display_math,
        memo_steps=[],
        graph_svg=card.graph_svg,
        generated=True,
        is_stem=True,
    )
    rendered = [stem]
    for sp in subparts:
        rendered.append(
            RenderedSlot(
                slot=PaperSlot(
                    part_number(slot.number, sp.suffix),
                    sp.marks,
                    slot.topic,
                    problem_id=slot.problem_id,
                    auto_marks=sp.auto_marks,
                    stand_in=getattr(picks.get(sp.part), "stand_in", None)
                    or slot.stand_in,
                ),
                instruction=sp.instruction,
                display_math=sp.display_math,
                memo_steps=retick(
                    sp.memo_steps,
                    getattr(picks.get(sp.part), "hand_ticks", ()),
                    where=f"slot {part_number(slot.number, sp.suffix)}: ",
                ),
                generated=True,
                auto_marks=sp.auto_marks,
                memo_svg=sp.memo_svg,
                response=sp.response,
                part=sp.part,
            )
        )
    return rendered


def build_paper(spec: PaperSpec, *, seed: int | None = None) -> list[RenderedSlot]:
    """Instantiate every slot of *spec*. Generated slots are drawn from the engine
    (fresh per seed); static slots pass through.

    The paper's declared ``marks`` are what the page prints; the generator's own
    ``verifier_spec`` total is the canonical marking scheme — the answer-value marks
    a verifier step covers. A slot reconciles the two via ``auto_marks``:

    - ``auto_marks`` set → it must equal the generator total (a checkable claim
      about verifier coverage); the gap ``marks − auto_marks`` is manual marks (no
      verifier behind them; marked by hand). A wrong claim is a misconfiguration and
      raises (project house rule: loud, never silently reconciled).
    - ``auto_marks`` unset and the generator total already equals ``marks`` → the
      common fully-covered case.
    - ``auto_marks`` unset but the generator total diverges from ``marks`` → an
      *unacknowledged* calibration gap, surfaced as a loud warning for the author
      to resolve (declare ``auto_marks``, or remap the slot)."""
    engine = Engine(registry=InMemoryRegistry(REGISTRY))
    rng = random.Random(seed)
    out: list[RenderedSlot] = []
    for slot in spec.slots:
        if slot.problem_id is not None:
            entry = PROBLEMS[slot.problem_id]
            # the paper's syllabus decides how the card prints its numbers
            opts: dict = {"conv": for_curriculum(spec.curriculum)}
            if slot.display is not None:
                opts["display"] = slot.display
            card = _generate_cards(engine, entry, rng, 1, 1, template_kwargs=opts)[0]
            gen_marks = _problem_marks(entry.problem)
            if card.subparts:  # compound (shared stem) → expand into stem + sub-slots
                if slot.auto_marks is not None:
                    raise ValueError(
                        f"slot {slot.number}: auto_marks is meaningless on a compound "
                        f"slot ({slot.problem_id}) — each of its parts declares the "
                        f"marks the engine grades"
                    )
                if slot.hand_ticks:
                    raise ValueError(
                        f"slot {slot.number}: hand_ticks on a compound slot "
                        f"({slot.problem_id}) — a part's PartPick sets its own"
                    )
                shown: frozenset[str] = frozenset()
                if slot.parts is not None:
                    shown = _shown_parts(slot, spec.source, seed)
                    gen_marks = _picked_marks(entry.problem, slot, shown)
                out.extend(_expand_compound(slot, card, gen_marks, shown))
                continue
            if slot.parts is not None:
                raise ValueError(
                    f"slot {slot.number}: {slot.problem_id} is not a compound, so it "
                    f"has no parts to pick"
                )
            warn = None
            if slot.auto_marks is not None:
                if (
                    gen_marks is not None
                    and slot.auto_marks != gen_marks
                    and not _prices_single_answer(entry.problem, slot, gen_marks)
                ):
                    raise ValueError(
                        f"slot {slot.number}: auto_marks {slot.auto_marks} ≠ "
                        f"generator's canonical total {gen_marks} "
                        f"({slot.problem_id}) — auto_marks is a claim about what the "
                        f"engine grades and must match it; fix the declaration or "
                        f"recalibrate the generator"
                    )
                resolved_auto = slot.auto_marks
            else:
                resolved_auto = gen_marks
                if gen_marks is not None and gen_marks != slot.marks:
                    warn = (
                        f"slot {slot.number}: paper marks {slot.marks} ≠ generator "
                        f"marks {gen_marks} ({slot.problem_id}) — declare auto_marks "
                        f"to acknowledge the method-mark gap, or remap the slot"
                    )
            out.append(
                RenderedSlot(
                    slot=slot,
                    instruction=card.instruction,
                    display_math=card.display_math,
                    memo_steps=retick(
                        card.worked_steps,
                        slot.hand_ticks,
                        where=f"slot {slot.number}: ",
                    ),
                    graph_svg=card.graph_svg,
                    generated=True,
                    auto_marks=resolved_auto,
                    memo_svg=card.memo_svg,
                    response=card.response,
                    mark_warning=warn,
                    warnings=[warn] if warn else [],
                )
            )
        else:
            s = slot.static
            assert s is not None
            if isinstance(s, Placeholder):  # held in place: nothing to ask yet
                out.append(
                    RenderedSlot(
                        slot=slot,
                        instruction=s.instruction(),
                        display_math="",
                        memo_steps=s.memo_lines(),
                        response=s,
                    )
                )
                continue
            if isinstance(s, StaticPool):  # rotate which fixed variant this seed gets
                s = s.choose(rng)
            out.append(
                RenderedSlot(
                    slot=slot,
                    instruction=s.instruction,
                    display_math=s.display_math,
                    memo_steps=s.memo_at(slot.marks),
                    graph_svg=s.figure_svg or None,
                    generated=False,
                )
            )
    return out


# ── renderer ──────────────────────────────────────────────────────────────────

_PAPER_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
/* the page's colours, named once: the screen's dark theme redefines them */
:root { --ink: #1a1a1a; --ink-on: #fff; --desk: #e8e8e8; --sheet: #fff;
        --muted: #555; --faint: #666; --tab-ink: #333; --rule-strong: #999;
        --rule: #ccc; --rule-soft: #ddd; --rule-faint: #e3e3e3; --rule-memo: #eee;
        --tint: #fafafa; --shadow: rgba(0,0,0,.15);
        --badge-bg: #fef3c7; --badge-ink: #92400e; --tick: #15803d;
        --quiet: #767676; }
body { font-family: Georgia, 'Times New Roman', serif; color: var(--ink);
       background: var(--desk); }

/* screen: a readable centred column — not a fake A4 sheet */
.doc { max-width: 210mm; margin: 8mm auto 24mm; padding: 14mm 16mm 20mm;
       background: var(--sheet); box-shadow: 0 1px 4px var(--shadow); }
.paper-header { text-align: center; border-bottom: 2px solid var(--ink);
                padding-bottom: 6px; margin-bottom: 4mm; }
.paper-title { margin: 0; font-size: 15pt; font-weight: bold; letter-spacing: .3px; }
.paper-sub { font-size: 9.5pt; color: var(--muted); margin-top: 2px; }
.disclaimer { font-size: 8pt; font-style: italic; color: var(--faint);
              text-align: center; border: 1px solid var(--rule-soft);
              background: var(--tint); padding: 4px 8px; margin-bottom: 6mm; }
/* printed paper ID (+ a name line on the student copy): matches a paper to its
   memo in a class set and regenerates it via --seed */
.paper-meta { display: flex; align-items: baseline; gap: 6mm; margin-top: 3mm;
              font-size: 10pt; text-align: left; }
.name-line { display: inline-block; width: 75mm;
              border-bottom: 1px solid var(--ink); }
.paper-id { margin-left: auto; font-weight: bold; letter-spacing: .5px; }

/* notebook tabs (screen only); with JS off the tabs are plain jump links and
   every question stays visible — i.e. it degrades to continuous scroll */
.qnav { position: sticky; top: 0; z-index: 5; display: flex; flex-wrap: wrap;
        gap: 4px; padding: 6px 10px; background: var(--sheet);
        border-bottom: 1px solid var(--rule); }
.qnav a { font-family: 'Segoe UI', system-ui, sans-serif; font-size: 9.5pt;
          text-decoration: none; color: var(--tab-ink); padding: 3px 10px;
          border: 1px solid var(--rule); border-radius: 4px; }
.qnav a.active { background: var(--ink); color: var(--ink-on);
                 border-color: var(--ink); }
/* on a phone the tabs are one dropdown (added by the tabs script), not two rows */
.qnav select { display: none; font: 11pt 'Segoe UI', system-ui, sans-serif;
               padding: 4px 8px; border: 1px solid var(--rule); border-radius: 4px;
               background: var(--sheet); color: var(--ink); }
/* a long paper (more questions than fit one row of tabs): previous, the dropdown
   and next, then Memo, at every width */
.qnav.long.has-select a[data-target^="q"] { display: none; }
.qnav.long { align-items: center; }
.qnav.long.has-select select { display: block; order: -2; }
/* beside the tab-sized buttons, the dropdown is tab-sized too (a phone keeps its
   larger one) */
@media screen and (min-width: 561px) {
    .qnav.long select { font-size: 9.5pt; padding: 3px 6px; }
}
.qnav-step { order: -3; font: 9.5pt 'Segoe UI', system-ui, sans-serif;
             padding: 3px 10px; border: 1px solid var(--rule); border-radius: 4px;
             background: var(--sheet); color: var(--tab-ink); cursor: pointer; }
.qnav-step.next { order: -1; }
.qnav-step:disabled { opacity: .4; cursor: default; }
body.tabbed .qsection { display: none; }
body.tabbed .qsection.active { display: block; }
/* a memo line's number, back to its question (the tabs script makes it a link) */
.memo-num.jump { cursor: pointer; text-decoration: underline dotted;
                 text-underline-offset: 2px; }
/* a question's own memo, under it on its tab (the tabs script adds both) */
.q-memo-toggle { display: block; margin: 5mm 0 0 auto; padding: 4px 12px;
                 border: 1px solid var(--rule); border-radius: 4px;
                 background: var(--sheet); color: var(--muted);
                 font: 500 9.5pt system-ui, -apple-system, 'Segoe UI', sans-serif;
                 cursor: pointer; }
.q-memo-toggle:hover { border-color: var(--rule-strong); color: var(--ink); }
.q-memo { margin-top: 3mm; border-top: 2px solid var(--ink); padding-top: 2mm; }
.q-memo[hidden] { display: none; }
.q-memo-head { font-weight: bold; font-size: 10.5pt; margin-bottom: 2mm; }

.qsection { margin-bottom: 8mm; }
.q-head { display: flex; justify-content: space-between; align-items: baseline;
          border-bottom: 1px solid var(--rule-strong); padding-bottom: 2px;
          margin-bottom: 4mm; }
.q-title { font-size: 12pt; font-weight: bold; letter-spacing: .5px; }
.q-marks { font-size: 10pt; font-weight: bold; }

/* slots: number/marks absolutely placed so the block is a clean fragmentation
   unit (grid/flex children are unreliable across page breaks in Chrome) */
.slot { position: relative; padding: 3mm 14mm 3mm 17mm; }
.slot + .slot { border-top: 1px solid var(--rule-faint); }
.slot.depth-3 { margin-left: 7mm; }
.slot-num { position: absolute; left: 0; top: 3mm; font-weight: bold;
            font-size: 10.5pt; white-space: nowrap; }
.slot-marks { position: absolute; right: 0; top: 3mm; font-size: 10pt;
              white-space: nowrap; }
.slot-instruction { font-size: 10.5pt; line-height: 1.35; }
.slot-instruction ul { margin: 1mm 0 2mm; padding-left: 1.4em; }
.slot-eq { margin: 1.5mm 0; }
/* centre figures in the column: inline SVGs (geometry) via text-align, block SVGs
   (the Cartesian plots carry an inline display:block) via auto side-margins. */
.slot-graph { margin: 1.5mm 0; text-align: center; }
.slot-graph svg { margin-inline: auto; }
.work-space { border-bottom: 1px dotted var(--rule); }
/* an explain item (worksheets.items): ruled lines to write on, a text box on
   screen; its memo lists the points with a box each to tick (the site's
   explain.js turns the boxes into checkboxes) */
.explain { margin: 2mm 0 1mm; }
.explain-lines { height: calc(var(--lines) * 8mm);
                 background: repeating-linear-gradient(to bottom,
                     transparent 0 calc(8mm - 1px), var(--rule) calc(8mm - 1px) 8mm); }
.explain-text { display: none; }
/* a drawn item (worksheets.items): how to answer it, said on screen only */
.drawn-how { display: none; }
.ex-pt::before { content: "\25A1"; margin-right: 0.4em; }
.ex-pt.ex-live::before { content: none; }
.ex-pt input { margin: 0 0.5em 0 0; vertical-align: -2px; }
.memo-steps > .ml.quiet:has(.ex-pt) { color: var(--ink); }

/* a tap item (worksheets.items): each blank's words, then its options, tapped on
   screen (the site's taps.js). On paper a one-answer blank is a line to write on
   and its options are left off; a pick-every blank keeps them, to circle */
.taps { margin: 2mm 0 1mm; }
.tap-row + .tap-row { margin-top: 3mm; }
.tap-words { font-size: 10.5pt; line-height: 1.35; margin-bottom: 1.5mm; }
.tap-gap { display: inline-block; min-width: 26mm; min-height: 1.2em;
           border-bottom: 1px solid var(--ink); vertical-align: baseline;
           text-align: center; font-weight: bold; }
.tap-opts { display: flex; flex-wrap: wrap; align-items: center; gap: 5px 6px; }
.tap-how { font-size: 9pt; font-style: italic; color: var(--muted);
           margin-right: 2px; }
.tap-line { display: none; }
.tap-opt { font: 10pt Georgia, 'Times New Roman', serif; color: var(--ink);
           background: var(--sheet); border: 1px solid var(--rule-strong);
           border-radius: 999px; padding: 3px 11px; }

/* a quantity item (worksheets.items): the number, in a box on screen (the site's
   quantity.js) and on a blank on paper, and its unit, tapped or written */
.quantity { margin: 2mm 0 1mm; font-size: 10.5pt; }
.qty-line { margin-bottom: 1.5mm; }
.qty-gap { display: inline-block; min-width: 40mm; height: 1.2em; margin-right: 4mm;
           border-bottom: 1px solid var(--ink); vertical-align: baseline; }
.qty-print .qty-gap { min-width: 20mm; }
.qty-note { font-size: 9.5pt; color: var(--muted); margin-top: 1.5mm; }

.memo h2 { font-size: 13pt; border-bottom: 2px solid var(--ink); padding-bottom: 3px;
           margin-bottom: 4mm; }
.memo-row { position: relative; padding: 1.5mm 34mm 1.5mm 17mm;
            border-bottom: 1px solid var(--rule-memo); }
.memo-num { position: absolute; left: 0; top: 1.5mm; font-weight: bold;
            font-size: 10pt; }
.memo-steps { font-size: 10pt; line-height: 1.6; }
/* a step wider than its column (e.g. a long \\text{} that math won't wrap) scrolls
   inside its own box rather than bleeding right under the marks/badges gutter.
   overflow-y is pinned to visible-via-clip: setting only overflow-x:auto would let
   CSS coerce overflow-y to auto, and MathJax's few px of extra height would then
   raise a spurious vertical scrollbar on every line. */
.memo-steps > div { margin: .5mm 0; overflow-x: auto; overflow-y: hidden; }
/* a filled diagram under the memo lines: whole, never scrolled */
.memo-steps > .memo-figure { margin: 1.5mm 0; overflow: visible; }
/* where the marks are earned: a tick per mark right after the line that earns it,
   kept in view when a long line scrolls (the line's body scrolls, not the tick);
   a line that earns nothing is fine to write, so it is shown quieter */
.memo-steps > .ml { display: flex; align-items: baseline; overflow: visible; }
.ml-body { min-width: 0; overflow-x: auto; overflow-y: hidden; }
.mt { color: var(--tick); }
/* memo prose lifted out of the maths to wrap (generate._lift_prose), in KaTeX's
   text font and size so it reads as the \\text{} it was */
.mprose { font-family: KaTeX_Main, Georgia, serif; font-size: 1.21em;
          line-height: 1.2; }
/* and the maths between: each piece whole, the line breaking only in the prose */
.mmath { white-space: nowrap; }
/* the memo's own size and a tight line: the symbol font's taller line box at
   11pt made every ticked line taller, a page per memo in print */
.ml-ticks { flex: none; margin-left: 2mm; color: var(--tick); font-size: 10pt;
            line-height: 1;
            font-family: 'Segoe UI Symbol', 'DejaVu Sans', system-ui, sans-serif;
            letter-spacing: 1px; }
.memo-steps > .ml.quiet { color: var(--quiet); }
.memo-qtotal { text-align: right; font-weight: bold; font-size: 10pt;
               padding: 1mm 0 3mm; }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden;
           clip: rect(0 0 0 0); white-space: nowrap; }
.memo-meta { position: absolute; right: 0; top: 1.5mm; white-space: nowrap; }
.memo-marks { font-weight: bold; font-size: 9.5pt; }
.memo-badge { font-size: 7.5pt; text-transform: uppercase; letter-spacing: .5px;
              padding: 1px 4px; border-radius: 3px; margin-left: 2mm; }
.memo-badge.static { background: var(--badge-bg); color: var(--badge-ink); }

/* a screen narrower than the A4 sheet (a phone, upright or on its side, or a small
   tablet): a diagram, in a question or under its memo lines, shrinks to the column */
@media screen and (max-width: 210mm) {
    :is(.slot-graph, .memo-figure) svg { max-width: 100%; height: auto; }
}
/* a phone: the column is the screen, without the margins and gutters an A4 page
   needs. Screen only, so print and PDF are unchanged. */
@media screen and (max-width: 560px) {
    .doc { margin: 0 0 12mm; padding: 5mm 4mm 12mm; box-shadow: none; }
    .name-line { width: 28mm; }
    .paper-id { white-space: nowrap; }
    .slot { padding: 2.5mm 9mm 2.5mm 11mm; }
    .slot.depth-3 { margin-left: 3mm; }
    /* a display wider than the column (a data table: maths won't wrap an array)
       scrolls in its own box, as a memo step does, rather than widening the page */
    .slot-eq { overflow-x: auto; overflow-y: hidden; }
    /* the gutter holds the marks; a badge beside them needs the wider one */
    .memo-row { padding: 1.5mm 11mm 1.5mm 11mm; }
    .memo-row:has(.memo-badge) { padding-right: 20mm; }
    .qnav.has-select a { display: none; }
    .qnav.has-select select { display: block; }
    /* the bar stays one row: on a phone the dropdown alone switches questions */
    .qnav-step { display: none; }
    /* left, clear of the site's corner button */
    .q-memo-toggle { margin-left: 0; }
}
/* a finger: a question's memo button a 44px target. The tab bar sticks to the top,
   so its tabs are drawn at 36px, reaching the rest with an
   invisible margin. */
@media screen and (pointer: coarse) {
    .qnav select { min-height: 44px; }
    .qnav-step { min-height: 44px; min-width: 44px; }
    .qnav a { position: relative; display: inline-flex; align-items: center;
              min-height: 36px; }
    .qnav a::after { content: ""; position: absolute; inset: -5px -2px; }
    .q-memo-toggle { min-height: 44px; padding: 4px 16px; }
}

/* an explain item, on screen: write in the box; once the memo is open, tick the
   points made (the whole line is the target) */
@media screen {
    .explain-lines { display: none; }
    .explain-text { display: block; width: 100%; box-sizing: border-box;
                    font: 10.5pt/1.5 Georgia, 'Times New Roman', serif;
                    color: var(--ink); background: var(--sheet);
                    border: 1px solid var(--rule-strong); border-radius: 4px;
                    padding: 6px 8px; resize: vertical; }
    .ex-pt input { width: 18px; height: 18px; vertical-align: -3px;
                   cursor: pointer; }
    .ml:has(.ex-live) { cursor: pointer; }
    .drawn-how { display: block; margin: 2mm 0 1mm; font-size: 10pt;
                 color: var(--muted); }
}
@media screen and (pointer: coarse) {
    .explain-text { font-size: 16px; }
    .ml:has(.ex-live) { min-height: 44px; align-items: center; }
}

/* a quantity, on screen: the number typed, right or wrong once the memo is open */
@media screen {
    .qty-line > .qty-gap, .qty-print { display: none; }
    .qty-number { font: 10.5pt Georgia, 'Times New Roman', serif; width: 11em;
                  min-height: 34px; color: var(--ink); background: var(--sheet);
                  border: 1px solid var(--rule-strong); border-radius: 4px;
                  padding: 3px 8px; }
    .qty-number.qty-right { box-shadow: 0 0 0 2px var(--tick); }
    .qty-number.qty-wrong { box-shadow: 0 0 0 2px var(--alert-line, #b91c1c); }
    .qty-line label:has(.qty-right)::after { content: " \\2713"; color: var(--tick); }
    .qty-line label:has(.qty-wrong)::after { content: " \\2717";
                                             color: var(--alert-line, #b91c1c); }
}
@media screen and (pointer: coarse) {
    .qty-number { min-height: 44px; font-size: 16px; }
}

/* the taps, on screen: a button each, pressed when picked; once the memo is open
   each pick says whether it was right (a mark, not only a colour) */
@media screen {
    .tap-opt { cursor: pointer; min-height: 34px; }
    .tap-opt:hover { border-color: var(--ink); }
    .tap-opt[aria-pressed="true"] { background: var(--ink); color: var(--ink-on);
                                     border-color: var(--ink); }
    .tap-opt.tap-right { box-shadow: 0 0 0 2px var(--tick); }
    .tap-opt.tap-wrong { box-shadow: 0 0 0 2px var(--alert-line, #b91c1c);
                         text-decoration: line-through; }
    .tap-opt.tap-missed { border: 2px dashed var(--tick); }
    .tap-opt.tap-right::after { content: " \\2713"; }
    .tap-opt.tap-wrong::after { content: " \\2717"; }
}
@media screen and (pointer: coarse) {
    .tap-opt { min-height: 44px; padding: 4px 14px; }
}

/* print / PDF: native paged media owns the breaks — one question per page,
   slots kept whole. No height estimation, no clipping. */
@media print {
    body { background: #fff; }
    .qnav { display: none; }
    .doc { max-width: none; margin: 0; padding: 0; box-shadow: none; }
    body.tabbed .qsection { display: block; }
    .qsection { margin-bottom: 0; break-before: page; }
    .qsection:first-of-type { break-before: avoid; }
    .slot, .memo-row { break-inside: avoid; }
    /* print doesn't scroll, and a scrolling flex item's synthesized baseline made
       each ticked line taller; the total rides up into its last row's bottom
       space rather than taking a line of its own. Without both, most memos ran
       a page longer than PRINTED_PAGES (2026-12-15). */
    .ml-body { overflow: visible; }
    .memo-qtotal { break-before: avoid; margin-top: -1.6em; padding: 0;
                   line-height: 1.6; }
    .memo-num.jump { text-decoration: none; }
    .q-memo-toggle, .q-memo { display: none; }
    .memo-row.memo-break, .slot.page-break { break-before: page; }
    .tap-row[data-multi="0"] .tap-opts { display: none; }
    .quantity .tap-opts, .qty-number, .qty-note { display: none; }
    .tap-line { display: block; width: 70mm; height: 8mm;
                border-bottom: 1px solid var(--ink); }
    @page { size: A4; margin: 18mm 16mm; }
}
"""

# The screen's dark theme: the page's colours, and those of the site's add-ons
# (self-marking, the report form, the clock), redefined. It follows the reader's
# system unless they have picked a theme (data-theme on <html>, which the site sets).
# Screen only, so print and PDF stay as they are.
_DARK_TOKENS = """
    color-scheme: dark;
    --ink: #e5e5e5; --ink-on: #141414; --desk: #0e1013; --sheet: #1a1d22;
    --muted: #a8a8a8; --faint: #9c9c9c; --tab-ink: #d4d4d4; --rule-strong: #6b7280;
    --rule: #4b5160; --rule-soft: #3d424b; --rule-faint: #2d3139; --rule-memo: #2a2e35;
    --tint: #21252b; --shadow: rgba(0,0,0,.5);
    --badge-bg: #4a3712; --badge-ink: #fcd34d; --tick: #4ade80; --quiet: #8f949c;
    --ui-line: #475569; --ui-tint: #20262f; --ui-muted: #cbd5e1;
    --ui-line-strong: #64748b; --ui-faint: #94a3b8; --ui-hover: #cbd5e1;
    --alert-bg: #3a1618; --alert-line: #7f1d1d; --alert-ink: #fca5a5;
"""
_PAPER_CSS += f"""
@media screen and (prefers-color-scheme: dark) {{
    :root:not([data-theme="light"]) {{{_DARK_TOKENS}}}
}}
@media screen {{
    :root[data-theme="dark"] {{{_DARK_TOKENS}}}
    /* figures keep their own (printed) colours, on a light card of their own */
    :root[data-theme="dark"] :is(.slot-graph, .memo-figure) svg {{
        background: #fff; border-radius: 4px; box-shadow: 0 0 0 5px #fff; }}
}}
@media screen and (prefers-color-scheme: dark) {{
    :root:not([data-theme="light"]) :is(.slot-graph, .memo-figure) svg {{
        background: #fff; border-radius: 4px; box-shadow: 0 0 0 5px #fff; }}
}}
"""


# Compact page geometry, in mm: A5, and its margins as (top, right, bottom, left).
# The wide right margin is the student's notes column; the text column is the rest.
_COMPACT_PAGE_WIDTH_MM = 148
_COMPACT_MARGINS_MM = (14, 38, 16, 12)


def _compact_print_css(seed: int) -> str:
    """Print rules for the compact student copy: an A5 booklet page.

    No inline work space (answers go in a separate answer book); each question
    still starts a new page. A wide blank right margin carries the student's own
    notes. It sits on the same side of every page because the printer places the
    pages two-up in reading order (1|2, 3|4, …), not as a folded booklet. A footer on
    every page carries the paper ID and page number. Every rule is print-only: the
    screen and tabbed views are untouched.
    """
    top, right, bottom, left = _COMPACT_MARGINS_MM
    return f"""
@media print {{
    .work-space {{ display: none; }}
    .name-line {{ width: 45mm; }}
    .paper-id {{ white-space: nowrap; }}
    .slot {{ padding: 2.5mm 10mm 2.5mm 11mm; }}
    :is(.slot-graph, .memo-figure) svg {{ max-width: 100%; height: auto; }}
    @page {{
        size: A5;
        margin: {top}mm {right}mm {bottom}mm {left}mm;
        @bottom-center {{
            content: "{_paper_id(seed)} · page " counter(page) " of " counter(pages);
            font: 8pt Georgia, 'Times New Roman', serif; color: #666;
        }}
    }}
}}
"""


# Screen-only progressive enhancement: turn the question list into notebook tabs.
# With JS disabled (or under a CSP that blocks it) the body never gets `.tabbed`,
# so every .qsection stays visible and the page is a plain vertical scroll.
_TABS_JS = """
<script>
(function () {
  var nav = document.querySelector('.qnav');
  var secs = Array.prototype.slice.call(document.querySelectorAll('.qsection'));
  if (!nav || !secs.length) return;
  var links = Array.prototype.slice.call(nav.querySelectorAll('a'));
  document.body.classList.add('tabbed');
  // the same tabs as one dropdown, which a narrow screen shows instead of the row
  var pick = document.createElement('select');
  pick.setAttribute('aria-label', 'Question');
  links.forEach(function (a) {
    var o = document.createElement('option');
    o.value = a.getAttribute('data-target');
    o.textContent = a.textContent.replace(/^Q/, 'Question ');
    pick.appendChild(o);
  });
  pick.addEventListener('change', function () { show(pick.value); });
  nav.appendChild(pick);
  nav.classList.add('has-select');
  // a long paper steps through its questions either side of the dropdown
  var steps = null;
  if (nav.classList.contains('long')) {
    steps = [['prev', '\u2039', 'Previous question', -1],
             ['next', '\u203a', 'Next question', 1]].map(function (d) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'qnav-step ' + d[0];
      b.textContent = d[1];
      b.setAttribute('aria-label', d[2]);
      b.addEventListener('click', function () {
        var i = secs.map(function (s) { return s.id; }).indexOf(current) + d[3];
        if (i >= 0 && i < secs.length) show(secs[i].id);
      });
      nav.appendChild(b);
      return b;
    });
  }
  var current = null;
  // Each question's own memo lines, shown under it on its tab when asked for. The
  // lines are moved there, not copied, so the question and the Memo tab share one
  // set (self-marking's buttons with them), and they go home to the memo whenever
  // the tab changes or the page is printed: the full memo is always whole.
  var memoBox = document.querySelector('#memo .memo');
  var inline = {};
  function lend(q) {
    q.rows.forEach(function (r) { q.box.appendChild(r); });
  }
  function homeAll() {
    Object.keys(inline).forEach(function (head) {
      var q = inline[head];
      q.rows.forEach(function (r) { memoBox.insertBefore(r, q.home); });
    });
  }
  if (memoBox) secs.forEach(function (sec) {
    if (sec.id.charAt(0) !== 'q') return;
    var head = sec.id.slice(1);
    var rows = Array.prototype.filter.call(
      memoBox.querySelectorAll('.memo-row'),
      function (r) { return r.dataset.q === head; }
    );
    if (!rows.length) return;
    // the question's total goes with its lines
    var total = memoBox.querySelector('.memo-qtotal[data-q="' + head + '"]');
    if (total) rows.push(total);
    var q = {rows: rows, open: false, home: document.createComment('Q' + head)};
    memoBox.insertBefore(q.home, rows[0]);
    q.button = document.createElement('button');
    q.button.type = 'button';
    q.button.className = 'q-memo-toggle';
    q.box = document.createElement('div');
    q.box.className = 'memo q-memo';
    q.box.id = 'q-memo-' + head;
    q.box.hidden = true;
    q.button.setAttribute('aria-controls', q.box.id);
    var title = document.createElement('div');
    title.className = 'q-memo-head';
    title.textContent = 'Memo for question ' + head;
    q.box.appendChild(title);
    function draw() {
      q.button.textContent = (q.open ? 'Hide' : 'Show') + ' the memo for Q' + head;
      q.button.setAttribute('aria-expanded', String(q.open));
    }
    q.button.addEventListener('click', function () {
      q.open = !q.open;
      q.box.hidden = !q.open;
      if (q.open) lend(q); else homeAll();
      draw();
      reachable();
    });
    draw();
    sec.appendChild(q.button);
    sec.appendChild(q.box);
    inline[head] = q;
  });
  window.addEventListener('beforeprint', homeAll);
  window.addEventListener('afterprint', function () { show(current, null, true); });
  // the top of *el* just under the sticky tab bar
  function scrollToEl(el) {
    var top = el.getBoundingClientRect().top + window.scrollY;
    window.scrollTo(0, Math.max(0, top - nav.offsetHeight - 8));
  }
  // question 4's first memo line (m4.1, or m4 for a one-part question)
  function memoRowOf(head) {
    var rows = document.querySelectorAll('#memo .memo-row[id]');
    for (var i = 0; i < rows.length; i++) {
      if (rows[i].dataset.q === head) return rows[i];
    }
    return null;
  }
  // *at*: an element in the shown tab to scroll to, rather than its top;
  // *stay*: keep the scroll where it is
  function show(id, at, stay) {
    if (!secs.some(function (s) { return s.id === id; })) id = secs[0].id;
    if (id !== current || stay) homeAll();
    var q = id.charAt(0) === 'q' && inline[id.slice(1)];
    if (q && q.open) lend(q);
    // the Memo tab opens at the question being worked, not at its first line
    if (id === 'memo' && !at && current && current.charAt(0) === 'q') {
      at = memoRowOf(current.slice(1));
    }
    current = id;
    pick.value = id;
    if (steps) {
      var pos = secs.map(function (s) { return s.id; }).indexOf(id);
      steps[0].disabled = pos <= 0;
      steps[1].disabled = pos >= secs.length - 1;
    }
    secs.forEach(function (s) { s.classList.toggle('active', s.id === id); });
    links.forEach(function (a) {
      var on = a.getAttribute('data-target') === id;
      a.classList.toggle('active', on);
      // a screen reader says which tab is showing, as the colour does
      if (on) a.setAttribute('aria-current', 'true');
      else a.removeAttribute('aria-current');
    });
    reachable();
    if (stay) return;
    if (at) scrollToEl(at); else window.scrollTo(0, 0);
  }
  links.forEach(function (a) {
    a.addEventListener('click', function (e) {
      e.preventDefault();
      show(a.getAttribute('data-target'));
    });
  });
  // a memo line's number goes back to its part of the question, where the
  // question is on the page (not on a memo sent on its own)
  Array.prototype.forEach.call(
    document.querySelectorAll('#memo .memo-num'),
    function (num) {
      var part = num.textContent.trim();
      var sec = document.getElementById('q' + num.closest('.memo-row').dataset.q);
      if (!sec) return;
      var slot = Array.prototype.filter.call(
        sec.querySelectorAll('.slot-num'),
        function (s) { return s.textContent.trim() === part; }
      )[0];
      num.classList.add('jump');
      num.setAttribute('role', 'link');
      num.setAttribute('tabindex', '0');
      num.setAttribute('title', 'Back to question ' + part);
      function go() { show(sec.id, slot && slot.parentNode); }
      num.addEventListener('click', go);
      num.addEventListener('keydown', function (e) {
        if (e.key === 'Enter') go();
      });
    }
  );
  // #q4 opens question 4 at its top, masthead and all; #m4.3 opens the memo at
  // 4.3. Again just after loading: the browser's own jump to the fragment comes
  // after this script, and can come as late as the load event itself.
  function open() {
    var hash = decodeURIComponent((location.hash || '').slice(1));
    // (#memo is the tab, not a line)
    var row = document.getElementById(hash);
    if (!row || !row.classList.contains('memo-row')) row = null;
    if (row) show('memo', row); else show(hash || secs[0].id);
  }
  open();
  window.addEventListener('load', function () { setTimeout(open); });
  window.addEventListener('hashchange', open);
  window.addEventListener('resize', reachable);
  // A memo line or a display too wide for the screen (a phone) scrolls sideways,
  // which a keyboard can only do once it takes focus: the ones that overflow do, and
  // only those, so the rest add no stops. Measured on the tab showing (a hidden one
  // has no width), so again on each tab change and resize.
  function reachable() {
    var lines = document.querySelectorAll(
      '.memo-steps > div:not(.ml), .ml-body, .slot-eq');
    for (var i = 0; i < lines.length; i++) {
      var e = lines[i];
      if (e.scrollWidth > e.clientWidth) e.tabIndex = 0;
      else e.removeAttribute('tabindex');
    }
  }
})();
</script>
"""


def _slot_html(rs: RenderedSlot, *, page_break: bool = False) -> str:
    # one more than the levels below the question, capped at 3, the deepest the CSS
    # indents: NSC's 1.1.1 and its lettered 6.2.2(a) are 3, Cambridge's 14(a)(i) is
    # 3 under its 14(a)'s 2
    depth = min(len(SlotNumber.parse(rs.slot.number).levels) + 1, 3)
    eq = (
        f'<div class="slot-eq">$${_tex_html(rs.display_math)}$$</div>'
        if rs.display_math
        else ""
    )
    graph = f'<div class="slot-graph">{rs.graph_svg}</div>' if rs.graph_svg else ""
    if rs.is_stem:
        # shared stem of a compound question: the narrative + f + diagram, shown once
        # above the sub-parts. No mark allocation and no answer space of its own.
        # A sub-question's stem (5.1) prints its number, so its parts (5.1.1),
        # indented one step, sit under it; a whole question's (4) is the heading.
        num = (
            f'<span class="slot-num">{rs.slot.number}</span>'
            if "." in rs.slot.number
            else ""
        )
        return (
            f'<div class="slot stem depth-{depth}">{num}'
            f'<div class="slot-content">'
            f'<div class="slot-instruction">{rs.instruction}</div>'
            f"{eq}{graph}"
            f"</div></div>"
        )
    answer = ""
    if rs.response is None or isinstance(rs.response, Quantity):  # worked out
        h = _working_height_mm(rs.slot.marks)
        answer = f'<div class="work-space" style="height:{h}mm"></div>'
    if rs.response is not None:  # an item kind lays out its own answer
        answer += rs.response.question_html(rs.slot.number)
    return (
        f'<div class="slot depth-{depth}{" page-break" if page_break else ""}">'
        f'<span class="slot-num">{rs.slot.number}</span>'
        f'<div class="slot-content">'
        f'<div class="slot-instruction">{rs.instruction}</div>'
        f"{eq}{graph}"
        f"{answer}"
        f"</div>"
        f'<span class="slot-marks">({rs.slot.marks})</span>'
        f"</div>"
    )


def _memo_row_html(
    rs: RenderedSlot, *, page_break: bool = False, anchor: bool = False
) -> str:
    if is_ticked(rs.memo_steps):
        steps = "".join(_ticked_line_html(s) for s in rs.memo_steps)
    else:
        steps = "".join(f"<div>{_memo_step_html(s)}</div>" for s in rs.memo_steps)
    if rs.memo_svg:
        steps += f'<div class="memo-figure">{rs.memo_svg}</div>'
    # The engine's auto/manual split is deliberately *not* published. It describes
    # our grader rather than the reader's marking — nobody marking a paper can act
    # on "3 auto, 3 manual" — and worse, ``auto`` overstates what was actually
    # verified wherever SymPy does the work on construction rather than the student
    # (trig_simplify_reduce at P2 5.2 is the known case: its 3 engine marks are
    # awarded for a reduction the parser performs). The split still governs the
    # paper internally and is still reconciled per slot; it is just not a claim to
    # put in front of a reader until per-line marks make it true.
    #
    # ``static`` stays: that one is a fact about the reader's own copy — this
    # question is the same on every paper — not a claim about the engine.
    badges = "" if rs.generated else '<span class="memo-badge static">static</span>'
    # m4.3: where the Memo tab opens from question 4, and a link into the memo
    row_id = f' id="m{rs.slot.number}"' if anchor else ""
    # the question the line belongs to, for the page's scripts: "5" of "5(a)", so
    # nothing on the page splits a number by hand
    question = question_of(rs.slot.number)
    # what the page marks an item kind with (the answers a tap item accepts)
    marking = rs.response.memo_attr() if rs.response is not None else ""
    return (
        f'<div class="memo-row{" memo-break" if page_break else ""}"{row_id}'
        f' data-q="{question}"{marking}>'
        f'<span class="memo-num">{rs.slot.number}</span>'
        f'<div class="memo-steps">{steps}</div>'
        f'<span class="memo-meta">'
        f'<span class="memo-marks">[{rs.slot.marks}]</span>'
        f"{badges}"
        f"</span>"
        f"</div>"
    )


def _ticked_line_html(line: str) -> str:
    """One memo line of a ticked slot: a ✓ per mark it earns, after it; a line
    that earns nothing is marked quiet."""
    n = sum(line_ticks(line))
    at = getattr(line, "at", ())
    body = f'<span class="ml-body">{_memo_step_html(_with_term_ticks(line))}</span>'
    if not n:
        return f'<div class="ml quiet">{body}</div>'
    label = f"{n} mark" + ("" if n == 1 else "s")
    rest = n - sum(e + h for _, e, h in at)  # ticks no term carries: at the end
    return (
        f'<div class="ml earns">{body}<span class="ml-ticks">'
        f'<span class="sr-only">{label}</span>'
        f'<span aria-hidden="true">{"✓" * rest}</span></span></div>'
    )


_TERM_TICK_TEX = r"\htmlClass{mt}{\,%s}"  # KaTeX trusts exactly this (prerender.ts)


def _with_term_ticks(line: str) -> str:
    """``line``'s text with a ✓ per tick straight after each term that earns it
    (``MemoLine.at``): inside the maths where the term is maths, as text in a
    line's prose. A line with no term ticks comes back as it is."""
    at = getattr(line, "at", ())
    if not at:
        return line
    text, out, prev = str(line), [], 0
    bare = "$" not in text  # a bare-LaTeX line is maths throughout
    for offset, e, h in at:
        out.append(text[prev:offset])
        if bare or text[:offset].count("$") % 2:
            out.append(_TERM_TICK_TEX % (r"\checkmark" * (e + h)))
        else:
            out.append(
                '<span class="mt" aria-hidden="true">' + "✓" * (e + h) + "</span>"
            )
        prev = offset
    out.append(text[prev:])
    return "".join(out)


def _memo_qtotal_html(head: str, q_marks: int) -> str:
    """The question's total under its last memo line, as a memo prints it."""
    return (
        f'<div class="memo-qtotal" data-q="{head}">'
        f'<span class="sr-only">Question {head} total: </span>[{q_marks}]</div>'
    )


def _qhead_html(head: str, q_marks: int) -> str:
    return (
        f'<div class="q-head">'
        f'<span class="q-title">QUESTION {head}</span>'
        f'<span class="q-marks">[{q_marks}]</span>'
        f"</div>"
    )


def _paper_id(seed: int) -> str:
    """The printed paper ID — the seed, so a paper regenerates with ``--seed``."""
    return f"Paper #{seed:04d}"


# Named in the footer of every printed page, so a copy handed on says where it came
# from and which version it is.
SITE_NAME = "chunkingtools.com"
_FOOTER_FONT = "font: 8pt Georgia, 'Times New Roman', serif; color: #666;"


def _footer_text(title: str, seed: int, copy: str = "paper") -> str:
    """What the foot of a printed page says: which paper, which version of it, and
    the site."""
    whose = _paper_id(seed) if copy == "paper" else f"Memo for paper #{seed:04d}"
    return f"{title} · {whose} · {SITE_NAME}"


def _footer_css(title: str, seed: int, copy: str = "paper", *, page: str = "") -> str:
    """A print rule putting :func:`_footer_text` at the foot of every page; with
    *page*, only on the pages of that named page (one per copy in a class print).

    The footer sits in the page's bottom margin, so it moves nothing on the page and
    the counts in ``PRINTED_PAGES`` hold."""
    text = _footer_text(title, seed, copy).replace("\\", "\\\\").replace('"', '\\"')
    name = f" {page}" if page else ""
    return (
        f"\n@media print {{ @page{name} {{ @bottom-center {{ "
        f'content: "{text}"; {_FOOTER_FONT} }} }} }}\n'
    )


class UnknownPart(LookupError):
    """A part number asked for that is not a markable part of the paper."""


def select_parts(
    rendered: list[RenderedSlot], numbers: list[str]
) -> list[RenderedSlot]:
    """The named parts of a paper, in paper order, with the shared stem of any
    compound question they belong to: a 4.3 asked without 4's graph can't be done.

    Part numbers don't move with the seed, so parts dropped on one student's paper
    name the same questions on any other's.
    """
    if not numbers:
        raise UnknownPart("no parts asked for")
    parts = {rs.slot.number for rs in rendered if not rs.is_stem and rs.slot.marks}
    unknown = [n for n in numbers if n not in parts]
    if unknown:
        raise UnknownPart(f"not a markable part of this paper: {', '.join(unknown)}")
    wanted = set(numbers)

    def keep(rs: RenderedSlot) -> bool:
        if not rs.is_stem:
            return rs.slot.number in wanted
        return any(_is_part_of(n, rs.slot.number) for n in wanted)

    return [rs for rs in rendered if keep(rs)]


def _masthead_html(
    spec: PaperSpec,
    *,
    seed: int | None = None,
    name_line: bool = True,
    sub: str | None = None,
) -> str:
    """Title block. A known *seed* adds the printed paper ID (matching a student's
    paper to its memo in a class set) and, on the student copy, a name line. *sub*
    replaces the line under the title, for a page that is part of the paper."""
    meta = ""
    if seed is not None:
        name = '<span>Name: <span class="name-line"></span></span>' if name_line else ""
        meta = (
            f'<div class="paper-meta">{name}'
            f'<span class="paper-id">{_paper_id(seed)}</span></div>'
        )
    if sub is None:
        sub = f"Practice paper · {spec.total_marks} marks"
    return (
        '<div class="paper-header">'
        f'<h1 class="paper-title">{spec.title}</h1>'
        f'<div class="paper-sub">{sub}</div>'
        f"{meta}"
        "</div>"
        f'<p class="disclaimer">{spec.disclaimer}</p>'
    )


def _question_sections(
    rendered: list[RenderedSlot], page_breaks: tuple[str, ...] = ()
) -> list[tuple[str, str]]:
    """One ``(head, section_html)`` per question, grouping consecutive slots by
    their leading question number ("1" of "1.1.1"). A slot in *page_breaks*
    starts a printed page."""
    groups: list[tuple[str, list[RenderedSlot]]] = []
    for rs in rendered:
        head = question_of(rs.slot.number)
        if not groups or groups[-1][0] != head:
            groups.append((head, []))
        groups[-1][1].append(rs)
    sections: list[tuple[str, str]] = []
    for head, slots in groups:
        q_marks = sum(rs.slot.marks for rs in slots)
        body = "".join(
            _slot_html(rs, page_break=rs.slot.number in page_breaks) for rs in slots
        )
        sections.append(
            (
                head,
                f'<section class="qsection" id="q{head}">'
                f"{_qhead_html(head, q_marks)}{body}</section>",
            )
        )
    return sections


def _memo_section_html(
    rendered: list[RenderedSlot],
    *,
    seed: int | None = None,
    page_breaks: tuple[str, ...] = (),
    anchors: bool = False,
) -> str:
    # the first row of each question in *page_breaks* starts a printed page.
    # *anchors* ids each row by its number: only where one memo is on the page, as
    # the class print stacks several, whose ids would repeat.
    rows, broken = [], set()
    q_marks: dict[str, int] = {}
    for rs in rendered:
        if rs.is_stem:
            continue
        head = question_of(rs.slot.number)
        if q_marks and head not in q_marks:  # the last question ended
            last = next(reversed(q_marks))
            rows.append(_memo_qtotal_html(last, q_marks[last]))
        q_marks[head] = q_marks.get(head, 0) + rs.slot.marks
        first = head in page_breaks and head not in broken
        broken.add(head)
        rows.append(_memo_row_html(rs, page_break=first, anchor=anchors))
    if q_marks:
        last = next(reversed(q_marks))
        rows.append(_memo_qtotal_html(last, q_marks[last]))
    memo_rows = "".join(rows)
    heading = "Marking Memorandum"
    if seed is not None:
        heading += f" — {_paper_id(seed)}"
    return (
        '<section class="qsection" id="memo">'
        f'<div class="memo"><h2>{heading}</h2>'
        f"{memo_rows}</div></section>"
    )


def _html_document(
    title: str, body: str, *, script: str = "", extra_css: str = ""
) -> str:
    """A self-contained page: KaTeX pre-rendered into *body*, fonts inlined.
    *extra_css* is appended after the base stylesheet (e.g. the compact print)."""
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n<head>\n<meta charset="UTF-8">\n'
        f"<title>{title}</title>\n"
        f"{inline_style()}\n"
        f"<style>{_PAPER_CSS}{extra_css}</style>\n"
        "</head>\n<body>\n" + prerender_body(body) + script + "</body>\n</html>\n"
    )


# the most questions a paper shows as a row of tabs; NSC papers have 8 to 12, the
# 0580 Paper 4 has 24
QNAV_TABS_MAX = 12


def render_paper_html(
    spec: PaperSpec,
    rendered: list[RenderedSlot],
    *,
    seed: int | None = None,
    memo: bool = True,
    questions: bool = True,
    sub: str | None = None,
) -> str:
    # One continuous document: masthead, then a section per question, then the
    # memo. Native paged media (print) or the notebook tabs (screen) decide how
    # this flow is chunked — the renderer never estimates a single height.
    # a paper handed out without its memo, or the memo sent on its own afterwards
    if not (memo or questions):
        raise ValueError("a paper page with neither its questions nor its memo")
    sections = _question_sections(rendered, spec.paper_page_breaks) if questions else []
    nav_links = [
        f'<a href="#q{head}" data-target="q{head}">Q{head}</a>' for head, _ in sections
    ]
    if memo:
        nav_links.append('<a href="#memo" data-target="memo">Memo</a>')
    # past a row's worth of questions the tabs give way to a compact switcher
    compact = " long" if len(sections) > QNAV_TABS_MAX else ""
    nav = f'<nav class="qnav{compact}">{"".join(nav_links)}</nav>'
    memo_html = (
        _memo_section_html(
            rendered, seed=seed, page_breaks=spec.memo_page_breaks, anchors=True
        )
        if memo
        else ""
    )
    doc = (
        f'<main class="doc">{_masthead_html(spec, seed=seed, sub=sub)}'
        f"{''.join(html for _, html in sections)}"
        f"{memo_html}</main>"
    )
    footer = _footer_css(spec.title, seed) if seed is not None else ""
    return _html_document(spec.title, nav + doc, script=_TABS_JS, extra_css=footer)


# ── class set (print) ─────────────────────────────────────────────────────────


def _paper_body(
    spec: PaperSpec, rendered: list[RenderedSlot], *, seed: int | None = None
) -> str:
    """The student copy: masthead + questions — no memo, no tabs."""
    sections = "".join(
        html for _, html in _question_sections(rendered, spec.paper_page_breaks)
    )
    return f'<div class="doc">{_masthead_html(spec, seed=seed)}{sections}</div>'


def _memo_body(
    spec: PaperSpec, rendered: list[RenderedSlot], *, seed: int | None = None
) -> str:
    """The marker copy: masthead (no name line) + memo — no questions."""
    return (
        f'<div class="doc">{_masthead_html(spec, seed=seed, name_line=False)}'
        f"{_memo_section_html(rendered, seed=seed, page_breaks=spec.memo_page_breaks)}"
        "</div>"
    )


# ── class print (one page the browser prints) ─────────────────────────────────

# The pages each copy of a paper prints at, on A4 as _PAPER_CSS lays it out. The
# count doesn't move with the seed (a question's working space is sized by its marks,
# not its numbers), nor with the serif a browser puts in for Georgia: it was measured
# the same under Noto Serif, Georgia and Times New Roman. A browser can't pad a
# paper to whole sheets itself, because Chrome ignores ``break-before: right``, so the
# class print pads from this table. tests/test_paper_export.py prints seeds in Chrome
# to keep it true.
PRINTED_PAGES: dict[str, dict[str, int]] = {
    "2025_mj_p1": {"paper": 21, "memo": 5},
    "2025_mj_p2": {"paper": 24, "memo": 4},
    "2026_mj_p1": {"paper": 23, "memo": 7},
    "2026_mj_p2": {"paper": 25, "memo": 7},
    "2025_nov_p1": {"paper": 23, "memo": 7},
    "2025_nov_p2": {"paper": 25, "memo": 7},
    "2024_nov_p1": {"paper": 22, "memo": 7},
    "2023_nov_p1": {"paper": 22, "memo": 7},
    "2024_nov_p2": {"paper": 23, "memo": 7},
    "2023_nov_p2": {"paper": 24, "memo": 6},
    "0580_2025_specimen_p4": {"paper": 28, "memo": 7},
    "0625_2026_mj_p42": {"paper": 13, "memo": 6},
}


class PageCountUnknown(LookupError):
    """A paper has no PRINTED_PAGES entry, so its class print can't be padded."""


# every copy after the first starts a new page; a pad is a page with nothing on it
_CLASS_PRINT_CSS = """
@media print {
    .doc + .doc, .sheet-pad + .doc { break-before: page; }
    .sheet-pad { break-before: page; height: 1px; }
}
@media screen { .sheet-pad { display: none; } }
"""


def render_class_print_html(
    pid: str,
    spec: PaperSpec,
    built: Sequence[tuple[int, list[RenderedSlot]]],
    copy: str,
) -> str:
    """One document holding a copy per student, for the browser to print in one go.

    *copy* is ``"paper"`` (the student copies) or ``"memo"`` (the marker copies).
    Each copy is padded to an even page count, so a double-sided print starts every
    student on a fresh sheet, as the CLI's combined PDFs do.
    """
    make = {"paper": _paper_body, "memo": _memo_body}.get(copy)
    if make is None:
        raise ValueError(f"copy must be 'paper' or 'memo', got {copy!r}")
    if not built:
        raise ValueError("a class print needs at least one seed")
    pages = PRINTED_PAGES.get(pid, {}).get(copy)
    if pages is None:
        raise PageCountUnknown(
            f"{pid}: no printed page count for its {copy} copy in PRINTED_PAGES"
        )
    pad = '<div class="sheet-pad"></div>' * (pages % 2)
    # each copy is a named page of its own, so its footer names its own version
    body = "".join(
        make(spec, rendered, seed=seed).replace(
            '<div class="doc">', f'<div class="doc" style="page: s{seed:04d}">', 1
        )
        + pad
        for seed, rendered in built
    )
    footers = "".join(
        _footer_css(spec.title, s, copy, page=f"s{s:04d}") for s, _ in built
    )
    first, last = built[0][0], built[-1][0]
    title = f"{spec.title} · {copy}s, {_paper_id(first)} to {_paper_id(last)}"
    return _html_document(title, body, extra_css=_CLASS_PRINT_CSS + footers)


def _pdf_pages(pdf: Path) -> int:
    """Page count via poppler's ``pdfinfo``."""
    out = subprocess.run(
        ["pdfinfo", str(pdf)], capture_output=True, text=True, check=True
    ).stdout
    m = re.search(r"^Pages:\s+(\d+)", out, re.MULTILINE)
    if m is None:
        raise RuntimeError(f"pdfinfo reported no page count for {pdf}")
    return int(m.group(1))


def export_class_set(
    spec: PaperSpec,
    seeds: Sequence[int],
    out_dir: Path,
    *,
    jobs: int = 4,
    compact: bool = False,
) -> list[str]:
    """Print a class set: one distinct paper per seed, as student + marker copies.

    Writes ``papers/paper-NNNN.pdf`` and ``memos/memo-NNNN.pdf`` per seed (one file
    per student, e.g. to email) plus the combined ``papers.pdf`` / ``memos.pdf`` to
    print. In the combined files every paper is padded to whole sheets, so a duplex
    print never starts one student's paper on the back of another's (Chrome ignores
    ``break-before: right``, hence per-paper PDFs + ``mutool merge``).

    *compact* prints the student copies as A5 pages (see ``_compact_print_css``) to
    be printed 2 pages per sheet, double-sided: 4 pages per sheet, so each paper
    pads to a multiple of 4. Marker copies stay A4, padded to an even page count.
    Returns the calibration warnings, each prefixed with its paper ID.
    """
    if not seeds:
        raise ValueError("a class set needs at least one seed")
    if len(set(seeds)) != len(seeds):
        raise ValueError(f"class-set seeds must be distinct, got {list(seeds)}")
    for tool, package in (("pdfinfo", "poppler-utils"), ("mutool", "mupdf-tools")):
        if shutil.which(tool) is None:
            raise RuntimeError(
                f"{tool} not found — install {package} to print a class set"
            )

    # instantiate serially (engine work); the per-copy KaTeX + Chrome subprocesses
    # below are what run in parallel
    built = [(seed, build_paper(spec, seed=seed)) for seed in seeds]
    warnings = [
        f"{_paper_id(seed)}: {w}"
        for seed, rendered in built
        for rs in rendered
        for w in rs.warnings
    ]

    out_dir = Path(out_dir)
    (out_dir / "papers").mkdir(parents=True, exist_ok=True)
    (out_dir / "memos").mkdir(parents=True, exist_ok=True)
    inline_style()  # warm the cached KaTeX stylesheet before the pool shares it

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)

        def print_copy(kind: str, seed: int, rendered: list[RenderedSlot]) -> Path:
            # the compact copy has a footer of its own, with page numbers
            css = _footer_css(spec.title, seed, kind)
            if kind == "paper":
                body = _paper_body(spec, rendered, seed=seed)
                if compact:
                    css = _compact_print_css(seed)
            else:
                body = _memo_body(spec, rendered, seed=seed)
            html_path = tmp_dir / f"{kind}-{seed:04d}.html"
            html_path.write_text(
                _html_document(
                    f"{spec.title} · {_paper_id(seed)}", body, extra_css=css
                ),
                encoding="utf-8",
            )
            pdf_path = out_dir / f"{kind}s" / f"{kind}-{seed:04d}.pdf"
            html_to_pdf(html_path, pdf_path)
            return pdf_path

        def blank_page(size: str) -> Path:
            blank_html = tmp_dir / f"blank-{size}.html"
            blank_html.write_text(
                f"<style>@page {{ size: {size}; }}</style>", encoding="utf-8"
            )
            blank = tmp_dir / f"blank-{size}.pdf"
            html_to_pdf(blank_html, blank)
            return blank

        # (blank page, pages per sheet) per copy: a compact paper prints 2 A5 pages
        # per side, duplex → 4 per sheet; everything else prints 1 A4 page per side
        a4 = (blank_page("A4"), 2)
        sheet = {"paper": (blank_page("A5"), 4) if compact else a4, "memo": a4}

        with ThreadPoolExecutor(max_workers=jobs) as pool:
            papers = pool.map(lambda b: print_copy("paper", *b), built)
            memos = pool.map(lambda b: print_copy("memo", *b), built)
            copies = {"paper": list(papers), "memo": list(memos)}

        for kind, pdfs in copies.items():
            blank, per_sheet = sheet[kind]
            parts: list[Path] = []
            for pdf in pdfs:
                parts.append(pdf)
                # pad to whole sheets: the next paper starts on a fresh sheet
                parts.extend([blank] * (-_pdf_pages(pdf) % per_sheet))
            # mutool, not pdfunite: pdfunite (poppler 24.02) writes a broken xref
            # table that readers must repair — a risk for copiers printing from USB
            subprocess.run(
                [
                    "mutool",
                    "merge",
                    "-o",
                    str(out_dir / f"{kind}s.pdf"),
                    *map(str, parts),
                ],
                check=True,
                capture_output=True,
            )
    return warnings


def _print_warnings(warnings: list[str]) -> None:
    if warnings:
        print(f"calibration warnings ({len(warnings)}):")
        for w in warnings:
            print(f"  ! {w}")


# ── 2025 May/June P1 (accumulating, render-free questions) ────────────────────

# The P1 paper is built up one question at a time; the renderer groups slots by
# their leading number, so each question becomes its own block. Mark allocations
# follow the paper skeleton (docs/history/corpus-crosswalk.md). Where a
# generator's own marks differ, build_paper() emits a loud calibration warning —
# a real gap for a scoring-identical product, never silently reconciled.
#
# Q1 — render-free algebra (numbering, margin marks, memo, one resistant
# passthrough at 1.3). Q2 — Sequences & Series, fully addressable (class a/b),
# no plotter needed.
_MJ2025_P1 = PaperSpec(
    title="Mathematics P1 · May/June 2025",
    source="2025 May/June P1",
    slots=(
        # Question 1 — equations & inequalities
        # Fully covered: the question prints ax² + bx + c = 0 and both the
        # factorisation (1) and the two roots (2) are graded. It used to print the
        # factored form and hand-mark a "factorising method line" that the question
        # had already done for the student.
        PaperSlot(
            "1.1.1",
            3,
            "quadratic — factorise, then solve",
            problem_id="quadratic_factor",
        ),
        # auto_marks = the two roots (to 2 dp); the 3rd is the formula-substitution
        # method line, marked by hand. Non-factorisable discriminant forces the
        # formula — a different skill from 1.1.1's factorise (see quadratic_formula).
        PaperSlot(
            "1.1.2",
            3,
            "quadratic — formula",
            problem_id="quadratic_formula",
            auto_marks=2,
        ),
        # auto_marks = simplified power a^x = a^n (1) + exponent x = n (1); the 3rd
        # is the factoring line a^x(a^k+1), marked by hand. (The real 1.1.3 is a
        # common-base factoring solve, not the harder quadratic-in-u substitution —
        # that is exponential_equation, a 1.1.4-type slot. Fidelity audit confirmed
        # this match: exponential_common_base mirrors the real 2^(x+4)+2^x=8704.)
        PaperSlot(
            "1.1.3",
            3,
            "exponential — common-base solve",
            problem_id="exponential_common_base",
            auto_marks=2,
        ),
        # all three marks are graded: the factors earn no tick of their own here
        PaperSlot(
            "1.1.4",
            3,
            "quadratic inequality",
            problem_id="quadratic_inequality",
            hand_ticks=(("factorise", 0),),
        ),
        # auto_marks = candidates (2) + valid (1); the 4th is the squaring-setup
        # method line, marked by hand (documented in surd_equation.py).
        PaperSlot(
            "1.1.5", 4, "surd equation", problem_id="surd_equation", auto_marks=3
        ),
        # auto_marks = x-values (2) + complete pairs (2); the 5th/6th are the
        # substitution-setup method lines, marked by hand (documented in
        # nonlinear_simultaneous.py).
        PaperSlot(
            "1.2",
            6,
            "nonlinear simultaneous",
            problem_id="nonlinear_simultaneous",
            auto_marks=4,
        ),
        # 1.3 was a STATIC proof (the same 8/3 identity every seed) — the one frozen
        # slot in the paper. Now generated: the source's "prove = 8/3" is posed as a
        # gradable "simplify to a constant" over a varying base and exponent offsets
        # (a proof's target value is given, so nothing is left to grade). auto_marks =
        # the simplified value (2); the factor-and-cancel set-up line is hand-marked.
        PaperSlot(
            "1.3",
            3,
            "exponent-algebra — simplify a same-base ratio to a constant",
            problem_id="exponent_simplify_constant",
            auto_marks=2,
        ),
        # Question 2 — sequences & series (arithmetic 2.1, geometric 2.2)
        PaperSlot(
            "2.1.1",
            2,
            "arithmetic — nth-term formula",
            problem_id="arith_seq_nth_term_formula",
        ),
        PaperSlot("2.1.2", 2, "arithmetic — find n", problem_id="arith_seq_find_n"),
        PaperSlot("2.1.3", 3, "arithmetic — series sum", problem_id="arith_series_sum"),
        PaperSlot(
            "2.2.1",
            2,
            "geometric — nth-term formula",
            problem_id="geo_seq_nth_term_formula",
        ),
        PaperSlot("2.2.2", 3, "geometric — find n", problem_id="geo_seq_find_n"),
        PaperSlot(
            "2.2.3", 3, "geometric — finite series", problem_id="geo_series_finite"
        ),
        PaperSlot(
            "2.2.4",
            3,
            "geometric — infinite series",
            problem_id="geo_series_infinite",
        ),
        # Question 3 — quadratic sequences. 3.1 derive Tₙ (generator recalibrated
        # to the NSC 3-mark allocation, fully covered). 3.2 the first-difference →
        # larger-term skill (new generator, 1 + 2 = 3). 3.3 the shift-to-negative
        # range — a half-open interval answer, now graded by the set_solution kind
        # (2 thresholds + interval), so it is live rather than a static passthrough.
        PaperSlot(
            "3.1",
            3,
            "quadratic sequence — general term",
            problem_id="quad_seq_nth_term_formula",
        ),
        PaperSlot(
            "3.2",
            3,
            "quadratic sequence — consecutive-term difference",
            problem_id="quad_seq_consecutive_diff",
        ),
        PaperSlot(
            "3.3",
            3,
            "quadratic sequence — shift-to-negative range",
            problem_id="quad_seq_shift_negative",
        ),
        # Question 4 — hyperbola. The tool's first COMPOUND slot: one f is
        # instantiated once and its six coupled sub-parts (4.1–4.6) are read off a
        # single shared stem + diagram, so 4.6 genuinely uses 4.5's A. The paper
        # layer expands this into a stem slot + six sub-slots; the 15 headline marks
        # split into 9 engine-graded (M, D, t, f≤0 via set_solution, A, AA′) + 6
        # hand-marked method lines.
        PaperSlot(
            "4",
            15,
            "hyperbola — read coupled properties off the equation",
            problem_id="hyperbola_properties",
        ),
        # Question 5 — parabola. A second COMPOUND slot (shared stem: one f, three
        # coupled sub-parts). 5.1 finds f from the turning point + a point; 5.2 the
        # no-real-roots k region; 5.3 reflects f and asks for a *sketch* of the cubic
        # g — a hand-drawn deliverable. The 9 headline marks split into 2 engine-
        # graded (a via 5.1, the k-set via 5.2) + 7 hand-marked (the show-that
        # setup and its given expansion, the discriminant line, and the whole 5.3
        # sketch).
        PaperSlot(
            "5",
            9,
            "parabola — determine the equation, then reflect and sketch",
            problem_id="parabola_properties",
        ),
        # Question 6 — exponential & inverse. A third COMPOUND slot, and the first
        # with TWO functions on one shared stem: an exponential f = p^x + q and a
        # line g = mx + c meeting at A, coupled through the g⁻¹ hook (6.3 reads B off
        # f). All four sub-parts are engine-gradable (no sketch): the 11 headline
        # marks split into 6 engine-graded (p, q, range via set_solution, g's slope +
        # equation, g⁻¹'s equation) + 5 hand-marked method lines.
        PaperSlot(
            "6",
            11,
            "exponential + line + inverse off one shared stem",
            problem_id="exponential_inverse",
        ),
        # Question 7 — finance. Three INDEPENDENT problems (different people /
        # accounts), so three ordinary slots, not a compound: 7.1 effective rate,
        # 7.2 present-value annuity (how many withdrawals — reuses the purpose-built
        # finance_pv_annuity_n), 7.3 lump sum + a deferred monthly annuity. Each is a
        # single numeric answer graded whole (money to the cent), the finance-family
        # convention: generator canonical total = the NSC part marks, no manual split.
        PaperSlot(
            "7.1",
            2,
            "effective annual rate from a nominal rate",
            problem_id="finance_effective_rate",
        ),
        PaperSlot(
            "7.2",
            5,
            "present-value annuity — number of withdrawals",
            problem_id="finance_pv_annuity_n",
        ),
        PaperSlot(
            "7.3",
            6,
            "lump sum + deferred monthly annuity — total at valuation date",
            problem_id="finance_lump_plus_annuity",
        ),
        # Question 8 — calculus: derivatives. Four INDEPENDENT sub-parts (different
        # functions, no shared stem), so four ordinary slots grouped under Q8 by
        # the leading number: 8.1 first principles (quadratic), 8.2.1 plain power
        # rule, 8.2.2 surd × squared-binomial (expand to powers first), 8.3 common
        # tangent to two parabolas (solve a, b). The three differentiations grade
        # their whole answer-value (fully engine-graded); 8.3 grades only the two
        # answers a, b (2 of its 6 marks) — the differentiation + system setup are
        # hand-marked method (auto_marks=2).
        PaperSlot(
            "8.1",
            5,
            "differentiate a quadratic from first principles",
            problem_id="derivative_first_principles",
        ),
        PaperSlot(
            "8.2.1",
            2,
            "differentiate a plain polynomial (power rule)",
            problem_id="derivative_polynomial",
        ),
        PaperSlot(
            "8.2.2",
            4,
            "differentiate a surd × squared-binomial product",
            problem_id="derivative_surd_product",
        ),
        PaperSlot(
            "8.3",
            6,
            "common tangent to two parabolas — solve a and b",
            problem_id="common_tangent_parabolas",
            auto_marks=2,
        ),
        # Question 9 — cubic functions. A COMPOUND (shared-stem) slot: one cubic
        # f = (x−p)(x−k)² with a repeated root drives five coupled sub-parts (find k,
        # the turning points, the concavity at a point, the sketch, the maximum gap
        # to h = −2f′). No stem diagram — 9.4 asks the student to draw it. The 18
        # headline marks split 5 engine-graded (x₂, y₂; concavity tag; d_max=2) +
        # 13 hand-marked (every method line, the "show that k" step, and 9.4's
        # sketch in full).
        PaperSlot(
            "9",
            18,
            "cubic with a repeated root — k, turning points, concavity, max gap",
            problem_id="cubic_shared_analysis",
        ),
        # Question 10 — probability. Two INDEPENDENT sub-parts (different contexts,
        # no shared stem) → two ordinary slots grouped under Q10 by the leading
        # number: 10.1 the mutually-exclusive addition rule (single answer, fully
        # engine-graded), 10.2 a fun-park game (win probability × profit target →
        # max payout per winner). 10.2 grades two checkpoints — P(win) and the final
        # payout (2 of its 6 marks) — the revenue/pool/expected-winner method lines
        # are hand-marked (auto_marks=2).
        PaperSlot(
            "10.1",
            2,
            "mutually exclusive events — find P(B) from the addition rule",
            problem_id="prob_mutually_exclusive",
        ),
        PaperSlot(
            "10.2",
            6,
            "fun-park game — max payout per winner (win probability × profit target)",
            problem_id="game_expected_payout",
            auto_marks=2,
        ),
        # Question 11 — counting & probability. A COMPOUND (shared-stem) slot: one
        # range of three-digit numbers drives both sub-parts (11.1 count those with
        # exactly one given digit; 11.2 the complement probability, which reuses the
        # 11.1 count). No diagram. The 7 headline marks split 2 engine-graded (the
        # count; the probability) + 5 hand-marked (the casework and the complement
        # setup).
        PaperSlot(
            "11",
            7,
            "three-digit numbers with exactly one given digit — count and complement",
            problem_id="digit_count_exactly_one",
        ),
    ),
)

# Question 6 (P2) — prove a trig identity. A resistant slot: a free-form deductive
# proof has no auto-grader (and none is feasible — the same wall as the Euclidean
# proof block), so it is hand-marked StaticContent. To avoid the identical proof
# recurring across the several papers we ship, it is a StaticPool of five standard
# Grade-12 identities (our own wording, standard textbook results — nothing copied
# from any exam), one drawn per seed. Each carries a full worked memo; the whole
# slot is hand-marked (the "static" badge says so).
_Q6_IDENTITY_PROOFS = StaticPool(
    (
        StaticContent(
            instruction="Prove the following identity:",
            display_math=r"\dfrac{1-\cos^2 x}{\sin x\,\cos x}=\tan x",
            memo_steps=(
                r"\text{LHS}=\dfrac{1-\cos^2 x}{\sin x\,\cos x}"
                r"=\dfrac{\sin^2 x}{\sin x\,\cos x}",
                r"=\dfrac{\sin x}{\cos x}=\tan x=\text{RHS}",
            ),
        ),
        StaticContent(
            instruction="Prove the following identity:",
            display_math=(
                r"\dfrac{\sin x}{1+\cos x}+\dfrac{1+\cos x}{\sin x}=\dfrac{2}{\sin x}"
            ),
            memo_steps=(
                r"\text{LHS}=\dfrac{\sin^2 x+(1+\cos x)^2}{\sin x\,(1+\cos x)}"
                r"=\dfrac{\sin^2 x+1+2\cos x+\cos^2 x}{\sin x\,(1+\cos x)}",
                r"=\dfrac{2+2\cos x}{\sin x\,(1+\cos x)}"
                r"=\dfrac{2(1+\cos x)}{\sin x\,(1+\cos x)}"
                r"=\dfrac{2}{\sin x}=\text{RHS}",
            ),
        ),
        StaticContent(
            instruction="Prove the following identity:",
            display_math=r"\dfrac{\cos x}{1-\sin x}=\dfrac{1+\sin x}{\cos x}",
            memo_steps=(
                r"\text{LHS}=\dfrac{\cos x}{1-\sin x}\cdot\dfrac{1+\sin x}{1+\sin x}"
                r"=\dfrac{\cos x\,(1+\sin x)}{1-\sin^2 x}",
                r"=\dfrac{\cos x\,(1+\sin x)}{\cos^2 x}=\dfrac{1+\sin x}{\cos x}"
                r"=\text{RHS}",
            ),
        ),
        StaticContent(
            instruction="Prove the following identity:",
            display_math=r"(\sin x+\cos x)^2=1+2\sin x\cos x",
            memo_steps=(
                r"\text{LHS}=\sin^2 x+2\sin x\cos x+\cos^2 x",
                r"=(\sin^2 x+\cos^2 x)+2\sin x\cos x=1+2\sin x\cos x=\text{RHS}",
            ),
        ),
        StaticContent(
            instruction="Prove the following identity:",
            display_math=r"\dfrac{1}{\cos^2 x}-\tan^2 x=1",
            memo_steps=(
                r"\text{LHS}=\dfrac{1}{\cos^2 x}-\dfrac{\sin^2 x}{\cos^2 x}"
                r"=\dfrac{1-\sin^2 x}{\cos^2 x}",
                r"=\dfrac{\cos^2 x}{\cos^2 x}=1=\text{RHS}",
            ),
        ),
    )
)

# Compound angles, hand-marked like the pool above: a short derivation of one
# expansion from another, and identities that collapse through the reduction
# formulas and the compound-angle expansions. Our own wording, standard results.
_COMPOUND_ANGLE_DERIVATIONS = StaticPool(
    (
        StaticContent(
            instruction=(
                r"Use the expansion of $\cos(\alpha-\beta)$ below to derive a formula "
                r"for $\cos(\alpha+\beta)$."
            ),
            display_math=r"\cos(\alpha-\beta)=\cos\alpha\cos\beta+\sin\alpha\sin\beta",
            memo_steps=(
                r"\cos(\alpha+\beta)=\cos\big(\alpha-(-\beta)\big)"
                r"=\cos\alpha\cos(-\beta)+\sin\alpha\sin(-\beta)",
                r"=\cos\alpha\cos\beta-\sin\alpha\sin\beta",
            ),
        ),
        StaticContent(
            instruction=(
                r"Use the expansion of $\sin(\alpha+\beta)$ below to derive a formula "
                r"for $\sin(\alpha-\beta)$."
            ),
            display_math=r"\sin(\alpha+\beta)=\sin\alpha\cos\beta+\cos\alpha\sin\beta",
            memo_steps=(
                r"\sin(\alpha-\beta)=\sin\big(\alpha+(-\beta)\big)"
                r"=\sin\alpha\cos(-\beta)+\cos\alpha\sin(-\beta)",
                r"=\sin\alpha\cos\beta-\cos\alpha\sin\beta",
            ),
        ),
        StaticContent(
            instruction=(
                r"Use the expansion of $\cos(\alpha+\beta)$ below to derive a formula "
                r"for $\cos 2\alpha$ in terms of $\sin\alpha$ and $\cos\alpha$."
            ),
            display_math=r"\cos(\alpha+\beta)=\cos\alpha\cos\beta-\sin\alpha\sin\beta",
            memo_steps=(
                r"\cos 2\alpha=\cos(\alpha+\alpha)"
                r"=\cos\alpha\cos\alpha-\sin\alpha\sin\alpha",
                r"=\cos^2\alpha-\sin^2\alpha",
            ),
        ),
    )
)

_COMPOUND_ANGLE_IDENTITY_PROOFS = StaticPool(
    (
        StaticContent(
            instruction="Prove the following identity:",
            display_math=(
                r"\dfrac{\sin(180^\circ-x)\cos y+\cos(360^\circ-x)\sin y}"
                r"{\cos(-x)\cos y+\sin(180^\circ+x)\sin y}=\tan(x+y)"
            ),
            memo_steps=(
                r"\text{LHS}=\dfrac{\sin x\cos y+\cos x\sin y}"
                r"{\cos x\cos y-\sin x\sin y}",
                r"=\dfrac{\sin(x+y)}{\cos(x+y)}=\tan(x+y)=\text{RHS}",
            ),
        ),
        StaticContent(
            instruction="Prove the following identity:",
            display_math=(
                r"\dfrac{\cos(90^\circ-x)\cos y-\sin(90^\circ+x)\sin y}"
                r"{\cos(360^\circ+x)\cos y-\sin(-x)\sin y}=\tan(x-y)"
            ),
            memo_steps=(
                r"\text{LHS}=\dfrac{\sin x\cos y-\cos x\sin y}"
                r"{\cos x\cos y+\sin x\sin y}",
                r"=\dfrac{\sin(x-y)}{\cos(x-y)}=\tan(x-y)=\text{RHS}",
            ),
        ),
        StaticContent(
            instruction="Prove the following identity:",
            display_math=r"\cos(x+y)\cos(x-y)=\cos^2 x-\sin^2 y",
            memo_steps=(
                r"\text{LHS}=(\cos x\cos y-\sin x\sin y)(\cos x\cos y+\sin x\sin y)",
                r"=\cos^2 x\cos^2 y-\sin^2 x\sin^2 y",
                r"=\cos^2 x\,(1-\sin^2 y)-(1-\cos^2 x)\sin^2 y",
                r"=\cos^2 x-\sin^2 y=\text{RHS}",
            ),
        ),
    )
)


# The Euclidean-geometry proof blocks (P2 Q9.3 / Q10.3 / Q11.3). The real paper's
# Q9–Q10 are ~40 marks of circle-theorem and similarity PROOFS — the resistant wall
# (a free-form deductive proof has no auto-grader). Our live angle-chase archetypes
# (9.1/9.2, 10.1/10.2, 11.1/11.2) are the variable substitute; these hand-marked
# static proof pools carry the proof marks the substitute doesn't, so P2 reconciles
# to the NSC 150. Standard Grade-12 bookwork proofs — our own wording, standard
# results, nothing copied from any exam; one drawn per seed. Each geometry question
# draws from its own pool so no proof repeats within a paper.
_Q9_CIRCLE_PROOFS = StaticPool(
    (
        StaticContent(
            instruction=(
                "Prove the theorem which states that the angle subtended by an arc "
                "at the centre of a circle is twice the angle the arc subtends at the "
                "circumference."
            ),
            figure_svg=_theorem_svg("angle_at_centre"),
            memo_steps=(
                r"Given: $O$ the centre; $A\hat{O}B$ (centre) and $A\hat{C}B$ "
                r"(circumference) subtend arc $AB$.",
                r"Construction: join $CO$ and produce to $D$.",
                r"$OA=OC$ (radii), so $\hat{C}_1=\hat{A}_1$, and "
                r"$\hat{O}_1=\hat{C}_1+\hat{A}_1=2\hat{C}_1$ (exterior angle of "
                r"$\triangle OAC$).",
                r"Similarly $\hat{O}_2=2\hat{C}_2$. Adding: "
                r"$A\hat{O}B=\hat{O}_1+\hat{O}_2=2(\hat{C}_1+\hat{C}_2)=2\,A\hat{C}B$.",
            ),
        ),
        StaticContent(
            instruction=(
                "Prove the theorem which states that the opposite angles of a cyclic "
                "quadrilateral are supplementary."
            ),
            figure_svg=_theorem_svg("cyclic_quad_opposite"),
            memo_steps=(
                r"Given: cyclic quadrilateral $ABCD$ with centre $O$.",
                r"$\hat{O}_1=2\hat{A}$ (angle at centre $=2\times$ angle at "
                r"circumference, on arc $BCD$).",
                r"$\hat{O}_2=2\hat{C}$ (on arc $BAD$), and "
                r"$\hat{O}_1+\hat{O}_2=360^\circ$ (angles about $O$).",
                r"So $2\hat{A}+2\hat{C}=360^\circ$, giving "
                r"$\hat{A}+\hat{C}=180^\circ$.",
            ),
        ),
        StaticContent(
            instruction=(
                "Prove the theorem which states that the line drawn from the "
                "centre of a circle perpendicular to a chord bisects the chord."
            ),
            figure_svg=_theorem_svg("perp_from_centre_bisects_chord"),
            memo_steps=(
                r"Given: $O$ the centre and $OM\perp$ chord $AB$, with $M$ on "
                r"$AB$.",
                r"Construction: join $OA$ and $OB$.",
                r"In $\triangle OMA$ and $\triangle OMB$: $OA=OB$ (radii), "
                r"$OM$ is common, and $O\hat{M}A=O\hat{M}B=90^\circ$ (given).",
                r"$\triangle OMA\equiv\triangle OMB$ (RHS), so $AM=MB$ and "
                r"$OM$ bisects $AB$.",
            ),
        ),
        StaticContent(
            instruction=(
                "Prove the theorem which states that two tangents drawn to a "
                "circle from a point outside the circle are equal in length."
            ),
            figure_svg=_theorem_svg("two_tangents_equal"),
            memo_steps=(
                r"Given: tangents $PA$ and $PB$ from an external point $P$, "
                r"touching the circle (centre $O$) at $A$ and $B$.",
                r"Construction: join $OA$, $OB$ and $OP$.",
                r"$O\hat{A}P=O\hat{B}P=90^\circ$ (tangent $\perp$ radius), "
                r"$OA=OB$ (radii), and $OP$ is common.",
                r"$\triangle OAP\equiv\triangle OBP$ (RHS), so $PA=PB$.",
            ),
        ),
    )
)

_Q10_CIRCLE_PROOFS = StaticPool(
    (
        StaticContent(
            instruction=(
                "Prove the theorem which states that the angle between a tangent to a "
                "circle and a chord drawn from the point of contact equals the angle "
                "in the alternate segment."
            ),
            figure_svg=_theorem_svg("tangent_chord"),
            memo_steps=(
                r"Given: tangent $SAT$ at $A$, chord $AB$, and $C$ on the major arc.",
                r"Construction: draw diameter $AOD$ and join $BD$.",
                r"$D\hat{A}T=90^\circ$ (tangent $\perp$ radius) and "
                r"$A\hat{B}D=90^\circ$ (angle in semicircle).",
                r"$\hat{D}=A\hat{C}B$ (same segment, arc $AB$), so "
                r"$B\hat{A}T=90^\circ-D\hat{A}B=\hat{D}=A\hat{C}B$.",
            ),
        ),
        StaticContent(
            instruction=(
                "Prove that the exterior angle of a cyclic quadrilateral equals the "
                "interior opposite angle."
            ),
            figure_svg=_theorem_svg("cyclic_quad_exterior"),
            memo_steps=(
                r"Given: cyclic quadrilateral $ABCD$ with side $BC$ produced to $E$.",
                r"$B\hat{C}D+\hat{A}=180^\circ$ (opposite angles of a cyclic "
                r"quadrilateral).",
                r"$D\hat{C}E+B\hat{C}D=180^\circ$ (angles on a straight line).",
                r"Therefore $D\hat{C}E=\hat{A}$.",
            ),
        ),
        StaticContent(
            instruction=(
                "Prove the theorem which states that angles subtended by a "
                "chord of a circle, on the same side of the chord, are equal."
            ),
            figure_svg=_theorem_svg("angles_same_segment"),
            memo_steps=(
                r"Given: chord $AB$ subtends $A\hat{C}B$ and $A\hat{D}B$ at "
                r"$C$ and $D$ in the same segment; $O$ the centre.",
                r"$A\hat{O}B=2\,A\hat{C}B$ (angle at centre $=2\times$ angle "
                r"at circumference, on arc $AB$).",
                r"$A\hat{O}B=2\,A\hat{D}B$ (same, on arc $AB$).",
                r"So $2\,A\hat{C}B=2\,A\hat{D}B$, giving "
                r"$A\hat{C}B=A\hat{D}B$.",
            ),
        ),
        StaticContent(
            instruction=(
                "Prove the theorem which states that the angle subtended by a "
                "diameter at the circumference of a circle is a right angle."
            ),
            figure_svg=_theorem_svg("angle_in_semicircle"),
            memo_steps=(
                r"Given: $AB$ a diameter of the circle (centre $O$), and $C$ "
                r"a point on the circle.",
                r"Construction: join $OC$.",
                r"$OA=OC=OB$ (radii), so $\triangle OAC$ and $\triangle OBC$ "
                r"are isosceles: $\hat{A}=\hat{C}_1$ and $\hat{B}=\hat{C}_2$.",
                r"$A\hat{C}B=\hat{C}_1+\hat{C}_2=\hat{A}+\hat{B}$, and "
                r"$\hat{A}+\hat{B}+A\hat{C}B=180^\circ$ in $\triangle ABC$, "
                r"so $2\,A\hat{C}B=180^\circ$ and $A\hat{C}B=90^\circ$.",
            ),
        ),
    )
)

# The proportionality theorem on its own, for a paper that asks exactly this proof.
_BPT_PROOF = StaticContent(
    instruction=(
        "Prove the theorem which states that a line drawn parallel to one "
        "side of a triangle divides the other two sides in proportion."
    ),
    figure_svg=_theorem_svg("basic_proportionality"),
    memo_steps=(
        r"Given: $\triangle ABC$ with $DE\parallel BC$, $D$ on $AB$ and $E$ "
        r"on $AC$.",
        r"Construction: join $BE$ and $CD$.",
        r"$\dfrac{\text{area }\triangle ADE}{\text{area }\triangle BDE}"
        r"=\dfrac{AD}{DB}$ and $\dfrac{\text{area }\triangle ADE}"
        r"{\text{area }\triangle CED}=\dfrac{AE}{EC}$ (equal heights).",
        r"$\triangle BDE$ and $\triangle CED$ have equal areas (same base "
        r"$DE$, $DE\parallel BC$), so $\dfrac{AD}{DB}=\dfrac{AE}{EC}$.",
    ),
)

_EQUIANGULAR_INSTRUCTION = (
    "Prove the theorem which states that if two triangles are "
    "equiangular, their corresponding sides are in proportion."
)
_EQUIANGULAR_GIVEN = (
    r"Given: $\triangle ABC$ and $\triangle DEF$ with $\hat{A}=\hat{D}$, "
    r"$\hat{B}=\hat{E}$, $\hat{C}=\hat{F}$."
)

# The equiangular-triangles proof with the construction at A (as served on 2025
# May/June P2 Q11; its last line names all three ratios from one construction).
_EQUIANGULAR_PROOF = StaticContent(
    instruction=_EQUIANGULAR_INSTRUCTION,
    figure_svg=_theorem_svg("equiangular_triangles"),
    memo_steps=(
        _EQUIANGULAR_GIVEN,
        r"Construction: mark $P$ on $AB$ and $Q$ on $AC$ with $AP=DE$, "
        r"$AQ=DF$; join $PQ$.",
        r"$\triangle APQ\equiv\triangle DEF$ (SAS), so $A\hat{P}Q=\hat{E}"
        r"=\hat{B}$, giving $PQ\parallel BC$.",
        r"Then $\dfrac{AB}{AP}=\dfrac{AC}{AQ}$ (line parallel to a side), so "
        r"$\dfrac{AB}{DE}=\dfrac{AC}{DF}=\dfrac{BC}{EF}$.",
    ),
)

_Q11_SIMILARITY_PROOFS = StaticPool((_EQUIANGULAR_PROOF, _BPT_PROOF))

# The proportionality theorem proved in its other ratio form, AD/AB = AE/AC, by
# the same areas taken over the whole sides.
_BPT_PROOF_WHOLE_SIDES = StaticContent(
    instruction=(
        "Prove the theorem which states that a line drawn parallel to one "
        "side of a triangle divides the other two sides in proportion. Use "
        r"the figure to prove that $\dfrac{AD}{AB}=\dfrac{AE}{AC}$."
    ),
    figure_svg=_theorem_svg("basic_proportionality"),
    memo_steps=(
        r"Given: $\triangle ABC$ with $DE\parallel BC$, $D$ on $AB$ and $E$ "
        r"on $AC$.",
        r"Construction: join $BE$ and $CD$.",
        r"$\dfrac{\text{area }\triangle ADE}{\text{area }\triangle ABE}"
        r"=\dfrac{AD}{AB}$ and $\dfrac{\text{area }\triangle ADE}"
        r"{\text{area }\triangle ACD}=\dfrac{AE}{AC}$ (equal heights).",
        r"$\triangle BDE$ and $\triangle CED$ have equal areas (same base "
        r"$DE$, $DE\parallel BC$), so area $\triangle ABE$ = area "
        r"$\triangle ADE$ + area $\triangle BDE$ = area $\triangle ADE$ + area "
        r"$\triangle CED$ = area $\triangle ACD$, and "
        r"$\dfrac{AD}{AB}=\dfrac{AE}{AC}$.",
    ),
)


def _equiangular_at(v: str, u: str, w: str) -> StaticContent:
    """The equiangular-triangles proof with the construction at vertex *v* of
    △ABC: P on vu, Q on vw, PQ parallel to uw. The matching vertices of △DEF
    are found by the correspondence A↔D, B↔E, C↔F."""
    m = dict(zip("ABC", "DEF"))
    V, U, W = m[v], m[u], m[w]
    return StaticContent(
        instruction=_EQUIANGULAR_INSTRUCTION,
        figure_svg=_theorem_svg(f"equiangular_triangles_at_{v.lower()}"),
        memo_steps=(
            _EQUIANGULAR_GIVEN,
            rf"Construction: mark $P$ on ${v}{u}$ and $Q$ on ${v}{w}$ with "
            rf"${v}P={V}{U}$, ${v}Q={V}{W}$; join $PQ$.",
            rf"$\triangle P{v}Q\equiv\triangle {U}{V}{W}$ (SAS), so "
            rf"${v}\hat{{P}}Q=\hat{{{U}}}=\hat{{{u}}}$, giving "
            rf"$PQ\parallel {u}{w}$ (corresponding angles equal).",
            rf"Then $\dfrac{{{v}{u}}}{{{v}P}}=\dfrac{{{v}{w}}}{{{v}Q}}$ (line "
            rf"parallel to one side of a triangle), so "
            rf"$\dfrac{{{v}{u}}}{{{V}{U}}}=\dfrac{{{v}{w}}}{{{V}{W}}}$.",
            rf"Similarly, with the construction at another vertex, "
            rf"$\dfrac{{{u}{w}}}{{{U}{W}}}$ equals both, so "
            rf"$\dfrac{{{v}{u}}}{{{V}{U}}}=\dfrac{{{v}{w}}}{{{V}{W}}}"
            rf"=\dfrac{{{u}{w}}}{{{U}{W}}}$.",
        ),
    )


# 2024 Nov P2 10.1: the two Gr 12 proofs of this block, in five versions: the
# proportionality theorem in both ratio forms, and the equiangular theorem with
# its construction at each vertex of the larger triangle.
_Q10_PROPORTION_PROOFS = StaticPool(
    (
        _BPT_PROOF,
        _BPT_PROOF_WHOLE_SIDES,
        _EQUIANGULAR_PROOF,
        _equiangular_at("B", "A", "C"),
        _equiangular_at("C", "A", "B"),
    )
)


def _tick_pool(pool: StaticPool, price: int, per_variant) -> StaticPool:
    """``pool`` with each variant's hand ticks at ``price``, one tuple per variant
    in order (a tuple per memo line)."""
    if len(per_variant) != len(pool.variants):
        raise ValueError(f"{len(per_variant)} tick splits for {len(pool.variants)}")
    return StaticPool(
        tuple(
            replace(v, ticks=v.ticks + ((price, tuple(t)),))
            for v, t in zip(pool.variants, per_variant)
        )
    )


# Where a static item's marks are earned, per price it is served at. The DBE
# memos tick an identity proof's substitutions as they happen and a bookwork
# proof's construction and each statement-with-reason; the given earns nothing.
# STAND-IN prices: 2025 MJ P2 serves bookwork proofs at 8 and 10 marks, standing
# in for riders worth that much, so those splits weight the same lines more.
_Q6_IDENTITY_PROOFS = _tick_pool(_Q6_IDENTITY_PROOFS, 4, [(2, 2)] * 5)
_Q6_IDENTITY_PROOFS = _tick_pool(_Q6_IDENTITY_PROOFS, 5, [(3, 2)] * 5)
_COMPOUND_ANGLE_DERIVATIONS = _tick_pool(_COMPOUND_ANGLE_DERIVATIONS, 2, [(1, 1)] * 3)
# the reductions on the first line, the compound angle on the second
_COMPOUND_ANGLE_IDENTITY_PROOFS = _tick_pool(
    _COMPOUND_ANGLE_IDENTITY_PROOFS, 6, [(5, 1), (5, 1), (2, 1, 2, 1)]
)
_Q9_CIRCLE_PROOFS = _tick_pool(
    _Q9_CIRCLE_PROOFS, 5, [(0, 1, 2, 2), (0, 2, 2, 1), (0, 1, 2, 2), (0, 1, 2, 2)]
)
_Q9_CIRCLE_PROOFS = _tick_pool(
    _Q9_CIRCLE_PROOFS, 10, [(0, 2, 4, 4), (0, 4, 4, 2), (0, 2, 4, 4), (0, 2, 4, 4)]
)
_Q10_CIRCLE_PROOFS = _tick_pool(
    _Q10_CIRCLE_PROOFS, 8, [(0, 2, 3, 3), (0, 3, 3, 2), (0, 3, 3, 2), (0, 2, 3, 3)]
)
_Q11_SIMILARITY_PROOFS = _tick_pool(_Q11_SIMILARITY_PROOFS, 10, [(0, 2, 4, 4)] * 2)
_Q10_PROPORTION_PROOFS = _tick_pool(
    _Q10_PROPORTION_PROOFS,
    6,
    [(0, 1, 2, 3), (0, 1, 2, 3), (0, 1, 2, 3), (0, 1, 2, 2, 1), (0, 1, 2, 2, 1)],
)


# Paper 2 — statistics, analytical geometry, trigonometry, Euclidean geometry.
# Being wired render-free-first: the statistics/trig questions land now; the
# analytical-geometry (cartesian renderer) and Euclidean-geometry (figure IS the
# problem — a true render gate) questions follow as those surfaces are built.
_MJ2025_P2 = PaperSpec(
    title="Mathematics P2 · May/June 2025",
    source="2025 May/June P2",
    slots=(
        # Question 1 — statistics. A COMPOUND (shared-stem) slot: one dataset of 15
        # monthly premiums drives all four sub-parts (mean, standard deviation, the
        # count within one σ, and a weighted-increase inverse for k). No diagram. The
        # 9 headline marks split 4 engine-graded (x̄; σ; the count; k) + 5 hand-marked.
        PaperSlot(
            "1",
            9,
            "premium data — mean, standard deviation, within-one-σ count, weighted k%",
            problem_id="premium_increase_analysis",
        ),
        # Question 2 — statistics: regression. A COMPOUND (shared-stem) slot: one
        # bivariate dataset (items vs packing time) drives all five sub-parts (the
        # scatter plot, the least-squares line, the correlation r, a prediction, and
        # the "why the intercept is meaningless" reason). No diagram. The 10 headline
        # marks split 4 engine-graded (gradient; intercept; r; prediction) + 6
        # hand-marked (the scatter draw and the intercept explanation). The five are
        # picked by name, so a part added to the card later doesn't reach this paper.
        PaperSlot(
            "2",
            10,
            "regression — scatter, least-squares line, correlation, predict, reason",
            problem_id="regression_line",
            parts=("scatter", "line", "r", "predict", "intercept_reason"),
        ),
        # Question 3 — analytical geometry: ΔSRT. A COMPOUND (shared-stem) slot: one
        # instance (R on the x-axis, T on the y-axis, S(m;s) left of R, line RT) drives
        # six chained sub-parts (R, length RT in surd form, m from a given RT²:SR²
        # ratio, the equation of VR ⊥ ST, the foot V, and the reflected-quadrilateral
        # area RVTR′). A schematic diagram (letters only) orients the figure; every
        # part still follows from the line equation and the given facts. The 21
        # headline marks split 10 engine-graded (each final value but 3.5's)
        # + 11 hand-marked (the intercept/distance/ratio/perp/shoelace derivations and
        # the "show that V" step).
        PaperSlot(
            "3",
            21,
            "triangle SRT — intercepts, length, ratio for m, ⊥ foot, reflected area",
            problem_id="analytic_geometry_srt",
        ),
        # Question 4 — analytical geometry: circle & tangent. A COMPOUND (shared-stem)
        # slot: one circle centred at M(a;0) with a lattice point E on it, the tangent
        # at E and a point C on that tangent drive seven sub-parts (the tangent-radius
        # angle, the tangent's equation, DM, the value p, the parallelogram point S,
        # an inside/outside test after the radius grows, and the isosceles angle ÊTM).
        # A schematic diagram (letters only). The 20 headline marks split 11 engine-
        # graded (each final value, incl. the inside/outside tag and the numeric angle)
        # + 9 hand-marked (the derivations and the "show that p" step).
        PaperSlot(
            "4",
            20,
            "circle & tangent — angle, tangent eqn, DM, p, parallelogram, region, ÊTM",
            problem_id="circle_tangent_chain",
        ),
        # Question 5.1 — trigonometry: special ratios. A COMPOUND (shared-stem) slot:
        # one given ratio (cos θ) plus the quadrant drives three sub-parts (sin²θ, a
        # reduction-formula ratio, a compound-angle value). No diagram. The 9 headline
        # marks split 3 engine-graded (the final value of each) + 6 hand-marked (the
        # Pythagoras/quadrant/expansion method).
        PaperSlot(
            "5.1",
            9,
            "special ratios — sin²θ, a reduction ratio, a compound-angle value",
            problem_id="trig_given_ratio",
        ),
        # Question 5.2 — trig simplify (identity). A flat slot: a quotient of
        # reduction/co-function terms in an unknown x collapses to a single ratio
        # (±sin x, ±cos x, ±tan x, ±1). The final ratio is engine-graded (3 of the 6
        # headline marks) via symbolic_equality; the reduction lines are hand-marked
        # method. Faithful by construction — the printed expression is simplified to
        # get the graded answer.
        PaperSlot(
            "5.2",
            6,
            "trig simplify — reduction/co-function expression to a single ratio",
            problem_id="trig_simplify_reduce",
            auto_marks=3,
        ),
        # Question 5.3 — trig simplify (special-angle product). A flat slot: a numeric
        # product of trig ratios at reducible special angles (120°…330°) evaluates to
        # an exact constant in ℚ[√2, √3]. The value is engine-graded (2 of the 4
        # headline marks); rewriting each ratio at its reference angle is hand-marked.
        PaperSlot(
            "5.3",
            4,
            "trig simplify — special-angle product to an exact value",
            problem_id="trig_simplify_product",
            auto_marks=2,
        ),
        # Question 6.1 — prove a trig identity (hand-marked static pool; see above).
        # 4 marks, which is both the source's price for its 6.1 and this library's
        # own scale: the compound-angle identity proofs at 2024 Nov P2 6.1.2 are
        # strictly harder work and cost 6, and the one-line derivations at 6.1.1
        # cost 2. This pool's five two-step identities sit between them.
        PaperSlot(
            "6.1",
            4,
            "prove a trig identity (hand-marked — outside the variable set)",
            static=_Q6_IDENTITY_PROOFS,
        ),
        # Question 6.2 — a COMPOUND (shared-stem) slot, and the "hence" chain the
        # source actually asks for: one sum-to-product identity is proved (6.2.1),
        # then used to turn a difference of sines into a product (6.2.2), then used
        # again to solve the equation that product factorises (6.2.3). It replaces a
        # standalone trig_equation that shared nothing with 6.1 and could not be
        # chained off it. The 9 headline marks split 4 engine-graded (the simplified
        # product, the solution set) + 5 hand-marked (the proof, the expansions and
        # the general-solution work).
        PaperSlot(
            "6.2",
            9,
            "prove a sum-to-product identity, hence simplify, hence solve",
            problem_id="trig_sum_to_product",
        ),
        # Question 7 — trigonometric graphs. A COMPOUND (shared-stem) slot: two curves
        # f = a·cos x + q and g = sin(bx) drive six read-off-the-equation sub-parts
        # (range, period, increasing interval, two sign-inequality sets, a right shift).
        # No diagram — the properties follow from the equations. All 10 marks are
        # engine-graded (4 interval sets via set_solution, the period, the shifted eqn).
        PaperSlot(
            "7",
            10,
            "trig graphs — range, period, increasing, sign intervals, a right shift",
            problem_id="trig_graph_analysis",
        ),
        # Question 8 — 3-D trigonometry. A COMPOUND (shared-stem) slot: a vertical
        # tower FT over a horizontal triangle AFB drives three sub-parts — AF by the
        # sine rule, the "show that TF = AF·tan θ" relation, and the height TF. First
        # consumer of the 3-D wireframe renderer (render/scene3d.py, cabinet-oblique).
        # The 8 headline marks split 6 engine-graded (AF, TF) + 2 hand-marked (8.2,
        # a "show that" whose relation is given, so nothing for the engine to grade).
        PaperSlot(
            "8",
            8,
            "3-D trig — AF by sine rule, show TF = AF·tan θ, the tower height TF",
            problem_id="trig_3d_tower",
        ),
        # Question 9 — Euclidean geometry: circle angle-chase. A COMPOUND (shared-stem)
        # slot: O is the centre, A/B/C/D lie on the circle, and the given inscribed
        # angle AĈB drives two two-column sub-parts — the same-segment angle x = AD̂B
        # and the central angle y = AÔB. First Euclidean circle-theorem consumer of the
        # figure renderer (render/geometry.py Circle primitive); the figure IS the
        # problem. All 4 headline marks are engine-graded via value_and_reason (1 value
        # + 1 reason per part). The formal proof block (the literal 2025 Q9–Q11) stays
        # out of scope — no proof-structure verifier — so this is the angle-chase
        # archetype that fans across years, not the one-off proof.
        PaperSlot(
            "9",
            4,
            "circle geometry — same-segment angle x = AD̂B, central angle y = AÔB",
            problem_id="circle_geometry_angle_chase",
        ),
        # Question 9.3 — a circle-theorem proof (hand-marked static pool; see above).
        # Carries the proof marks the live angle-chase (9.1/9.2) doesn't.
        PaperSlot(
            "9.3",
            10,
            "prove a circle theorem (hand-marked — outside the variable set)",
            static=_Q9_CIRCLE_PROOFS,
        ),
        # Question 10 — Euclidean geometry: tangent-chord angle-chase. A COMPOUND
        # (shared-stem) slot and the second circle-theorem consumer of the figure
        # renderer, the first to draw a tangent. A tangent touches at A; the given
        # tangent-chord angle drives two two-column sub-parts — the alternate-segment
        # inscribed angle x = AĈB (tan-chord angle) and the central angle y = AÔB
        # (∠ centre = 2 ∠ circ.). The figure is faithful: the drawn tan-chord angle,
        # AĈB and AÔB all equal their values. All 4 headline marks are engine-graded
        # via value_and_reason (1 value + 1 reason per part).
        PaperSlot(
            "10",
            4,
            "circle geometry — tangent-chord angle x = AĈB, central angle y = AÔB",
            problem_id="tangent_chord_angle_chase",
        ),
        # Question 10.3 — a circle-theorem proof (hand-marked static pool; see above).
        PaperSlot(
            "10.3",
            8,
            "prove a circle theorem (hand-marked — outside the variable set)",
            static=_Q10_CIRCLE_PROOFS,
        ),
        # Question 11 — Euclidean geometry: cyclic-quadrilateral angle-chase. A
        # COMPOUND (shared-stem) slot and the third circle-theorem consumer of the
        # figure renderer. A/B/C/D lie on a circle (a cyclic quad) with side BC
        # produced to E; the given interior angle at A drives two sub-parts using two
        # DISTINCT cyclic-quad theorems — the opposite interior angle x = BĈD
        # (opp ∠s of cyclic quad = 180°) and the exterior angle y = DĈE
        # (ext ∠ of cyclic quad = interior opposite). The figure is faithful: the
        # drawn ∠DAB, BĈD and DĈE all equal their values. All 4 headline marks are
        # engine-graded via value_and_reason (1 value + 1 reason per part).
        PaperSlot(
            "11",
            4,
            "circle geometry — cyclic quad: opposite angle x = BĈD, exterior y = DĈE",
            problem_id="cyclic_quad_opposite_angles",
        ),
        # Question 11.3 — a similarity / proportion proof (hand-marked static pool;
        # see above). The similarity (BPT) strand of the real paper's proof block.
        PaperSlot(
            "11.3",
            10,
            "prove a similarity theorem (hand-marked — outside the variable set)",
            static=_Q11_SIMILARITY_PROOFS,
        ),
    ),
)

# Paper 2 of 2024 November, a DRAFT: only the slots the library fills today, so 70
# of the source's 150 marks. The rest of the paper is triaged in
# docs/past-paper-coverage/2024_nov_p2.md ("After part picks").
#
# The 2024 P1 pass (e9dd298) filled its draft entirely from STAND-INS — an existing
# generator asking the source slot's skill about its own object — and the same sweep
# over this paper adds only 6 marks (5.1.3 and 9.1 below). That asymmetry is the
# finding, not a shortfall: what stops the rest here is mostly *maths the library
# does not do* (double angles, a quadratic-in-sin equation, the cosine rule, a tan
# graph) and riders with no calculate-version, where P1's remainder was mostly
# composition. The per-item blame is in the coverage doc.
_NOV2024_P2 = PaperSpec(
    title="Mathematics P2 · November 2024",
    source="2024 November P2",
    # The memo ran 6 or 7 pages by seed (Q10.2's longer draws add a ratio step and
    # a fraction line, pushing 11.4 over). Breaking before Q11 alone still gave 6 or
    # 7, as Q1-Q10 straddle five pages; with Q10 and Q11 each starting a page it
    # printed 7 on all 311 seeds measured (2026-11-20).
    memo_page_breaks=("10", "11"),
    slots=(
        # Question 1 whole — regression_target: a negative association whose line is
        # a minimum target, in the source's order (the line, r, a target, ȳ, the
        # effect on σ of changing every y, and the most extra any point below the
        # line needs to reach it). The 10 headline marks split 7 engine-graded + 3
        # hand-marked (the equation line, the substitution, naming the point).
        PaperSlot(
            "1",
            10,
            "regression as a minimum target — line, r, a target, ȳ, σ, largest "
            "shortfall",
            problem_id="regression_target",
            parts=(
                PartPick("line", 3, "1"),
                PartPick("r", 1, "2"),
                PartPick("predict", 2, "3"),
                PartPick("mean_y", 1, "4"),
                PartPick("sd_shift", 1, "5"),
                PartPick("shortfall", 2, "6"),
            ),
        ),
        # Question 2.1–2.5 — ogive_reading: a printed ogive (our own context, waiting
        # times at a clinic), the median, Q₁, the IQR, the box plot from given
        # extremes and the percentage at or over a threshold, all read off it. The 8
        # headline marks split 6 engine-graded + 2 hand-marked (the box plot).
        PaperSlot(
            "2",
            8,
            "ogive readings — median, Q₁, IQR, box plot, % at or over a threshold",
            problem_id="ogive_reading",
            parts=(
                PartPick("median", 1, "1"),
                PartPick("q1", 1, "2"),
                PartPick("iqr", 2, "3"),
                PartPick("box", 2, "4"),
                PartPick("pct", 2, "5"),
            ),
        ),
        # 2.6 — a step rule on its own card: a charge per started block after a free
        # period. Both marks engine-graded.
        PaperSlot(
            "2.6",
            2,
            "a step rule — charge per started block after a free period",
            problem_id="started_block_charge",
        ),
        # Question 3 — triangle ACD. A COMPOUND slot asking all seven of
        # analytic_geometry_acd's parts in the source's order. 3.3 is the
        # source's show-that on 2 seeds in 3 and asks for k outright on the rest. One
        # difference: 3.7 places A above or below the x-axis where the source names a
        # quadrant. The 19 headline marks split 8 engine-graded (each final value,
        # A's two coordinates a mark each) + 11 hand-marked (the derivations), or
        # 7 + 12 where k is shown.
        PaperSlot(
            "3",
            19,
            "triangle ACD — side DC, k, DB/DC, an area ratio, the vertex A",
            problem_id="analytic_geometry_acd",
            parts=(
                "grad_DC",
                "line_DC",
                PartPick("k", show="k_show"),
                "DC",
                "DB_DC",
                "area_ratio",
                "A",
            ),
        ),
        # Question 4 — the circle. A COMPOUND slot: a circle with a general centre M,
        # P on it with the tangent ST, the diameter PL, and R a quarter turn round
        # from P drive six parts in the source's order (L, the tangent, the equation
        # shown, d shown, L̂ by inclinations, PT ⊥ RT). Both show-thats print the
        # value. The 20 headline marks split 13 engine-graded (L, the tangent's
        # gradients and c, r², both gradients and inclinations and L̂, the gradients
        # of RM and RT) + 7 hand-marked (the expansion, d's quadratic, the
        # substitution, the product −1).
        PaperSlot(
            "4",
            20,
            "circle — diameter end, tangent, equation, d, angle at L, ⊥ tangents",
            problem_id="circle_perpendicular_tangents",
            parts=(
                PartPick("diameter_end", 2, "1"),
                PartPick("tangent", 4, "2"),
                PartPick("equation", 4, "3"),
                PartPick("d", 2, "4"),
                PartPick("angle_l", 5, "5"),
                PartPick("perp", 3, "6"),
            ),
        ),
        # Question 5.1 whole — terminal_arm_compound: P(x; y) drawn on the terminal
        # arm of A; a ratio of A, a double angle of A, then a compound angle of A
        # and B, with B given by one ratio and an interval whose sign picks its
        # quadrant. All 8 marks are engine-graded on the exact value.
        PaperSlot(
            "5.1",
            8,
            "terminal arm — a ratio of A, a double angle, a compound angle with B",
            problem_id="terminal_arm_compound",
            parts=(
                PartPick("ratio", 2, "1"),
                PartPick("double", 2, "2"),
                PartPick("compound", 4, "3"),
            ),
        ),
        # Question 5.2 whole — double_angle_in_p: sin α or cos α given as p, an
        # expression in a shifted half of α written in terms of p. 4 marks,
        # engine-graded on the expression.
        PaperSlot(
            "5.2",
            4,
            "a double angle of a shifted half-angle, in terms of p",
            problem_id="double_angle_in_p",
        ),
        # Question 6.1 — compound angles, two hand-marked static pools (see above):
        # 6.1.1 derives one expansion from another, 6.1.2 proves an identity through
        # the reduction formulas and the compound-angle expansions.
        PaperSlot(
            "6.1.1",
            2,
            "derive a compound-angle formula (hand-marked — outside the variable set)",
            static=_COMPOUND_ANGLE_DERIVATIONS,
        ),
        PaperSlot(
            "6.1.2",
            6,
            "prove a compound-angle identity (hand-marked — outside the variable set)",
            static=_COMPOUND_ANGLE_IDENTITY_PROOFS,
        ),
        # Question 6.2 whole — root_trig_quadratic: √(a·r² + b·(a reduction of r)
        # + c) = d, r = sin x or cos x, solved on an interval. The solution set (2)
        # is engine-graded; squaring, reducing, factorising and rejecting a root
        # outside [−1; 1] (4) are hand-marked.
        PaperSlot(
            "6.2",
            6,
            "a root of a quadratic in sin x or cos x equals d, on an interval",
            problem_id="root_trig_quadratic",
            auto_marks=2,
        ),
        # Question 6.3 whole — double_angle_extreme: g(x) a double angle in
        # disguise; its maximum or minimum value, then the smallest x in the
        # interval where g takes it. All 4 marks engine-graded.
        PaperSlot(
            "6.3",
            4,
            "a double angle in disguise — its max or min, and the smallest x for it",
            problem_id="double_angle_extreme",
            parts=(
                PartPick("value", 3, "1"),
                PartPick("x", 1, "2"),
            ),
        ),
        # Question 7 whole — tan_and_double_angle: f = t·tan x on [−180°; 180°], its
        # asymptote and sign on a half of the domain, g = 1 ± cos 2x's period and
        # sketch, and the general solution of an equation the double-angle
        # identity turns into f(x) = g(x), in the source's order. The 11 headline
        # marks split 4 engine-graded (7.1, 7.2, 7.3.1) + 7 hand-marked (the
        # sketch and the general solution).
        PaperSlot(
            "7",
            11,
            "trig graphs — tan's asymptote and sign, 1 ± cos 2x, a general solution",
            problem_id="tan_and_double_angle",
            parts=(
                PartPick("asymptote", 1, "1"),
                PartPick("sign", 2, "2"),
                PartPick("period", 1, "3.1"),
                PartPick("sketch", 3, "3.2"),
                PartPick("general", 4, "4"),
            ),
        ),
        # Question 8 whole — building_worker: a building KL, observers P and Q on
        # the ground, a worker at W on KL. PK by tan, then LW by the cosine rule's
        # quadratic in KQ, tan in the vertical triangle and a difference. The 9
        # headline marks split 2 engine-graded (PK, LW) + 7 hand-marked.
        PaperSlot(
            "8",
            9,
            "3-D — a foot's distance by tan; a worker's height by the cosine rule",
            problem_id="building_worker",
            parts=(
                PartPick("base", 2, "1"),
                PartPick("below", 7, "2"),
            ),
        ),
        # Question 9 whole — cyclic_quad_half_angle, built for it (2026-11-17): the
        # cyclic quad with its diagonal, the exterior angle at C given, Â₁ = ½B̂
        # (or B̂ = 2Â₁). 9.1 is value_and_reason (engine-graded); 9.2's proof that
        # AD = DC is marked by hand.
        PaperSlot(
            "9",
            6,
            "cyclic quad with a diagonal — a split angle, then two equal sides",
            problem_id="cyclic_quad_half_angle",
            parts=(
                PartPick("exterior", 2, "1"),
                PartPick("isosceles", 4, "2"),
            ),
        ),
        # Question 10.1 — a Gr 12 proportion proof, hand-marked: the source asks
        # the proportionality theorem; the pool also rotates its other ratio form
        # and the equiangular theorem (construction at each vertex), so the proof
        # is learnt as a method, not one figure's letters.
        PaperSlot(
            "10.1",
            6,
            "prove a proportion theorem (hand-marked — outside the variable set)",
            static=_Q10_PROPORTION_PROOFS,
        ),
        # Question 10.2 whole — diameter_chord_proportion, built for it
        # (2026-11-18): a diameter, the perpendicular from the centre to a chord
        # produced, and a ratio on OT. The ratio is printed as OV : OT (the
        # source's) or OV : VT, and the length asked is PT (the source's) or RT.
        # 10.2.1's proof is by hand; 10.2.2's length is engine-graded (1 of 4).
        PaperSlot(
            "10.2",
            9,
            "a diameter and the perpendicular to a chord — a half, then a length "
            "by proportion",
            problem_id="diameter_chord_proportion",
            parts=(
                PartPick("ratio", 5, "1"),
                PartPick("length", 4, "2"),
            ),
        ),
        # Question 11 whole — touching_circles_tangent, built for it (2026-11-16):
        # two circles touching at A, a tangent to the smaller cutting the larger.
        # The angle named x is EÂG (the source's), D̂₁ or Ĉ₄; 11.2 and 11.4 are
        # asked as a product or a quotient. All 20 marks are by hand: the four
        # angles with their reasons, and the three riders.
        PaperSlot(
            "11",
            20,
            "two circles touching — four angles equal to x, a product, a "
            "similarity, a square",
            problem_id="touching_circles_tangent",
            parts=(
                PartPick("four_angles", 6, "1"),
                PartPick("product", 4, "2"),
                PartPick("similar", 4, "3"),
                PartPick("square", 6, "4"),
            ),
        ),
    ),
)

# Paper 1 of 2024 November, a DRAFT on the same terms as the P2 above: only the
# slots the library fills today, so 96 of the source's 150 marks. The whole paper
# is triaged in docs/past-paper-coverage/2024_nov_p1.md, which classes it A 14 /
# V 96 / G 29 / R 11 — "fits as-is" is only 14 marks, so most of what follows is a
# STAND-IN: an existing generator asking the source slot's skill about its own
# object rather than the source's. Each one says what it stands in for and what
# the difference costs, because that list is the specification for the generalising
# pass that comes after 2023.
#
# Two kinds of difference recur and are worth naming once:
#
# - **Presentation.** The source prints an equation the student must first
#   rearrange (not in standard form, radical not isolated); our generators always
#   print theirs tidied. The maths asked is the same and the rearranging is a
#   method line, so these fill honestly with the extra mark hand-marked.
# - **Kind of number.** The source wants a fractional ratio, a rational root, a
#   general rational power. Widening to those is a user decision, not a code one
#   (the no-presentation-accidents rule), so the stand-ins keep our integers and
#   the note records what the lift would be.
_NOV2024_P1 = PaperSpec(
    title="Mathematics P1 · November 2024",
    source="2024 November P1",
    slots=(
        # Question 1 — equations & inequalities. Most of 1.1 fills, which is the
        # densest run of reuse in the paper: four solving skills we already have,
        # differing only in how the source prints the equation.
        #
        # 1.1.1 prints x(x − r) = 0 already factorised and pays 2 marks for
        # reading the roots off it: the zero-product rule applied to a
        # factorisation the student is given, a different skill from 2025 M/J's
        # 1.1.1 (factorise, then read off), so its own small generator.
        PaperSlot(
            "1.1.1",
            2,
            "quadratic — read the roots off a factorised equation",
            problem_id="factorised_roots",
        ),
        # Like the source, this prints the equation with terms on the right of the
        # equals sign, so collecting to standard form is the student's first move
        # and the first of the two hand marks. It used to print "= 0" and hand-mark
        # the collecting anyway — a mark for a step the question had already taken
        # (audit_hand_marks, closed here).
        PaperSlot(
            "1.1.2",
            4,
            "quadratic — collect to standard form, then the formula",
            problem_id="quadratic_formula",
            auto_marks=2,
            display="rearrange",
        ),
        PaperSlot(
            "1.1.3",
            4,
            "quadratic inequality",
            problem_id="quadratic_inequality",
            auto_marks=3,
        ),
        # Like the source, the middle term prints as ±k^(x+j), so splitting the
        # exponent is a step of its own before the substitution u = k^x — the 5th
        # mark. It used to use the plain b·k^x sibling and hand-mark the splitting
        # regardless. Folding needs b = ∓k^j exactly, which constrains the draw,
        # so this one is a second generator rather than a display option.
        PaperSlot(
            "1.1.4",
            5,
            "exponential equation — split the exponent, then substitute",
            problem_id="exponential_equation_split",
            auto_marks=4,
        ),
        # Like the source, the radical is not isolated: isolating it before
        # squaring is the 4th mark. It used to print √(…) = x + c and hand-mark the
        # isolating regardless (audit_hand_marks' blind spot, closed here).
        PaperSlot(
            "1.1.5",
            4,
            "surd equation — isolate, square, reject the extraneous root",
            problem_id="surd_equation",
            auto_marks=3,
            display="rearrange",
        ),
        # The source's own form: a line in ax + by = c against a second-degree
        # equation with xy and y² terms, solved half the time to a fraction (the
        # source's is x = 7/2). auto_marks = x-values (2) + complete pairs (2); the
        # 5th is the isolate-and-substitute line, marked by hand.
        PaperSlot(
            "1.2",
            5,
            "nonlinear simultaneous equations",
            problem_id="nonlinear_simultaneous_conic",
            auto_marks=4,
        ),
        # 1.3 — telescoping_product, built for it (2026-11-15): the factors
        # (1 + 1/k) from k = s to n telescope to (n + 1)/s, whole when s divides
        # n + 1. The product is graded; the divisibility line and the described
        # (infinite) set of n are hand-marked.
        PaperSlot(
            "1.3",
            3,
            "a telescoping product, and the n that make it an integer",
            problem_id="telescoping_product",
            auto_marks=1,
        ),
        # Question 2.1 — one arithmetic series, a and d stated in words: its sum,
        # then the terms added when it is extended, as a Σ equation (the value
        # graded, the Σ hand-marked: it has more than one right form).
        PaperSlot(
            "2.1",
            6,
            "arithmetic series — its sum, then the added terms in sigma notation",
            problem_id="arithmetic_series",
            parts=(PartPick("sum", suffix="1"), PartPick("added_sigma", suffix="2")),
            display="stated",
        ),
        # Question 2.2 — a quadratic pattern printed only through its first
        # differences: the term before a far term, then its general term once one
        # more term is given. The 2a = s and 3a + b lines graded, the
        # substitutions by hand.
        PaperSlot(
            "2.2",
            8,
            "quadratic pattern from its first differences — a term, the general term",
            problem_id="quad_pattern_from_differences",
            parts=(
                PartPick("previous", suffix="1"),
                PartPick("general_term", suffix="2"),
            ),
        ),
        # Question 3 — circles each through the last one's centre, touching it
        # internally: a radius, the total area, which circle has a given diameter.
        # The areas' a and r, the sum, the radius D/2, the power and n graded; the
        # sum's substitution and the equation R(1/2)^(n-1) = D/2 by hand.
        PaperSlot(
            "3",
            10,
            "circles that halve — a radius, the sum of the areas, which circle",
            problem_id="shrinking_circles",
            parts=(
                PartPick("radius", suffix="1"),
                PartPick("area_sum", suffix="2"),
                PartPick("which_circle", suffix="3"),
            ),
        ),
        # Question 4 whole — exponential_point_image, built for it (2026-11-15):
        # f = a^x + q with q printed, a found from B (4.1), the range, the sketch
        # (hand-marked in full), and C at a given height found by a common base
        # and reflected in y = x. It replaces the exponential_inverse pick, whose
        # 4.1 found p and q both where the source prints q.
        PaperSlot(
            "4",
            9,
            "exponential through a point — base, range, sketch, image in y = x",
            problem_id="exponential_point_image",
            parts=(
                PartPick("base", 2, "1"),
                PartPick("range", 1, "2"),
                PartPick("sketch", 3, "3"),
                PartPick("image", 3, "4"),
            ),
        ),
        # Question 5 — a hyperbola whose equation is unknown, worked back to p, q
        # and a from an excluded domain value, an axis of symmetry and the
        # y-intercept, then where f has the sign opposite to q. That is
        # hyperbola_from_features, built for this slot (2026-09-27); it draws both
        # signs of a and q, so the source's f(x) ≥ 0 with both negative is one of
        # its modes, and a fractional x-intercept half the time. 5.5 (2026-11-15)
        # describes a transformation keeping the asymptotes that turns f the other
        # way; hand-marked, its memo lists the four accepted moves as the NSC's does.
        PaperSlot(
            "5",
            10,
            "hyperbola — p, q and a from its features, where f has a sign, and a "
            "transformation that turns it",
            problem_id="hyperbola_from_features",
            parts=(
                PartPick("p", 1, "1"),
                PartPick("q", 2, "2"),
                PartPick("a", 2, "3"),
                PartPick("sign", 3, "4"),
                PartPick("transform", 2, "5"),
            ),
        ),
        # Question 6 — parabola_and_line, built for the corpus's most-set function
        # question (2026-10-16). 6.1 and 6.3 fit as-is. 6.2 is the source's show-that
        # on 2 seeds in 3 and asks for g outright on the rest. 6.4 is a STAND-IN for
        # the source's translate-f-until-g-is-tangent: ours moves the line
        # (y = mx + k) rather than the parabola, through the same f′(x) = m chain, so
        # the marks land on the same lines; the translation reading is the gap left.
        PaperSlot(
            "6",
            15,
            "parabola and line — turning point, g, the largest gap, tangency",
            problem_id="parabola_and_line",
            parts=(
                PartPick("turning_point", 3, "1"),
                PartPick("g", 3, "2", show="g_show"),
                PartPick("max_distance", 4, "3"),
                PartPick("k_tangent", 5, "4", stand_in="object"),
            ),
        ),
        #
        # Question 7 — finance. 7.1 fits as-is.
        PaperSlot(
            "7.1",
            3,
            "compound interest — quarterly compounding",
            problem_id="finance_compound_periodic_amount",
        ),
        # The source's form: the loss given as a fraction of the price, no rands.
        PaperSlot(
            "7.2",
            2,
            "straight-line depreciation — the annual rate",
            problem_id="finance_depreciation_rate_ratio",
        ),
        # 7.3 — one loan stem. 7.3.1 is the total interest; 7.3.2 an extra payment
        # with one instalment, the balance then, and how many months sooner the
        # loan is cleared. Hand-marked: n, i and the two substitutions.
        PaperSlot(
            "7.3",
            9,
            "a loan — total interest, then an extra payment and the months saved",
            problem_id="loan_extra_payment",
            parts=(
                PartPick("total_interest", 2, "1"),
                PartPick("months_earlier", 7, "2"),
            ),
        ),
        # Question 8 — calculus. 8.1.1 and 8.2 fit as-is.
        PaperSlot(
            "8.1.1",
            2,
            "differentiate a two-term polynomial",
            problem_id="derivative_polynomial",
        ),
        # The source's two terms: a quotient and a root of a power, p/q anything
        # but ½. auto_marks = the derivative (3); the rewrite-as-powers line is the
        # hand-marked 4th, which symbolic_equality cannot see.
        PaperSlot(
            "8.1.2",
            4,
            "differentiate a quotient and a root, rewritten as powers",
            problem_id="derivative_rules_rational_power",
            auto_marks=3,
        ),
        PaperSlot(
            "8.2",
            3,
            "tangent to a cubic at a given point",
            problem_id="tangent_line",
        ),
        # Q8.3 — parabola_inverse (2026-11-14): one stem f(x) = ax², first
        # principles (graded as derivative_first_principles grades it), the domain
        # restricted (hand-marked: either side of x = 0), and f⁻¹ on a drawn branch
        # (the equation graded; the swap and the ± root by hand).
        PaperSlot(
            "8.3",
            9,
            "f = ax²: first principles, restrict the domain, the inverse on a branch",
            problem_id="parabola_inverse",
            parts=(
                PartPick("first_principles", 5, "1"),
                PartPick("restrict", 1, "2"),
                PartPick("inverse", 3, "3"),
            ),
        ),
        # Question 9 — cubic_graph_positive_roots, built for it (2026-11-04): the
        # whole question on one drawn cubic, the source's own asks (where f
        # decreases, concave up, k for three positive x-intercepts), with the
        # y-intercept labelled since 9.4 turns on it. Every mark is an answer.
        PaperSlot(
            "9",
            8,
            "cubic read off its graph — decreasing, f′'s roots, concave up, k for "
            "three positive roots",
            problem_id="cubic_graph_positive_roots",
            parts=(
                PartPick("decreasing", 2, "1"),
                PartPick("derivative_roots", 2, "2"),
                PartPick("concave_up", 2, "3"),
                PartPick("k_positive_roots", 2, "4"),
            ),
        ),
        #
        # Question 10 — one stem: a speed s′(t). 10.1 its greatest value (s″ = 0),
        # 10.2 the distance to where it stops (s′ = 0, then s rebuilt from s′ by
        # matching coefficients, as the memo does). Hand-marked: s″ = 0 set up,
        # s′ factorised, the matching line.
        PaperSlot(
            "10",
            8,
            "motion from its speed — greatest speed, and the distance to the stop",
            problem_id="speed_distance",
            parts=(PartPick("max_speed", 3, "1"), PartPick("distance", 5, "2")),
        ),
        # Question 11 — one stem: a three-set Venn from each set's total, the
        # "these two only" counts and one set's "only" count. 11.1 fills the
        # diagram, 11.2 is P(at least two), 11.3 tests a pair for independence on
        # the diagram's counts. Hand-marked: the placed pair counts and the
        # product's set-up.
        PaperSlot(
            "11",
            9,
            "three-set Venn from the totals — the diagram, at least two, independence",
            problem_id="venn_totals_independence",
            parts=(
                PartPick("diagram", 3, "1"),
                PartPick("at_least_two", 2, "2"),
                PartPick("independence", 4, "3"),
            ),
        ),
        # Question 12 — one stem: a letter-digit-letter-digit code. 12.1 counts
        # with repeats, 12.2 under four rules slot by slot, 12.3 the percentage
        # rise when one rule is dropped. Hand-marked: the slot-by-slot set-up.
        PaperSlot(
            "12",
            8,
            "codes counted slot by slot — free, under rules, one rule dropped",
            problem_id="code_slot_counting",
            parts=(
                PartPick("free", 2, "1"),
                PartPick("restricted", 4, "2"),
                PartPick("relaxed", 2, "3"),
            ),
        ),
    ),
)

# 2025 November P1 — built a whole question per family as the 2026-11-19 re-triage
# planned (docs/past-paper-coverage/2025_nov_p1.md). Numbers and marks are held to
# tests/skeletons/2025_nov_p1.json; the build order is on the board card
# nov2025-p1-build.
_NOV2025_P1 = PaperSpec(
    title="Mathematics P1 · November 2025",
    source="2025 November P1",
    slots=(
        # Question 1 — equations. 1.1.1 is the read-off-the-factors skill 2024 Nov
        # P1 1.1.1 was built for: the source's two binomials are one of its shapes.
        PaperSlot(
            "1.1.1",
            2,
            "quadratic — read the roots off a factorised equation",
            problem_id="factorised_roots",
        ),
        # Printed with terms on both sides, as the source prints it: collecting to
        # standard form and the substitution are the two hand marks.
        PaperSlot(
            "1.1.2",
            4,
            "quadratic — collect to standard form, then the formula",
            problem_id="quadratic_formula",
            auto_marks=2,
            display="rearrange",
        ),
        # The p/q sibling (7790115): the source's 8x² > 2x has the critical value
        # 1/4, so a non-monic factorising before the sign analysis. Printed
        # unrearranged; collecting is the hand mark.
        PaperSlot(
            "1.1.3",
            4,
            "quadratic inequality — collect, factorise, then the sign analysis",
            problem_id="quadratic_inequality_rational",
            auto_marks=3,
            display="rearrange",
        ),
        # A non-monic quadratic in k^x, so a fractional u and a negative x: the
        # sibling built for it. All four marks are graded decisions.
        PaperSlot(
            "1.1.4",
            4,
            "exponential equation — non-monic in k^x, a fractional u",
            problem_id="exponential_equation_lead",
        ),
        # A radical inside a radical, the sibling built for it: x with its
        # selection graded, the two squarings, the isolation and the standard
        # form by hand.
        PaperSlot(
            "1.1.5",
            5,
            "a radical inside a radical — square, isolate, square again, reject",
            problem_id="nested_radical_equation",
            auto_marks=1,
        ),
        PaperSlot(
            "1.2",
            6,
            "simultaneous equations stated in words — a line and a product",
            problem_id="nonlinear_simultaneous_words",
            auto_marks=2,
        ),
        # Question 2 whole — two siblings built for it. 2.1: t from equal ratios
        # (the show-that, hand-marked), then r and Tₙ as a single power, then S∞.
        # 2.2: Σ with k below; the other root of k's quadratic is never whole.
        PaperSlot(
            "2.1",
            8,
            "geometric series in t — show t, a term as a power, the sum to infinity",
            problem_id="geo_series_in_t",
            parts=(
                PartPick("t", 3, "1"),
                PartPick("term", 3, "2"),
                PartPick("s_inf", 2, "3"),
            ),
        ),
        PaperSlot(
            "2.2",
            7,
            "arithmetic sigma with an unknown lower limit — a term difference, then k",
            problem_id="arith_sigma_lower_limit",
            parts=(
                PartPick("diff", 2, "1"),
                PartPick("k", 5, "2"),
            ),
        ),
        # Question 3 whole — quad_pattern_context_max, built for it: a quadratic
        # pattern in context, drawn from its turning step. 3.2 is a show-that
        # (hand-marked); the n = −b/2a and symmetry set-ups are hand marks.
        PaperSlot(
            "3",
            10,
            "quadratic pattern in context — next value, Tₙ, the maximum, a value again",
            problem_id="quad_pattern_context_max",
            parts=(
                PartPick("next", 2, "1"),
                PartPick("general", 3, "2"),
                PartPick("max", 3, "3"),
                PartPick("again", 2, "4"),
            ),
        ),
        # Question 4 whole — log_inverse_shifted_range, built for it: f = log_{1/n} x
        # drawn, t at a whole power of n, A, f⁻¹ by the swap, its asymptote, its
        # sketch (hand-marked in full), and the range of f⁻¹ moved right. The swap
        # and the sketch are the hand marks.
        PaperSlot(
            "4",
            10,
            "log with a unit-fraction base — a point, the inverse, its sketch, a "
            "shifted range",
            problem_id="log_inverse_shifted_range",
            parts=(
                PartPick("t", 1, "1"),
                PartPick("intercept", 1, "2"),
                PartPick("inverse", 2, "3"),
                PartPick("asymptote", 1, "4"),
                PartPick("sketch", 3, "5"),
                PartPick("shifted_range", 2, "6"),
            ),
        ),
        # Question 5 whole — parabola_at_hyperbola_centre, built for it: g's domain,
        # f's range, the two x-sets, f shown (by hand), M, T and MT, the tangent at D.
        PaperSlot(
            "5",
            18,
            "a parabola turning where a hyperbola's asymptotes meet",
            problem_id="parabola_at_hyperbola_centre",
            parts=(
                PartPick("domain", 1, "1"),
                PartPick("range", 1, "2"),
                PartPick("g_below", 2, "3.1"),
                PartPick("below_d", 2, "3.2"),
                PartPick("show", 3, "4"),
                PartPick("mt", 6, "5"),
                PartPick("tangent", 3, "6"),
            ),
        ),
        # Question 6 whole — hyperbola_from_line_meetings, built for it: g through
        # the foot of f's vertical asymptote, f from where g meets it. −p, a and q
        # are engine-graded; q = h + c, f in c, the x_f substitution and the
        # translation are hand-marked.
        PaperSlot(
            "6",
            8,
            "hyperbola and line — f from where g meets it, then a translation",
            problem_id="hyperbola_from_line_meetings",
            parts=(
                PartPick("x_int", 1, "1"),
                PartPick("equation", 5, "2"),
                PartPick("shift", 2, "3"),
            ),
        ),
        # Question 7 — finance. 7.1 and 7.2 fit as-is; 7.2 is the id's own anchor.
        PaperSlot(
            "7.1",
            2,
            "compound growth of a price",
            problem_id="finance_appreciation",
        ),
        PaperSlot(
            "7.2",
            4,
            "future value of an annuity, quarterly deposits",
            problem_id="finance_fv_annuity_amount",
        ),
        # A loan with its first payments missed: A, n and the months graded, the
        # substitution and the logs by hand; then n − ⌊n⌋, the balance and the
        # final payment graded, the balance's substitution by hand.
        PaperSlot(
            "7.3",
            9,
            "a loan with missed payments: the months, then the final payment",
            problem_id="loan_deferred_final_payment",
            parts=(PartPick("months", 5, "1"), PartPick("final", 4, "2")),
        ),
        # Question 8 — calculus. 8.1 is a line, so its own small generator: the
        # numerator bh and f′ graded, f(x + h) and the substitution by hand.
        PaperSlot(
            "8.1",
            4,
            "differentiate a line from first principles",
            problem_id="derivative_first_principles_linear",
            auto_marks=2,
        ),
        # The source's is a two-term quartic with no constant; ours is degree 2 or
        # 3 with one. Same move, power rule term by term, at the same 2 marks.
        PaperSlot(
            "8.2.1",
            2,
            "differentiate a polynomial",
            problem_id="derivative_polynomial",
        ),
        # Split over the monomial first (the two hand marks), then the power rule.
        PaperSlot(
            "8.2.2",
            4,
            "differentiate a polynomial over a power of x, split first",
            problem_id="derivative_split_quotient",
            auto_marks=2,
        ),
        # Question 9 whole — cubic_product_sign_line, built for it: E (the
        # derivative and its zeros by hand), the concave-down set, A and C from B
        # then the f·f″ set, and the t between the two tangents of gradient m.
        PaperSlot(
            "9",
            17,
            "a cubic from its roots — a turning point, concavity, f·f″ < 0, a line",
            problem_id="cubic_product_sign_line",
            parts=(
                PartPick("turning_point", 4, "1"),
                PartPick("concave", 3, "2"),
                PartPick("product", 4, "3"),
                PartPick("line", 6, "4"),
            ),
        ),
        # Question 10 whole — cylinder_rolled_sheet, built for it: the volume
        # shown (all hand-marked), then V′ and x graded with V′ = 0 by hand. The
        # source's figure (sheet and cylinder) is put in words: which sides join.
        PaperSlot(
            "10",
            6,
            "a sheet rolled into a cylinder — its volume, then the greatest",
            problem_id="cylinder_rolled_sheet",
            parts=(
                PartPick("volume", 3, "1"),
                PartPick("max", 3, "2"),
            ),
        ),
        # Question 11.1 whole — two_way_independent_cell, built for it: e from
        # independence (the two probabilities graded, the product rule by hand),
        # then b and the joint probability (the first total, d or c, by hand).
        PaperSlot(
            "11.1",
            6,
            "a two-way table with independent events — a total, then a probability",
            problem_id="two_way_independent_cell",
            parts=(
                PartPick("show", 3, "1"),
                PartPick("joint", 3, "2"),
            ),
        ),
        # Question 11.2 — tree_total_backwards: the forward tree read from its far
        # end. The two branch products and "= q" are hand-marked; the count is
        # engine-graded.
        PaperSlot(
            "11.2",
            4,
            "total probability solved backwards — a conditional ratio, to a count",
            problem_id="tree_total_backwards",
            auto_marks=1,
        ),
        # Question 11.3 whole — line_order_gap_arrangement, a sibling of the served
        # line_gap_arrangement with the pair's order fixed: (n − 1)!, then m or
        # more between, a row per place of the first. The n! in the denominator is
        # hand-marked; the rest is engine-graded.
        PaperSlot(
            "11.3",
            6,
            "a finishing order — a pair straight after, then m or more between",
            problem_id="line_order_gap_arrangement",
            parts=(
                PartPick("block", 2, "1"),
                PartPick("at_least", 4, "2"),
            ),
        ),
    ),
)

# 2023 November P1 — built cold, after axes A–D (2026-09-27), as the test of whether
# they generalise: nothing was added to the library for it. Same conventions as the
# 2024 drafts above — a STAND-IN names what differs from the source, and a question
# left out says why. The number to compare is the 2026-09-13 triage
# (docs/past-paper-coverage/2023_nov_p1.md), not 2024's.
_NOV2023_P1 = PaperSpec(
    title="Mathematics P1 · November 2023",
    source="2023 November P1",
    slots=(
        # Question 1. The source's 1.1.1 is monic and asks for the factors and the
        # roots — both graded.
        PaperSlot(
            "1.1.1",
            3,
            "quadratic — factorise and solve",
            problem_id="quadratic_factor",
        ),
        # The source prints ax² + bx = k: collecting is the first hand mark (axis A).
        PaperSlot(
            "1.1.2",
            4,
            "quadratic — collect to standard form, then the formula",
            problem_id="quadratic_formula",
            auto_marks=2,
            display="rearrange",
        ),
        # The source's radical is already alone on its side, as ours prints it.
        PaperSlot(
            "1.1.3",
            4,
            "surd equation — square, reject the extraneous root",
            problem_id="surd_equation",
            auto_marks=3,
        ),
        # The source prints terms on both sides and pays a mark for collecting them:
        # the hand mark, with the collecting line in the memo. (It was held out
        # until quadratic_inequality had this display.)
        PaperSlot(
            "1.1.4",
            4,
            "quadratic inequality — collect to one side, then the sign analysis",
            problem_id="quadratic_inequality",
            auto_marks=3,
            display="rearrange",
        ),
        # Question 1.2 whole — reciprocal_simultaneous, built for it: a line and
        # p/x + q/y = k, cleared by xy to a quadratic. The x-values and y-values are
        # engine-graded; isolating, substituting and the standard form are
        # hand-marked.
        PaperSlot(
            "1.2",
            5,
            "nonlinear simultaneous equations",
            problem_id="reciprocal_simultaneous",
            auto_marks=2,
        ),
        # Question 1.3 whole — exponential_equation_two_unknowns, built for it: two
        # sides on two primes, each factored to a bracket that is a power of the
        # other prime. (m, n) and m + n are engine-graded; the factoring and the
        # prime bases are hand-marked.
        PaperSlot(
            "1.3",
            4,
            "two bases, two integer exponents — factor, match prime powers, m + n",
            problem_id="exponential_equation_two_unknowns",
            auto_marks=2,
        ),
        #
        # Question 2.1 — one arithmetic series asked three ways, on one stem.
        PaperSlot(
            "2.1",
            8,
            "arithmetic series — a far term, its sum, which term takes a value",
            problem_id="arithmetic_series",
            parts=(
                PartPick("term", suffix="1"),
                PartPick("sum", suffix="2"),
                PartPick("which_term", suffix="3"),
            ),
        ),
        # Question 2.2 — three show-thats on one quadratic pattern, given T₁ and
        # its first two first differences. The printed results are never graded:
        # only the last first difference added, and Tₙ′ with its boundary.
        PaperSlot(
            "2.2",
            8,
            "quadratic pattern — show a term, the general term, that it is monotone",
            problem_id="quad_pattern_show",
            parts=(
                PartPick("show_term", suffix="1"),
                PartPick("show_general", suffix="2"),
                PartPick("show_monotone", suffix="3"),
            ),
        ),
        #
        # Question 3, whole.
        PaperSlot(
            "3.1",
            5,
            "geometric series — the general term, a Σ of it solved for k",
            problem_id="geo_sigma_upper_limit",
            parts=(
                PartPick("general_term", 1, "1"),
                PartPick("sigma_limit", 4, "2"),
            ),
        ),
        # S_N, S∞ and a graded; the equation and its cleared form by hand
        PaperSlot(
            "3.2",
            5,
            "arithmetic and geometric sequences with one first term — find it",
            problem_id="linked_series_first_term",
            auto_marks=3,
        ),
        # Question 4 whole — exponential_and_line, built for it: f = b^x − c on a
        # restricted domain, the line h through its intercepts, g = f + c and g⁻¹.
        PaperSlot(
            "4",
            14,
            "An exponential on a restricted domain, a line, and the log inverse",
            problem_id="exponential_and_line",
            parts=(
                PartPick("asymptote", 1, "1"),
                PartPick("x_intercept", 2, "2"),
                PartPick("line_equation", 3, "3"),
                PartPick("vertical_distance", 3, "4"),
                PartPick("shifted", 1, "5"),
                PartPick("inverse_domain", 2, "6"),
                PartPick("inverse_equation", 2, "7"),
            ),
        ),
        #
        # Question 5 whole — parabola_hyperbola, built for it: f in vertex form and
        # g = d/x through f's turning point, a line h = mx + k for 5.6 and 5.7.
        PaperSlot(
            "5",
            18,
            "A parabola and a hyperbola through its turning point",
            problem_id="parabola_hyperbola",
            parts=(
                PartPick("turning_point", 2, "1"),
                PartPick("c_point", 2, "2"),
                PartPick("d_value", 1, "3"),
                PartPick("g_range", 1, "4"),
                PartPick("product_sign", 3, "5"),
                PartPick("k_no_meet", 5, "6"),
                PartPick("shift_to_tangent", 4, "7"),
            ),
        ),
        #
        # Question 6.1 whole — monthly_growth_rate, built for it (2026-11-14): a
        # deposit grown over some months, r to one decimal place, then the
        # effective rate from that r. Both answers are engine-graded; the formula,
        # the substitution and the root are hand-marked.
        PaperSlot(
            "6.1",
            5,
            "compound interest over months — the nominal rate, then the effective",
            problem_id="monthly_growth_rate",
            parts=(
                PartPick("rate", 3, "1"),
                PartPick("effective", 2, "2"),
            ),
        ),
        PaperSlot(
            "6.2.1",
            2,
            "straight-line depreciation — years to a value of zero",
            problem_id="finance_depreciation_to_zero",
        ),
        PaperSlot(
            "6.2.2",
            4,
            "sinking fund — the monthly deposit for a target",
            problem_id="finance_fv_annuity_deposit",
        ),
        PaperSlot(
            "6.3",
            5,
            "withdrawals — how many full ones a fund pays",
            problem_id="finance_pv_annuity_n",
        ),
        # Question 7 — calculus. The source's 7.1 is a bare ax², which
        # derivative_first_principles reaches (b = c = 0).
        PaperSlot(
            "7.1",
            5,
            "derivative from first principles",
            problem_id="derivative_first_principles",
        ),
        PaperSlot(
            "7.2.1",
            2,
            "differentiate a polynomial",
            problem_id="derivative_polynomial",
        ),
        # The source's cube root of x² and a negative power: the rational-power
        # card built for 2024's 8.1.2.
        PaperSlot(
            "7.2.2",
            3,
            "differentiate a root of a power and a negative power",
            problem_id="derivative_rules_rational_power",
            # 3 marks, all engine-graded: the rewrite-as-powers line earns no hand
            # mark here (2024 Nov 8.1.2 and 2026 MJ 7.2.2 pay one for it).
            hand_ticks=(("rewrite", 0),),
        ),
        # 7.3 — cubic_positive_gradient, built for it (2026-11-11): f′ against 0,
        # surd critical values (the user's OK, 2026-11-11), the sign from f′'s shape.
        PaperSlot(
            "7.3",
            3,
            "where the tangent to a cubic has a positive or negative gradient",
            problem_id="cubic_positive_gradient",
        ),
        #
        # Question 8 whole — cubic_inflection_tangent, built for it (2026-11-04): f
        # printed expanded and factorised, on cubic_double_root's stems. 8.2 (the
        # sketch, 2026-11-12) is hand-marked; its memo draws the graph.
        PaperSlot(
            "8",
            18,
            "cubic — turning points, a sketch, k for three roots, the tangent at "
            "the inflection and its angle",
            problem_id="cubic_inflection_tangent",
            parts=(
                PartPick("turning_points", suffix="1"),
                PartPick("sketch", suffix="2"),
                PartPick("k_three_roots", suffix="3"),
                PartPick("tangent", suffix="4"),
                PartPick("inclination", suffix="5"),
            ),
        ),
        # Question 9 whole — poster_margins, built for it (2026-11-11): a printed
        # rectangle inside page margins; the show-that for the page's area (the
        # other side engine-graded, the product and expansion hand-marked), then
        # the x that minimises it (A′ and x engine-graded, A′ = 0 hand-marked).
        PaperSlot(
            "9",
            6,
            "optimisation — show a page's area inside its margins, then minimise it",
            problem_id="poster_margins",
            parts=(
                PartPick("show", 3, "1"),
                PartPick("minimise", 3, "2"),
            ),
        ),
        # Question 10 — probability. 10.1 is filled flat: the source's two parts
        # share P(A) and P(B).
        PaperSlot(
            "10.1.1",
            2,
            "independent events — both occur",
            problem_id="independent_intersection",
            auto_marks=1,
        ),
        PaperSlot(
            "10.1.2",
            2,
            "independent events — at least one occurs",
            problem_id="independent_union",
            auto_marks=1,
        ),
        # Question 10.2 whole — conditional_tree, built for it (2026-11-12): three
        # percentages, the tree (its three complements engine-graded; the memo
        # draws it), then the second event or its complement (the source's),
        # whose value is engine-graded.
        PaperSlot(
            "10.2",
            6,
            "tree diagram from percentages — draw it, then the chance of an outcome",
            problem_id="conditional_tree",
            parts=(
                PartPick("tree", 3, "1"),
                PartPick("total", 3, "2"),
            ),
        ),
        # Question 10.3 whole — line_gap_arrangement, built for it: n in a line,
        # n!, then the chance of exactly k between a named pair (block positions,
        # × 2 for the pair's order, (n − 2)! for the rest). n! and the probability
        # are engine-graded; the three counting steps are hand-marked.
        PaperSlot(
            "10.3",
            5,
            "arrangements in a line — all of them, and a pair k apart",
            problem_id="line_gap_arrangement",
            parts=(
                PartPick("all", 1, "1"),
                PartPick("gap", 4, "2"),
            ),
        ),
    ),
)

# 2023 November P2 — built cold on the same terms as the P1 above. P2's triage
# classed only 3 marks as fitting as-is; most of what follows is compound picks and
# flat stand-ins on 2024 P2's pattern, plus the hand-marked static pools where the
# source asks a proof the pools already hold.
_NOV2023_P2 = PaperSpec(
    title="Mathematics P2 · November 2023",
    source="2023 November P2",
    slots=(
        # Question 1 whole — regression_spread: the line, a prediction, r and the
        # band it names, then a second data set's mean, σ and a count below x̄ − σ,
        # in the source's order. Our own context (a café's drinks against the
        # day's temperature; the staff's tips). The 12 headline marks split 8
        # engine-graded (B, A, the prediction, r, its meaning, the mean, σ, the
        # count) + 4 hand-marked (the equation, the substitution, Σx / n, x̄ − σ).
        PaperSlot(
            "1",
            12,
            "regression — line, prediction, r and its meaning; mean, σ, a count",
            problem_id="regression_spread",
            parts=(
                PartPick("line", 3, "1"),
                PartPick("predict", 2, "2"),
                PartPick("r", 1, "3"),
                PartPick("interpret", 1, "4"),
                PartPick("mean", 2, "5.1"),
                PartPick("sd", 1, "5.2"),
                PartPick("below", 2, "5.3"),
            ),
        ),
        # Question 2 whole — grouped_absent: the cumulative column, n, a count below
        # a boundary, and k absentees split evenly across two classes found from the
        # new estimated mean, in the source's order. Our own context (books read).
        # The 8 headline marks split 5 engine-graded (the column's two halves, n,
        # the count, k) + 3 hand-marked (Σfx, the mean equation, solving it).
        PaperSlot(
            "2",
            8,
            "grouped data — cumulative column, n, a count below, absentees k",
            problem_id="grouped_absent",
            parts=(
                PartPick("cumulative", 2, "1"),
                PartPick("n", 1, "2"),
                PartPick("below", 1, "3"),
                PartPick("k", 4, "4"),
            ),
        ),
        # Question 3 whole — right_triangle_circumcentre, a COMPOUND built for it
        # (2026-11-09): the triangle LSN by its vertices, right-angled at L, and
        # θ the inclination of SN; SL in surd form, m_SN, θ, LN̂S from the
        # inclinations, the parallel through L, the area from the legs, P as the
        # midpoint of the diameter SN, and LP̂S as twice LN̂S, in the source's
        # order. The 20 headline marks split 11 engine-graded (SL, m_SN, θ, m_LN,
        # LN̂S, the line, LN, the area, P's two coordinates, LP̂S) + 9 hand-marked
        # (the formulas and substitutions, tan θ, α, the reasons).
        PaperSlot(
            "3",
            20,
            "right-angled triangle — side, gradient, θ, LN̂S, parallel, area, P, LP̂S",
            problem_id="right_triangle_circumcentre",
            parts=(
                PartPick("side", 2, "1"),
                PartPick("gradient", 2, "2"),
                PartPick("inclination", 2, "3"),
                PartPick("angle_n", 3, "4"),
                PartPick("parallel", 3, "5"),
                PartPick("area", 3, "6"),
                PartPick("centre", 3, "7"),
                PartPick("angle_p", 2, "8"),
            ),
        ),
        # Question 4 whole — a COMPOUND built for it (2026-11-02): the small circle
        # about O, the large one about G(t; 0), the common tangent DF and E its
        # midpoint, in the source's six parts.
        PaperSlot(
            "4",
            20,
            "two circles — p, F, the common tangent, t, the large circle, k",
            problem_id="circle_common_tangent",
            parts=(
                PartPick("p", 2, "1"),
                PartPick("f", 3, "2"),
                PartPick("tangent", 4, "3"),
                PartPick("t", 3, "4"),
                PartPick("large_circle", 4, "5"),
                PartPick("translate", 4, "6"),
            ),
        ),
        # Question 5.1 whole — ratio_double_reduction: sin θ or cos θ given on an
        # interval of two quadrants; the other ratio (a surd as a rule, as the
        # source's), sin 2θ, and a ratio of an angle past 360°, all engine-graded
        # on the exact value.
        PaperSlot(
            "5.1",
            9,
            "one ratio — the other ratio, sin 2θ, a reduction past 360°",
            problem_id="ratio_double_reduction",
            parts=(
                PartPick("other", 3, "1"),
                PartPick("double", 3, "2"),
                PartPick("reduce", 3, "3"),
            ),
        ),
        # Question 5.2 whole — quotient_identity: a quotient that simplifies to
        # 1 ∓ sin x or 1 ∓ cos x; prove it (4, hand-marked), where it is undefined
        # on an interval (2) and the minimum of y = quotient + q (2), engine-graded.
        PaperSlot(
            "5.2",
            8,
            "a quotient identity — prove it, where it is undefined, its minimum",
            problem_id="quotient_identity",
            parts=(
                PartPick("prove", 4, "1"),
                PartPick("undefined", 2, "2"),
                PartPick("minimum", 2, "3"),
            ),
        ),
        # Question 5.3 whole — sine_compound_equation: derive sin(A ∓ B) from
        # cos(A − B) (3), then the general solution of an equation whose left side
        # is that expansion (5). Both hand-marked, as the other general solutions.
        PaperSlot(
            "5.3",
            8,
            "derive sin(A ± B), then a general solution with it",
            problem_id="sine_compound_equation",
            parts=(
                PartPick("derive", 3, "1"),
                PartPick("general", 5, "2"),
            ),
        ),
        # Question 5.4 whole — triple_angle_quotient: f 3x ± f x over 1 ± cos 2x or
        # a second such sum, to a single ratio. The answer (1) is engine-graded
        # under the single-ratio form gate; the working (5) is hand-marked.
        PaperSlot(
            "5.4",
            6,
            "f 3x ± f x over 1 ± cos 2x, to a single trig ratio",
            problem_id="triple_angle_quotient",
            auto_marks=1,
        ),
        # Question 6 whole — sine_and_shifted_cosine: a·sin(bx) and c·cos(x + θ) on
        # [0°; 180°], with the period, g's range on the window, where f·g has a
        # sign, where f + e ≤ 0 (or ≥ 0), the k with D(k; d) on p = −f, and g
        # shifted to a single ±sin x or ±cos x, in the source's order. The 12
        # headline marks split 10 engine-graded + 2 hand-marked (evaluating g at
        # the ends and turning point; the equation p(k) = d).
        PaperSlot(
            "6",
            12,
            "trig graphs — period, range, a product's sign, f ≤ −e, a point, a shift",
            problem_id="sine_and_shifted_cosine",
            parts=(
                PartPick("period", 1, "1"),
                PartPick("range", 2, "2"),
                PartPick("prod", 2, "3.1"),
                PartPick("level", 2, "3.2"),
                PartPick("k", 3, "4"),
                PartPick("shift", 2, "5"),
            ),
        ),
        # Question 7 whole — mast_area_angle: a mast over a horizontal triangle of
        # area q; a side in letters by the area rule, the show-that for the mast,
        # and the triangle's angle from numbers (acute, or obtuse as a curveball).
        # The 7 headline marks split 2 engine-graded (the side's expression, α) +
        # 5 hand-marked (the area rule, the show-that, the substitution).
        PaperSlot(
            "7",
            7,
            "3-D — a side by the area rule, show the mast's height, the angle",
            problem_id="mast_area_angle",
            parts=(
                PartPick("side", 2, "1"),
                PartPick("show", 2, "2"),
                PartPick("angle", 3, "3"),
            ),
        ),
        #
        # 8.1 — the angle-at-the-centre proof is in this hand-marked pool, which
        # draws one of its circle-theorem proofs.
        PaperSlot(
            "8.1",
            5,
            "prove a circle theorem (hand-marked — outside the variable set)",
            static=_Q9_CIRCLE_PROOFS,
        ),
        #
        # 8.2 — the angle at the centre and the angle at C as expressions in x;
        # Â by the centre, opposite angles, solve. Engine-graded: the value (1).
        # Hand-marked (4): the two statements with their reasons.
        PaperSlot(
            "8.2",
            5,
            "circle — the centre and a cyclic quad in x, solve for x",
            problem_id="centre_cyclic_quad_in_x",
            auto_marks=1,
        ),
        #
        # 8.3 — chord_through_small_circle: OM̂B in the smaller circle's semicircle,
        # then MB = ½AB and Pythagoras for OB (the source's) or OM. Engine-graded:
        # 90° with its reason (2) and the length (1); the working by hand (3).
        PaperSlot(
            "8.3",
            6,
            "circle — a chord through a smaller circle: the right angle, a length",
            problem_id="chord_through_small_circle",
            parts=(
                PartPick("right", 2, "1"),
                PartPick("length", 4, "2"),
            ),
        ),
        #
        # 9 — parallelogram_produced_side: AD produced to E, EB crossing DC at F.
        # FB (the source's) or EF by the prop theorem, △EDF ||| △EAB, then FC
        # (the source's) or DF from it; the ratio is printed as AD : DE (the
        # source's) or AD : AE. Engine-graded: the two lengths (1 each); the
        # statements, reasons and the proof by hand (7).
        PaperSlot(
            "9",
            9,
            "a parallelogram with a side produced — proportion, similar triangles, "
            "a length",
            problem_id="parallelogram_produced_side",
            parts=(
                PartPick("prop", 3, "1"),
                PartPick("similar", 3, "2"),
                PartPick("length", 3, "3"),
            ),
        ),
        #
        # 10 — isosceles_cyclic_two_tangents: PQRS cyclic with PQ = PR, the
        # tangents at P and R meeting at A on QS produced. Prove Ŝ₂ = Ŝ₃ (our
        # numbering; the source's Ŝ₃ = Ŝ₄), SMRC cyclic, and RP tangent to the
        # circle PSA. One shape setting (t), the letters and the pose vary.
        # All 15 marks by hand.
        PaperSlot(
            "10",
            15,
            "an isosceles cyclic quad and two tangents — three riders",
            problem_id="isosceles_cyclic_two_tangents",
            parts=(
                PartPick("equal", 5, "1"),
                PartPick("cyclic", 4, "2"),
                PartPick("tangent", 6, "3"),
            ),
        ),
    ),
)

# 2026 May/June P1 — built cold (2026-10-15), as 2023 was: nothing added to the
# library for it. The parts were read off the corpus tags
# (docs/corpus-tags/2026_may_p1.yaml), which carry each part's object, what it asks
# and the memo's per-op marks; there is no separate coverage triage for it.
_MJ2026_P1 = PaperSpec(
    title="Mathematics P1 · May/June 2026",
    source="2026 May/June P1",
    slots=(
        # Question 1. The source's 1.1.1 is a difference of squares; ours factorises
        # a monic trinomial, grading the factors, with the roots the hand mark.
        PaperSlot(
            "1.1.1",
            2,
            "quadratic — factorise and solve",
            problem_id="monic_factorise",
            auto_marks=1,
        ),
        PaperSlot(
            "1.1.2",
            3,
            "quadratic — formula, two decimal places",
            problem_id="quadratic_formula",
            auto_marks=2,
        ),
        # The source prints terms on both sides, and its standard form flips the
        # sign: the collecting mark is the hand mark.
        PaperSlot(
            "1.1.3",
            4,
            "quadratic inequality — collect to one side, then the sign analysis",
            problem_id="quadratic_inequality",
            auto_marks=3,
            display="rearrange",
        ),
        # The source's radical shares its side with a term: isolating it is a mark.
        PaperSlot(
            "1.1.4",
            4,
            "surd equation — isolate, square, reject the extraneous root",
            problem_id="surd_equation",
            auto_marks=3,
            display="rearrange",
        ),
        # STAND-IN (given): the source's linear equation arrives as an exponential
        # one (equal bases, add the exponents) before the same substitution chain.
        PaperSlot(
            "1.2",
            6,
            "nonlinear simultaneous equations",
            problem_id="nonlinear_simultaneous",
            auto_marks=4,
            stand_in="given",
        ),
        # 1.3 — surd_identity_coefficients, built for it (2026-10-20): a conjugate
        # product and an unsimplified surd equal to linear parts in p and a. The
        # expansion line is the hand mark.
        PaperSlot(
            "1.3",
            4,
            "surd identity — equate the rational and surd parts",
            problem_id="surd_identity_coefficients",
            auto_marks=3,
        ),
        #
        # Question 2.1 — arith_series_term_sum_sigma, built for it (2026-10-20):
        # the whole question, one series. 2.1.2 is the source's show-that on 2 seeds
        # in 3 and asks for Sₙ outright on the rest. 2.1.3's Σ runs from part-way to
        # the term found in 2.1.1, as the source's does.
        PaperSlot(
            "2.1",
            6,
            "arithmetic series — which term, Sₙ in terms of n, a Σ from part-way",
            problem_id="arith_series_term_sum_sigma",
            parts=(
                PartPick("term", suffix="1"),
                PartPick("sum_formula", suffix="2", show="sum_formula_show"),
                PartPick("sigma", suffix="3"),
            ),
        ),
        # Question 2.2 — quad_pattern_in_x, built for it (2026-10-19): the whole
        # question. 2.2.2 is the source's show-that, x given, on 2 seeds in 3 and
        # asks for the general term outright on the rest. 2.2.3's target is
        # "less than" or "greater than" by the sign of the second difference.
        PaperSlot(
            "2.2",
            11,
            "quadratic pattern with x — x, Tₙ, the first differences summed",
            problem_id="quad_pattern_in_x",
            parts=(
                PartPick("x", suffix="1"),
                PartPick("general", suffix="2", show="general_show"),
                PartPick("n_sum", suffix="3"),
            ),
        ),
        # Question 3 — slow_clock_series, built for it (2026-10-20): the whole
        # question, one geometric series from words (two clocks). 3.2's later time
        # is reached in half the draws, so "never" is not a given.
        PaperSlot(
            "3",
            7,
            "geometric series from words — a slowing clock, then S∞ against a time",
            problem_id="slow_clock_series",
            parts=(PartPick("time", suffix="1"), PartPick("ever", suffix="2")),
        ),
        # Question 4 — parabola_and_exponential, built for it (2026-10-18): the whole
        # question. 4.2 asks "increasing" or "decreasing" by the draw, and 4.4's
        # "positive roots" turns "negative" when D is left of the y-axis. 4.7 (a
        # reason) and 4.9 (a sketch) are hand-marked throughout.
        PaperSlot(
            "4",
            21,
            "parabola and exponential — D on the asymptote, DT, a log inverse",
            problem_id="parabola_and_exponential",
            parts=(
                PartPick("turning_point", suffix="1"),
                PartPick("monotone", suffix="2"),
                PartPick("roots", suffix="3"),
                PartPick("k_roots", suffix="4"),
                PartPick("range", suffix="5"),
                PartPick("base_q", suffix="6"),
                PartPick("is_function", suffix="7"),
                PartPick("h_inverse", suffix="8"),
                PartPick("sketch", suffix="9"),
            ),
        ),
        # Question 5 — hyperbola_and_line, built for it (2026-10-17): the whole
        # question. 5.6 says where the right angle is (at D); the source leaves it
        # open and its memo accepts the right angle on g too, a second k pair.
        PaperSlot(
            "5",
            16,
            "hyperbola and line — intercepts, the axis h, f + g ≥ 0, k from an area",
            problem_id="hyperbola_and_line",
            parts=(
                PartPick("domain", suffix="1"),
                PartPick("B", suffix="2.1"),
                PartPick("A", suffix="2.2"),
                PartPick("h", suffix="3"),
                PartPick("g_h", suffix="4"),
                PartPick("f_plus_g", suffix="5"),
                PartPick("k_area", suffix="6"),
            ),
        ),
        # Question 6. 6.1 compounds half-yearly over two years; our menu draws
        # monthly or quarterly over whole years.
        PaperSlot(
            "6.1",
            3,
            "compound interest — the nominal rate from growth",
            problem_id="finance_compound_periodic_rate",
        ),
        # The source asks for the deposit, a ninth of the loan; ours stops at the
        # loan. The deposit line and the term are the hand marks.
        PaperSlot(
            "6.2.1",
            5,
            "home loan — the amount from the instalment",
            problem_id="finance_pv_annuity_amount",
            auto_marks=3,
        ),
        # 6.2.2 — home_loan_term_total, built for it (2026-10-20): (a) and (b)
        # whole, the loan a price less a deposit, the term in years, then the
        # instalments by a whole year plus the deposit.
        PaperSlot(
            "6.2.2",
            8,
            "home loan with a deposit — the term in years, the total paid",
            problem_id="home_loan_term_total",
            parts=(PartPick("term", suffix="(a)"), PartPick("total", suffix="(b)")),
        ),
        #
        # Question 7.
        PaperSlot(
            "7.1",
            5,
            "derivative from first principles",
            problem_id="derivative_first_principles",
        ),
        PaperSlot(
            "7.2.1",
            2,
            "differentiate a polynomial",
            problem_id="derivative_polynomial",
        ),
        PaperSlot(
            "7.2.2",
            4,
            "differentiate a root of a power and a quotient, as powers",
            problem_id="derivative_rules_rational_power",
            auto_marks=3,
        ),
        # 7.3 — cubic_graph_analysis. STAND-IN (given): the source gives only the
        # turning points and the sign of a, ours also draws the graph. 7.3.1 is
        # the paper-only stationary_x: both roots of f′ for one mark.
        PaperSlot(
            "7.3",
            5,
            "cubic from its turning points — f′ = 0, concavity, a shifted "
            "increasing set",
            problem_id="cubic_graph_analysis",
            parts=(
                PartPick("stationary_x", 1, "1"),
                PartPick("concavity", 2, "2"),
                PartPick("shifted", 2, "3"),
            ),
            stand_in="given",
        ),
        #
        # Question 8 — cubic_double_root, built for it (2026-10-19): the whole
        # question. 8.1 is the source's show-that on 2 seeds in 3, and asks for p, q
        # and r outright on the rest.
        # 8.4's tangent point is "between B and C" when the draw allows it, as the
        # source's is, else "to the left (right) of C".
        PaperSlot(
            "8",
            13,
            "cubic with a turning point on the x-axis — p, q, r, OB, inflection, a "
            "tangent",
            problem_id="cubic_double_root",
            parts=(
                PartPick("coefficients", suffix="1", show="coefficients_show"),
                PartPick("ob", suffix="2"),
                PartPick("inflection", suffix="3"),
                PartPick("tangent", suffix="4"),
            ),
        ),
        # Question 9 — cubic_level_model, built for it (2026-10-20): the whole
        # question. 9.3 asks where V is decreasing (increasing) fastest, the
        # inflection, so the endpoint the source's memo also accepts never arises.
        PaperSlot(
            "9",
            7,
            "cubic model on an interval — the start, the turning point, the fastest "
            "change",
            problem_id="cubic_level_model",
            parts=(
                PartPick("start", suffix="1"),
                PartPick("extreme", suffix="2"),
                PartPick("fastest", suffix="3"),
            ),
        ),
        # Question 10 — outfit_counting and three_event_venn, built for it
        # (2026-10-19). 10.1's restriction keeps two colours apart that can only
        # meet as a tie and a shirt, as the source's do; 10.2's diagram marks the
        # six regions the memo ticks.
        PaperSlot(
            "10.1",
            5,
            "outfits — every one, two colours kept apart, two colours only",
            problem_id="outfit_counting",
            parts=(
                PartPick("total", suffix="1"),
                PartPick("restricted", suffix="2"),
                PartPick("only_prob", suffix="3"),
            ),
        ),
        PaperSlot(
            "10.2",
            9,
            "three-event Venn — n(A) by independence, then the diagram",
            problem_id="three_event_venn",
            parts=(PartPick("n_a", suffix="1"), PartPick("diagram", suffix="2")),
        ),
    ),
)

# 2026 May/June P2 — built cold (2026-10-15) from the corpus tags
# (docs/corpus-tags/2026_may_p2.yaml), as its P1 above.
_MJ2026_P2 = PaperSpec(
    title="Mathematics P2 · May/June 2026",
    source="2026 May/June P2",
    slots=(
        # Question 1 whole — a COMPOUND from regression_outlier, all four parts on
        # one dataset. STAND-IN (given): the source prints the scatter plot and names
        # its outlier; ours prints the plot, an empty grid or the table alone, and
        # asks whether there is an outlier (about one draw in three has none).
        PaperSlot(
            "1",
            10,
            "regression — the line, a prediction, a count against one σ, an outlier",
            problem_id="regression_outlier",
            parts=(
                PartPick("line", 3, "1"),
                PartPick("predict", 2, "2"),
                PartPick("spread", 4, "3"),
                PartPick("outlier", 1, "4"),
            ),
            stand_in="given",
        ),
        # Question 2 whole — a COMPOUND from grouped_ogive (the ogive is drawn and
        # hand-marked; the memo shows it), then box_whisker_in_x.
        PaperSlot(
            "2.1",
            7,
            "grouped marks — modal class, cumulative frequency, ogive, median",
            problem_id="grouped_ogive",
            parts=(
                PartPick("modal", 1, "1"),
                PartPick("cumulative", 2, "2"),
                PartPick("ogive", 3, "3"),
                PartPick("median", 1, "4"),
            ),
        ),
        PaperSlot(
            "2.2",
            3,
            "box-and-whisker diagram in x, solved from the IQR",
            problem_id="box_whisker_in_x",
            auto_marks=2,
        ),
        #
        # Question 3 whole — a COMPOUND from parallel_lines_circle.
        PaperSlot(
            "3",
            18,
            "midpoint, parallel line, two lines meeting, circle on a diameter, angle",
            problem_id="parallel_lines_circle",
            parts=(
                PartPick("A", 3, "1"),
                PartPick("LF", 3, "2"),
                PartPick("E", 3, "3"),
                PartPick("circle", 5, "4"),
                PartPick("angle", 4, "5"),
            ),
        ),
        # Question 4 whole — a COMPOUND from circle_diameter_tangent. 4.2 is
        # the source's show-that on 2 seeds in 3 and asks for T outright on the rest.
        PaperSlot(
            "4",
            22,
            "circle — centre, a line's two points, diameter, tangent, common chord",
            problem_id="circle_diameter_tangent",
            parts=(
                PartPick("centre", 2, "1"),
                PartPick("T", 4, "2", show="T_show"),
                PartPick("V", 2, "3"),
                PartPick("grad_TR", 2, "4"),
                PartPick("tangent", 5, "5"),
                PartPick("chord", 6, "6"),
                PartPick("k_effect", 1, "7"),
            ),
        ),
        # Question 5.1 — compound_angle_collapse, built for it (2026-10-24): derive
        # one compound-angle expansion from another (hand-marked), then solve an
        # equation whose right-hand side is that expansion with x cancelling.
        PaperSlot(
            "5.1",
            6,
            "derive a compound-angle formula, hence solve",
            problem_id="compound_angle_collapse",
            parts=(PartPick("derive", 2, "1"), PartPick("solve", 4, "2")),
        ),
        # STAND-IN (given): the pool's identities, not the source's.
        PaperSlot(
            "5.2",
            5,
            "prove a trigonometric identity (hand-marked — outside the variable set)",
            static=_Q6_IDENTITY_PROOFS,
            stand_in="given",
        ),
        # 5.3 — trig_half_angle_show, built for it (2026-10-24): a show-that,
        # hand-marked throughout.
        PaperSlot(
            "5.3",
            4,
            "show a ratio as a root of a double-angle cosine (hand-marked)",
            problem_id="trig_half_angle_show",
            auto_marks=0,
        ),
        # Question 6 — reduce_to_compound_ratio and exp_trig_quadratic, built for
        # it (2026-10-25): the whole question. 6.1.2 asks sin 2θ (the source's) or
        # cos 2θ; 6.2's condition is sin x < 0 or > 0, and its general solution is
        # hand-marked (no verifier grades one yet).
        PaperSlot(
            "6.1",
            8,
            "reduce to a compound-angle ratio, hence a double angle in terms of p",
            problem_id="reduce_to_compound_ratio",
            parts=(
                PartPick("reduce", 5, "1"),
                PartPick("hence", 3, "2"),
            ),
        ),
        PaperSlot(
            "6.2",
            6,
            "an exponential equation in sin x: the general solution",
            problem_id="exp_trig_quadratic",
            auto_marks=1,
        ),
        # Question 7 — sinusoid_and_tan, built for it (2026-10-23): the whole
        # question. f is sin or cos, shifted by a multiple of 15°, either sign; 7.2
        # asks f′ ≥ 0 or ≤ 0, and 7.6 shifts g left or right. 7.3 (the sketch of g)
        # is hand-marked; its memo draws both graphs.
        PaperSlot(
            "7",
            10,
            "trig graphs — a shifted sinusoid, a tan sketch, crossings, asymptotes",
            problem_id="sinusoid_and_tan",
            parts=(
                PartPick("amplitude", suffix="1"),
                PartPick("deriv", suffix="2"),
                PartPick("sketch", suffix="3"),
                PartPick("diff", suffix="4"),
                PartPick("count", suffix="5"),
                PartPick("asymptotes", suffix="6"),
            ),
        ),
        # Question 8 — sine_rule_proof and flagpole_sine_rule_show, built for it
        # (2026-10-25): the whole question, hand-marked throughout (a proof and two
        # show-thats in letters). 8.1's letters and form vary; 8.2's h varies, and θ
        # sits at the top of the pole (the source's) or as the elevation from C.
        PaperSlot(
            "8.1",
            4,
            "prove the sine rule on a triangle on the axes (hand-marked)",
            problem_id="sine_rule_proof",
            auto_marks=0,
        ),
        PaperSlot(
            "8.2",
            6,
            "a flagpole over a horizontal triangle: two show-thats (hand-marked)",
            problem_id="flagpole_sine_rule_show",
            parts=(
                PartPick("bc", 1, "1"),
                PartPick("dc", 5, "2"),
            ),
        ),
        #
        # 9.1 — the cyclic-quad proof is in this hand-marked pool, which draws one
        # of its circle-theorem proofs.
        PaperSlot(
            "9.1",
            5,
            "prove a circle theorem (hand-marked — outside the variable set)",
            static=_Q9_CIRCLE_PROOFS,
        ),
        # 9.2 — cyclic_quad_equal_chords, built for it (2026-10-25): the source's
        # five-point figure with numbered angles. Each part's final angle and reason
        # are engine-graded; 9.2.3's triangle step (D̂₁) is its hand-marked 3rd mark.
        PaperSlot(
            "9.2",
            7,
            "five points on a circle — opposite angle, equal chords, exterior angle",
            problem_id="cyclic_quad_equal_chords",
            parts=(
                PartPick("opposite", 2, "1"),
                PartPick("equal_chords", 2, "2"),
                PartPick("exterior", 3, "3"),
            ),
        ),
        # Question 10 — semicircle_perp_chord, built for it (2026-10-25): the whole
        # question. The given is B̂₁ = x (the source's) or D̂ = x; the theorem to
        # complete is one of six the figure uses. Each angle's value is
        # engine-graded, with the theorem the chase turns on for 10.2.1 and 10.2.2;
        # the statement, the chases' first lines and the 10.3 proof are by hand.
        PaperSlot(
            "10",
            12,
            "diameter perpendicular to a chord — a theorem, three angles in x, a "
            "cyclic quad",
            problem_id="semicircle_perp_chord",
            parts=(
                PartPick("theorem", 1, "1"),
                PartPick("semicircle", 3, "2.1"),
                PartPick("same_segment", 3, "2.2"),
                PartPick("isosceles", 2, "2.3"),
                PartPick("cyclic", 3, "3"),
            ),
        ),
        # Question 11 — touching_circles_similar, built for it (2026-10-25): the
        # whole question. AD : AB is one of six ratios (the source's 1 : 3 among
        # them), the length printed is AE (the source's) or EC, and 11.3 is asked
        # as a quotient (the source's) or a product. The length's answer is
        # engine-graded; the three proofs and the steps to the length by hand.
        PaperSlot(
            "11",
            17,
            "two circles touching — two similarities, a length, a product rider",
            problem_id="touching_circles_similar",
            parts=(
                PartPick("similar", 4, "1"),
                PartPick("length", 4, "2"),
                PartPick("ratio", 4, "3"),
                PartPick("product", 5, "4"),
            ),
        ),
    ),
)

_NOV2025_P2 = PaperSpec(
    title="Mathematics P2 · November 2025",
    source="2025 November P2",
    slots=(
        # Question 1 whole — regression_depreciation, a COMPOUND built for it
        # (2026-11-22): second-hand vehicles' ages against their asking prices,
        # ages repeating; the line, a prediction at an age no vehicle has, r and
        # whether the prediction is valid, then the yearly decrease, in the
        # source's order. Our own context (vehicles listed on a website). The 8
        # headline marks split 6 engine-graded (A, B, the prediction, r, the
        # verdict, the decrease) + 2 hand-marked (the equation, the substitution).
        PaperSlot(
            "1",
            8,
            "regression — line, prediction, r and its validity, yearly decrease",
            problem_id="regression_depreciation",
            parts=(
                PartPick("line", 3, "1"),
                PartPick("predict", 2, "2"),
                PartPick("valid", 2, "3"),
                PartPick("decrease", 1, "4"),
            ),
        ),
        # Question 2 whole — cumulative_skew_missing, a COMPOUND built for it
        # (2026-11-22): a cumulative frequency table of times (the total, a count
        # between two boundaries, the histogram, the skew by mean against median),
        # then quiz scores with one withheld (the missing score, σ, the count
        # outside one σ). Our own contexts. The 12 headline marks split 6
        # engine-graded (the total, the count, the skew, the missing score, σ, the
        # count outside) + 6 hand-marked (the subtraction, the histogram's three,
        # the mean equation, the interval).
        PaperSlot(
            "2",
            12,
            "cumulative table — total, count between, histogram, skew; missing "
            "score, σ, scores outside one σ",
            problem_id="cumulative_skew_missing",
            parts=(
                PartPick("total", 1, "1.1"),
                PartPick("between", 2, "1.2"),
                PartPick("histogram", 3, "1.3"),
                PartPick("skew", 1, "1.4"),
                PartPick("outside", 5, "2"),
            ),
        ),
        # Question 3 whole — parallelogram_foot_area, a COMPOUND built for it
        # (2026-11-22) on right_triangle_circumcentre's line steps: a lattice
        # triangle PQR; QR's length, gradient, inclination and equation, the S that
        # makes PQRS a parallelogram, the foot T of the perpendicular from P, and
        # the area as QR · PT. The 18 headline marks split 12 engine-graded + 6
        # hand-marked (the substitutions, equating the lines).
        PaperSlot(
            "3",
            18,
            "lattice triangle — side, gradient, inclination, line, fourth vertex, "
            "foot of the perpendicular, parallelogram area",
            problem_id="parallelogram_foot_area",
            parts=(
                PartPick("side", 2, "1"),
                PartPick("gradient", 2, "2"),
                PartPick("inclination", 2, "3"),
                PartPick("line", 2, "4"),
                PartPick("fourth", 2, "5"),
                PartPick("foot", 5, "6"),
                PartPick("area", 3, "7"),
            ),
        ),
        # Question 4 whole — circle_tangents_apex, a COMPOUND built for it
        # (2026-11-22) on the circle and line steps: a circle cut by the x-axis,
        # its lowest point E printed and AD = (q − k); p, q shown by Pythagoras,
        # the equation, a translated gap to the y-axis, A and B, the tangent at B,
        # C where the tangents meet and AĈB. The 21 headline marks split 11
        # engine-graded + 10 hand-marked (the show-that, the working).
        PaperSlot(
            "4",
            21,
            "circle cut by the x-axis — centre from a half-chord, equation, "
            "translated gap, intercepts, tangent, apex, angle between tangents",
            problem_id="circle_tangents_apex",
            parts=(
                PartPick("p", 1, "1"),
                PartPick("q", 4, "2"),
                PartPick("circle", 2, "3"),
                PartPick("translate", 1, "4"),
                PartPick("intercepts", 3, "5"),
                PartPick("tangent", 4, "6"),
                PartPick("apex", 2, "7"),
                PartPick("angle", 4, "8"),
            ),
        ),
        # Question 5.1 — tan_given_in_k, a COMPOUND built for it (2026-11-22):
        # tan θ = k for an even, non-special θ; a co-function of 90° − θ, a
        # double-angle quotient over a disguised ±2 cos θ, and sin |2θ − 90°|, in
        # terms of k. The 11 headline marks split 2 engine-graded (the co-function
        # and the quotient) + 9 hand-marked; the compound angle is hand-marked
        # whole, as other routes to it agree only at k = tan θ.
        PaperSlot(
            "5.1",
            11,
            "tan θ = k — a co-function, a double-angle quotient and a compound "
            "angle in terms of k",
            problem_id="tan_given_in_k",
            parts=(
                PartPick("cofunction", 2, "1"),
                PartPick("quotient", 5, "2"),
                PartPick("compound", 4, "3"),
            ),
        ),
        # Question 5.2 — reduce_sqrt_real, a COMPOUND built for it (2026-11-22) on
        # the reduction step: three factors, one past a whole turn, to ± sin x or
        # ± cos x, then where √E is real on [0°; 360°]. The 6 headline marks
        # split 3 engine-graded (the ratio, the set) + 3 hand-marked (the
        # reductions).
        PaperSlot(
            "5.2",
            6,
            "three reductions past a whole turn to one ratio, then where its "
            "square root is real",
            problem_id="reduce_sqrt_real",
            parts=(
                PartPick("simplify", 4, "1"),
                PartPick("real", 2, "2"),
            ),
        ),
        # Question 6.1 — cubes_identity_proof, built for it (2026-11-23): a
        # reduction of tan times a Pythagorean square, plus the other square, equal
        # to a factored sum or difference of cubes. A proof: wholly hand-marked.
        PaperSlot(
            "6.1",
            6,
            "prove a reduction identity through a sum or difference of cubes",
            problem_id="cubes_identity_proof",
            auto_marks=0,
        ),
        # Question 6.2 — ap_trig_general_solution, built for it (2026-11-23): three
        # trig terms in an arithmetic sequence with d ≠ 0; the d = 0 root of tan x
        # rejected; the general solution. The 7 headline marks split 2
        # engine-graded (the tan values, x₀) + 5 hand-marked (the setting up, the
        # factorising, the rejection, the general form).
        PaperSlot(
            "6.2",
            7,
            "three trig terms in an arithmetic sequence: the general solution",
            problem_id="ap_trig_general_solution",
            auto_marks=2,
        ),
        # Question 7 — double_angle_tan_graph, built for it (2026-11-23): f =
        # a·fn(2x) drawn, g = tan 2x ± 1 sketched; the period, f shifted 45° or
        # 90°, the range, and where a tan factor times f has a sign on one half.
        # 6 of 10 engine-graded; the sketch (3) and the sign rewrite (1) are
        # hand-marked.
        PaperSlot(
            "7",
            10,
            "a double-angle graph and a tan graph: period, shift, range, sign",
            problem_id="double_angle_tan_graph",
            parts=(
                PartPick("period", 1, "1"),
                PartPick("sketch", 3, "2"),
                PartPick("shift", 1, "3"),
                PartPick("range", 1, "4"),
                PartPick("sign", 4, "5"),
            ),
        ),
        # Question 8 — puppet_stage, built for it (2026-11-23): a vertical
        # rectangle of a given area on the edge of a horizontal base; AB from the
        # area (a show-that), AC by Pythagoras, KC by the sine rule, KÂC by the
        # cosine rule given AB = BK. 4 of 10 engine-graded; the show-that and the
        # substitutions are hand-marked.
        PaperSlot(
            "8",
            10,
            "a rectangle standing on a base: area, Pythagoras, sine and cosine rules",
            problem_id="puppet_stage",
            parts=(
                PartPick("show", 2, "1"),
                PartPick("diagonal", 2, "2"),
                PartPick("base", 2, "3"),
                PartPick("apex", 4, "4"),
            ),
        ),
        # Question 9
        #
        # 9.1 — the source asks for the angle-at-centre proof, so the slot takes
        # that variant of the hand-marked pool rather than rotating through it.
        PaperSlot(
            "9.1",
            5,
            "prove the angle at the centre is twice the angle at the circumference "
            "(hand-marked)",
            static=_Q9_CIRCLE_PROOFS.variants[0],
        ),
        # 9.2 — diameter_tangent_angles, built for it (2026-11-24): a diameter, the
        # tangent at its foot, a line from the tangent through the centre; Ô₂ by the
        # centre theorem, then M̂ in △MOF. 4 of 5 engine-graded; the PF̂M = 90° line
        # is hand-marked.
        PaperSlot(
            "9.2",
            5,
            "a diameter and a tangent: the angle at the centre, then a triangle",
            problem_id="diameter_tangent_angles",
            parts=(
                PartPick("central", 2, "1"),
                PartPick("tangent", 3, "2"),
            ),
        ),
        # Question 10 — cyclic_quad_perpendicular_chord, built for it (2026-11-25):
        # a cyclic quad cut at right angles by a chord from one vertex, Q̂₂ given and
        # R̂ = Ŝ₁; QT̂S with reasons, then PQ ∥ SR and PT a diameter. 2 of 8
        # engine-graded (QT̂S and its reason); the R̂ line and both riders are
        # hand-marked.
        PaperSlot(
            "10",
            8,
            "a cyclic quad and a perpendicular chord: an angle, then two riders",
            problem_id="cyclic_quad_perpendicular_chord",
            parts=(
                PartPick("angle", 3, "1"),
                PartPick("parallel", 3, "2"),
                PartPick("diameter", 2, "3"),
            ),
        ),
        # Question 11.1 — parallel_lines_ratio_area, built for it (2026-11-26): two
        # parallels in a triangle, CF/FB and CG/GA given; FD/CF and BA/EA by the
        # prop theorem, then △GCF : GFDA by ½ab sin C. 5 of 10 engine-graded (both
        # ratios with their reasons, the area ratio); FD in terms of CF, the
        # substitution and the area working are hand-marked.
        PaperSlot(
            "11.1",
            10,
            "two parallels in a triangle: two ratios, then an area ratio",
            problem_id="parallel_lines_ratio_area",
            parts=(
                PartPick("ratio", 2, "1"),
                PartPick("produced", 4, "2"),
                PartPick("area", 4, "3"),
            ),
        ),
        # Question 11.2 — cyclic_quad_tangent_proportion, built for it (2026-11-26):
        # a cyclic quad with RW, ZV produced to P, PQ ∥ WV, the tangent QS. Five
        # riders on one figure: PR by the prop theorem, PQ² from the given similar
        # pair, △QSZ ||| △QRS, PQ = QS, and PW = QE·PZ/√(QR·QZ). 0 of 13
        # engine-graded; every rider is hand-marked.
        PaperSlot(
            "11.2",
            13,
            "a cyclic quad, a tangent and a parallel: five riders",
            problem_id="cyclic_quad_tangent_proportion",
            parts=(
                PartPick("length", 2, "1"),
                PartPick("square", 1, "2"),
                PartPick("similar", 3, "3"),
                PartPick("equal", 3, "4"),
                PartPick("combined", 4, "5"),
            ),
        ),
    ),
)

# ── Cambridge IGCSE 0580 Paper 4 (Extended): draft ────────────────────────────
#
# Held to the 2025 specimen Paper 4's numbers and marks
# (tests/skeletons/0580_2025_specimen_p4.json). Cambridge numbers its parts "5(a)"
# and "14(a)(i)"; question_of() groups them. First pass, static first (the user's
# call, 2026-12-14): most items have no pit family yet, so they are hand-authored
# static slots with our own numbers, chosen so every answer is exact. The paper wants
# non-exact answers to 3 significant figures; until the user decides how pit handles
# that, items that need it are set with exact answers and say so in a STAND-IN
# comment. Static slots give way to families one at a time.
#
# A dollar amount is written &#36; in instruction text (a bare $ opens inline maths
# for the prerenderer) and \text{\textdollar} inside memo LaTeX.

_C0580_DISCLAIMER = (
    "Practice paper, not an official Cambridge paper. Question numbers and mark "
    "allocations mirror the structure of a published specimen paper for revision "
    "only; all wording and numeric values are independently written."
)


_C0580_P4 = PaperSpec(
    title="Mathematics 0580 P4 · Specimen 2025 · Extended",
    source="Cambridge 0580 2025 Specimen P4",
    disclaimer=_C0580_DISCLAIMER,
    curriculum="cambridge",
    # 5(c) and 7(c) ran onto a second page on some seeds and not others (the
    # map's and the tree's heights vary), so the student copy's count moved
    # between 26 and 28 pages; both now always start a page (2026-12-17).
    paper_page_breaks=("5(c)", "7(c)"),
    slots=(
        # 1 — integers_in_double_inequality, built for it (2026-12-14): one strict
        # end and one inclusive, the list graded whole for both marks.
        PaperSlot(
            "1",
            2,
            "integers satisfying a double inequality",
            problem_id="integers_in_double_inequality",
        ),
        # 2 — triangle_construct_sss, built for it (2026-12-16): PQ printed upright to
        # true size, as the source's; hand-marked (B2 with arcs, B1 without), the
        # memo drawing the construction to mark against.
        # STAND-IN: the source gives PQ only as drawn; ours also states its length,
        # so a page a printer shrinks can still be redrawn to size.
        PaperSlot(
            "2",
            2,
            "construct a triangle from three sides",
            problem_id="triangle_construct_sss",
            auto_marks=0,
            stand_in="given",
        ),
        # 3 — monomial_quotient_indices, built for it (2026-12-15): a mark for each
        # letter's index, the source's B1 for either one right.
        PaperSlot(
            "3",
            2,
            "laws of indices: a quotient of monomials",
            problem_id="monomial_quotient_indices",
        ),
        # 4 — linear_function_range, built for it (2026-12-16): the range graded
        # whole, a mark off per value wrong or missing (the source's B1 for two).
        PaperSlot(
            "4",
            2,
            "range of a linear function on a finite domain",
            problem_id="linear_function_range",
        ),
        # 5 — map_bearing_back, built for it (2026-12-16): the map drawn to true
        # size; the distance within 0.1 cm of measuring times the scale, both
        # bearings within 1°, as the source's memo. (c) is marked against the drawn
        # bearing; following through a student's own (b) is by hand.
        # STAND-IN: the source states the scale in words only; ours also draws a
        # scale bar, so the item survives a printer's "fit to page".
        PaperSlot(
            "5",
            4,
            "map scale, a measured bearing and the bearing back",
            problem_id="map_bearing_back",
            stand_in="given",
            parts=(
                PartPick("distance", 1, "(a)"),
                PartPick("bearing", 1, "(b)"),
                PartPick("back", 2, "(c)"),
            ),
        ),
        # 6 — cuboid_spheres_left, built for it (2026-12-16): the radius to 2 dp as
        # the source's; the volume left to 3 sf by rounded_equality (or exact, in
        # pi); a correct answer earns its part's M1.
        PaperSlot(
            "6",
            4,
            "cuboid: height from volume; metal left after casting spheres",
            problem_id="cuboid_spheres_left",
            parts=(PartPick("height", 2, "(a)"), PartPick("left", 2, "(b)")),
        ),
        # 7: a correct total earns its M2 with it (Cambridge's full marks); the
        # completed tree is hand-marked (M1 for two or three of the four branches).
        PaperSlot(
            "7",
            6,
            "expected count, complete a tree, total probability",
            problem_id="fraction_tree_complete",
            parts=(
                PartPick("expected", 1, "(a)"),
                PartPick("tree", 2, "(b)"),
                PartPick("total", 3, "(c)"),
            ),
        ),
        # 8 — lines_region_draw, built for it (2026-12-16): the grid printed, both
        # parts drawn on it and marked by hand against the memo's figures.
        PaperSlot(
            "8",
            4,
            "draw two straight lines; label a region of three inequalities",
            problem_id="lines_region_draw",
            parts=(
                PartPick("lines", 3, "(a)"),
                PartPick("region", 1, "(b)"),
            ),
        ),
        # 9 — speed_time_decelerate, built for it (2026-12-16): the graph drawn,
        # the deceleration exact or 3 sf, and a correct distance earns its M1.
        PaperSlot(
            "9",
            3,
            "speed-time graph: deceleration, distance as area",
            problem_id="speed_time_decelerate",
            parts=(
                PartPick("decel", 1, "(a)"),
                PartPick("distance", 2, "(b)"),
            ),
        ),
        # 10 — factorise_by_grouping, built for it (2026-12-16): M1 for the shared
        # bracket, A1 for the product; a correct product implies the M1.
        PaperSlot(
            "10",
            2,
            "factorise four terms by grouping",
            problem_id="factorise_by_grouping",
        ),
        # 11 — venn_two_set_counts, built for it (2026-12-16): the diagram printed
        # with the outside count in, as the source's is; (a) M1 n(A ∪ B), A1 the
        # overlap (a correct overlap implies the M1); (b) B1 one set only.
        PaperSlot(
            "11",
            3,
            "two-set Venn counts: the overlap, then one set only",
            problem_id="venn_two_set_counts",
            parts=(
                PartPick("intersection", 2, "(a)"),
                PartPick("only", 1, "(b)"),
            ),
        ),
        # 12 — grouped_mean_estimate, built for it (2026-12-16): the mid-values
        # (M1), Σfx (M1), ÷ 100 (M1 dep) and the estimate (A1), all on the exact
        # answer; a correct estimate implies the method marks. The table is a
        # row per class: a row per column overflows the A4 print width.
        PaperSlot(
            "12",
            4,
            "estimated mean from grouped data",
            problem_id="grouped_mean_estimate",
        ),
        # 13 — quadrilateral_two_triangles, built for it (2026-12-16): the figure
        # drawn to scale, answers to 3 sf and 1 dp graded by the mark scheme's
        # ranges (rounded_equality), a correct answer earning its part's marks.
        PaperSlot(
            "13",
            9,
            "tan for an angle, the cosine rule across a quadrilateral, a distance",
            problem_id="quadrilateral_two_triangles",
            parts=(
                PartPick("angle", 2, "(a)"),
                PartPick("diagonal", 4, "(b)"),
                PartPick("distance", 3, "(c)"),
            ),
        ),
        # 14 — interest_simple_compound, built for it (2026-12-16): whole-dollar
        # amounts and half-percent rates (the user's call); money to the cent and
        # the percentages to 3 sf, graded by the mark scheme's ranges
        # (rounded_equality); a correct answer earns its part's earlier marks.
        PaperSlot(
            "14",
            13,
            "simple and compound interest: values, the increase, years, a rate",
            problem_id="interest_simple_compound",
            parts=(
                PartPick("values", 5, "(a)(i)"),
                PartPick("increase", 2, "(a)(ii)"),
                PartPick("years", 3, "(a)(iii)"),
                PartPick("rate", 3, "(b)"),
            ),
        ),
        # 15 — root_formula_substitute_rearrange, built for it (2026-12-16): (a) the
        # value graded for its B2; (b) the expression graded for both marks (a
        # correct Cambridge answer implies the M1 squared line). Past the source: k
        # in y = √(k u² x) is 1 to 5 (the source's is 1), so (b)'s answer is not
        # the same on every card.
        PaperSlot(
            "15",
            4,
            "substitute into a formula, then change its subject",
            problem_id="root_formula_substitute_rearrange",
            parts=(
                PartPick("value", 2, "(a)"),
                PartPick("subject", 2, "(b)"),
            ),
        ),
        # 16: the length takes 3 sf or the exact surd; a correct length or line
        # earns its part's method marks with it (Cambridge's full marks).
        PaperSlot(
            "16",
            7,
            "length of a segment, perpendicular line through a point",
            problem_id="segment_length_perpendicular",
            parts=(PartPick("length", 3, "(a)"), PartPick("line", 4, "(b)")),
        ),
        # 17 — triangle_area_sine, built for it (2026-12-16): sin x to 3 sf by
        # rounded_equality, the figure not to scale; a correct sin x earns the M1.
        PaperSlot(
            "17",
            2,
            "area of a triangle: solve for sin",
            problem_id="triangle_area_sine",
        ),
        # 18 — fraction_equation_cross_multiply, built for it (2026-12-16): the value
        # graded for all 3, as a correct Cambridge answer implies the B2 line.
        PaperSlot(
            "18",
            3,
            "equation with an algebraic fraction",
            problem_id="fraction_equation_cross_multiply",
        ),
        # 19 — prism_equilateral_surface, built for it (2026-12-16): the area to
        # 3 sf by rounded_equality (or the exact surd); a correct area earns the M3.
        PaperSlot(
            "19",
            4,
            "surface area of a triangular prism",
            problem_id="prism_equilateral_surface",
        ),
        # 20 — power_rule_unknowns, built for it (2026-12-16): y with an unknown
        # power and an unknown coefficient, and its derivative; B1 each, graded on
        # the value.
        PaperSlot(
            "20",
            2,
            "the power rule backwards: an unknown power and coefficient",
            problem_id="power_rule_unknowns",
        ),
        # 21 — algebraic_fraction_simplify, built for it (2026-12-16): B1 each
        # factorisation, A1 the answer in lowest terms; a correct answer implies the
        # two B1s.
        PaperSlot(
            "21",
            3,
            "simplify an algebraic fraction",
            problem_id="algebraic_fraction_simplify",
        ),
        # 22 — triangle_vectors_collinear, built for it (2026-12-16): the two
        # ratios drawn; (a)(i) and (a)(ii) graded on the vector (a correct final
        # answer implies the M1), (b)'s "show that" marked by hand (M1 A1).
        PaperSlot(
            "22",
            6,
            "vectors in a triangle: a part of a side, a route, a point on a line",
            problem_id="triangle_vectors_collinear",
            parts=(
                PartPick("side", 2, "(a)(i)"),
                PartPick("route", 2, "(a)(ii)"),
                PartPick("show", 2, "(b)"),
            ),
        ),
        # 23 — bounds_greatest_speed, built for it (2026-12-16): the distance to
        # 1 dp (the user's call), the speed to 3 sf by rounded_equality; a correct
        # speed earns the bound's B1.
        PaperSlot(
            "23",
            3,
            "upper and lower bounds: greatest speed",
            problem_id="bounds_greatest_speed",
        ),
        # 24 — line_curve_meet_2dp, built for it (2026-12-17): the roots irrational
        # at their natural rate, wanted to 2 dp; graded as the source's B6/B4, 2
        # marks each x and 1 each y.
        PaperSlot(
            "24",
            6,
            "a line meets a parabola: both points to 2 decimal places",
            problem_id="line_curve_meet_2dp",
        ),
    ),
)

# newest first: the site's menu lists them in this order, and a bare link opens the
# first

# ── Cambridge IGCSE 0625 Paper 42 (Physics, Extended): draft ──────────────────
#
# Held to the May/June 2026 Paper 42's numbers and marks
# (tests/skeletons/0625_2026_mayjune_p42.json), built from the paper ids, each
# family drawn in the source's own setting (the practice ids vary it). Three kinds
# of item, as the user decided (2026-12-17): calculations, graded by the engine;
# short recall, answered by tapping one of a closed set of options where the source
# leaves a line for the word (the taps are the paper-wide way of asking recall, so
# a slot is not a STAND-IN for that alone); and explain items, which print the
# memo's points in our words for the student to tick. Units are printed, not
# checked, except in 4(b)(iii) and 7(a)(ii), which ask for the unit and mark it. The
# drawings (6(b) a ray diagram, 8(a)(ii) field lines, 9(a)(ii) a decay curve) are
# drawn items, self-marked like an explain (board: drawn-items.md).

_C0625_DISCLAIMER = (
    "Practice paper, not an official Cambridge paper. Question numbers and mark "
    "allocations mirror the structure of a published paper for revision only; all "
    "wording and numeric values are independently written."
)

_C0625_P42 = PaperSpec(
    title="Physics 0625 P42 · May/June 2026 · Extended",
    source="Cambridge 0625 2026 May/June P42",
    disclaimer=_C0625_DISCLAIMER,
    curriculum="cambridge",
    slots=(
        # 1 — motion and vectors.
        PaperSlot(
            "1(a)",
            5,
            "a speed-time graph: describe the motion, then a distance",
            problem_id="speed_time_journey",
            parts=(PartPick("motion", 3, "(i)"), PartPick("distance", 2, "(ii)")),
        ),
        PaperSlot(
            "1(b)(i)",
            1,
            "what a vector has that a scalar lacks",
            problem_id="vector_definition_tap",
        ),
        PaperSlot(
            "1(b)(ii)",
            2,
            "pick the vector quantities",
            problem_id="vector_quantity_pick",
        ),
        # 2 — forces in orbit and at launch; gas pressure and temperature.
        PaperSlot(
            "2(a)(i)",
            1,
            "the direction of the force on an orbiting body",
            problem_id="orbit_force_tap",
        ),
        PaperSlot(
            "2(a)(ii)",
            3,
            "acceleration from a resultant force",
            problem_id="rocket_resultant_acceleration",
        ),
        PaperSlot(
            "2(b)(i)",
            3,
            "gas pressure in terms of particles",
            problem_id="gas_pressure_explain",
        ),
        PaperSlot(
            "2(b)(ii)", 1, "kelvin to degrees Celsius", problem_id="kelvin_to_celsius"
        ),
        # 3 — an electric shower: (a) one stem, three parts; (b) an explain.
        PaperSlot(
            "3(a)",
            6,
            "mass of water, energy to heat it, power",
            problem_id="shower_heating",
            parts=(
                PartPick("mass", 2, "(i)"),
                PartPick("energy", 2, "(ii)"),
                PartPick("power", 2, "(iii)"),
            ),
        ),
        PaperSlot(
            "3(b)",
            1,
            "why the water leaves at another temperature",
            problem_id="water_heater_explain",
        ),
        # 4 — impulse and pressure.
        PaperSlot("4(a)", 1, "define impulse", problem_id="impulse_define_explain"),
        PaperSlot(
            "4(b)(i)",
            2,
            "average resultant force from a change of momentum",
            problem_id="impulse_resultant_force",
        ),
        PaperSlot(
            "4(b)(ii)",
            3,
            "why a longer impact time means a smaller force",
            problem_id="impact_time_explain",
        ),
        PaperSlot(
            "4(b)(iii)",
            2,
            "pressure and its unit, from a force and an area in cm²",
            problem_id="pressure_area_cm2",
        ),
        # 5 — evaporation.
        PaperSlot(
            "5(a)",
            3,
            "how evaporation cools a liquid",
            problem_id="evaporation_cooling_explain",
        ),
        PaperSlot(
            "5(b)",
            2,
            "what changes the rate of evaporation",
            problem_id="evaporation_rate_explain",
        ),
        # 6 — lenses and the EM spectrum.
        PaperSlot(
            "6(a)",
            2,
            "define the principal focus",
            problem_id="principal_focus_explain",
        ),
        PaperSlot(
            "6(b)",
            3,
            "two rays through a lens to find an image",
            problem_id="ray_diagram_draw",
        ),
        PaperSlot(
            "6(c)",
            1,
            "the regions at the ends of the EM spectrum",
            problem_id="em_spectrum_end_tap",
        ),
        # 7 — a loudspeaker and sound.
        PaperSlot(
            "7(a)(i)", 3, "how a loudspeaker makes sound", problem_id="loudspeaker_tap"
        ),
        PaperSlot(
            "7(a)(ii)",
            2,
            "wavelength and its unit, from frequency and wave speed",
            problem_id="wave_wavelength",
        ),
        PaperSlot(
            "7(b)",
            1,
            "the range of human hearing and ultrasound",
            problem_id="sound_frequency_tap",
        ),
        # 8 — fields and a sensor circuit.
        PaperSlot("8(a)(i)", 2, "define a field", problem_id="field_definition_tap"),
        PaperSlot(
            "8(a)(ii)",
            2,
            "the field between two charged plates",
            problem_id="field_lines_draw",
        ),
        # (b)(i) and (ii) share one drawn circuit, as the source's do.
        PaperSlot(
            "8(b)",
            4,
            "a sensor circuit: name a component, how it switches a relay",
            problem_id="sensor_relay_tap",
            parts=(PartPick("component", 1, "(i)"), PartPick("why", 3, "(ii)")),
        ),
        PaperSlot(
            "8(b)(iii)",
            2,
            "charge from current and time",
            problem_id="charge_current_time",
        ),
        # 9 — isotopes, a decay curve to draw, and background radiation.
        PaperSlot(
            "9(a)(i)",
            1,
            "what isotopes of an element share",
            problem_id="isotope_nuclei_tap",
        ),
        PaperSlot(
            "9(a)(ii)", 3, "a decay curve to sketch", problem_id="decay_curve_draw"
        ),
        PaperSlot(
            "9(b)",
            1,
            "background radiation and corrected counts",
            problem_id="background_radiation_tap",
        ),
        PaperSlot(
            "9(c)",
            1,
            "a source of background radiation",
            problem_id="background_source_tap",
        ),
        # 10 — nuclear power and energy resources.
        PaperSlot(
            "10(a)(i)", 3, "fission in a power station", problem_id="fission_explain"
        ),
        PaperSlot(
            "10(a)(ii)",
            2,
            "from heat to electricity in a power station",
            problem_id="power_station_tap",
        ),
        PaperSlot(
            "10(a)(iii)",
            2,
            "an advantage and a disadvantage of nuclear power",
            problem_id="nuclear_compare_explain",
        ),
        PaperSlot(
            "10(b)",
            1,
            "a resource whose energy comes from the Sun, or not",
            problem_id="sun_source_tap",
        ),
        # 11 — space.
        PaperSlot(
            "11(a)",
            2,
            "match events to their time scales",
            problem_id="space_timescale_match",
        ),
        PaperSlot(
            "11(b)",
            3,
            "show an orbital period",
            problem_id="orbital_period_show",
            # the formula (B1) is marked by hand; the hours and the years by the engine
            auto_marks=2,
        ),
        PaperSlot(
            "11(c)(i)", 1, "define a light-year", problem_id="light_year_define_explain"
        ),
        PaperSlot(
            "11(c)(ii)",
            2,
            "a galaxy's speed from Hubble's law",
            problem_id="hubble_recession_speed",
        ),
    ),
)


PAPERS: dict[str, PaperSpec] = {
    "2026_mj_p1": _MJ2026_P1,
    "2026_mj_p2": _MJ2026_P2,
    "2025_nov_p1": _NOV2025_P1,
    "2025_nov_p2": _NOV2025_P2,
    "2025_mj_p1": _MJ2025_P1,
    "2025_mj_p2": _MJ2025_P2,
    "2024_nov_p1": _NOV2024_P1,
    "2024_nov_p2": _NOV2024_P2,
    "2023_nov_p1": _NOV2023_P1,
    "2023_nov_p2": _NOV2023_P2,
    "0580_2025_specimen_p4": _C0580_P4,
    "0625_2026_mj_p42": _C0625_P42,
}

# Specs still being filled in: the CLI reaches them, the demo site does not.
DRAFT_PAPERS: dict[str, PaperSpec] = {}


# ── CLI ───────────────────────────────────────────────────────────────────────


def main() -> None:
    ap = argparse.ArgumentParser(description="Render a variable NSC-style paper.")
    papers = {**PAPERS, **DRAFT_PAPERS}
    ap.add_argument("--paper", default="2025_mj_p1", choices=list(papers))
    ap.add_argument(
        "--seed",
        type=int,
        default=None,
        help="paper number to instantiate (random if omitted); printed on the "
        "paper as its ID. A class set runs SEED..SEED+N-1",
    )
    ap.add_argument("--output", default="paper.html")
    ap.add_argument("--pdf", action="store_true", help="Also render a PDF")
    ap.add_argument(
        "--class-set",
        type=int,
        metavar="N",
        default=None,
        help="print N distinct papers as a duplex-safe class set: papers.pdf "
        "(student copies) + memos.pdf (marker copies), plus one PDF per paper",
    )
    ap.add_argument(
        "--output-dir",
        default=None,
        help="class-set output directory (default out/class-set-<paper>-<seed>)",
    )
    ap.add_argument(
        "--compact",
        action="store_true",
        help="with --class-set: print the student copies as compact A5 pages (no "
        "inline work space; answers go in a separate answer book), each paper "
        "padded to whole sheets. Print papers.pdf at 2 pages per sheet, "
        "double-sided (flip on short edge)",
    )
    args = ap.parse_args()
    if args.compact and args.class_set is None:
        ap.error("--compact needs --class-set (use --class-set 1 for one paper)")

    spec = papers[args.paper]
    # Always pin a concrete seed: it is the paper's printed ID, so a paper can be
    # matched to its memo and regenerated (Random(None) would be unrepeatable).
    seed = args.seed
    if seed is None:
        seed = random.SystemRandom().randrange(1, 10_000)

    if args.class_set is not None:
        if args.class_set < 1:
            ap.error("--class-set needs N >= 1")
        seeds = list(range(seed, seed + args.class_set))
        out_dir = Path(args.output_dir or f"out/class-set-{args.paper}-{seed:04d}")
        _print_warnings(export_class_set(spec, seeds, out_dir, compact=args.compact))
        print(
            f"Wrote class set: {len(seeds)} × {spec.source} "
            f"(papers {seeds[0]:04d}–{seeds[-1]:04d}) → "
            f"{out_dir}/papers.pdf + {out_dir}/memos.pdf"
        )
        if args.compact:
            print(
                "Print papers.pdf at 2 pages per sheet, double-sided (flip on short "
                "edge); memos.pdf as usual."
            )
        return

    rendered = build_paper(spec, seed=seed)
    _print_warnings([w for rs in rendered for w in rs.warnings])

    html = render_paper_html(spec, rendered, seed=seed)
    html_path = Path(args.output)
    html_path.write_text(html, encoding="utf-8")
    print(
        f"Wrote {spec.source} {_paper_id(seed)} ({len(rendered)} slots, "
        f"{spec.total_marks} marks) → {args.output}"
    )

    if args.pdf:
        pdf_path = html_path.with_suffix(".pdf")
        html_to_pdf(html_path, pdf_path)
        print(f"Wrote PDF → {pdf_path}")


if __name__ == "__main__":
    main()
