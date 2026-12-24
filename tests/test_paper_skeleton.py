"""
Is the shipped paper still shaped like the paper it names?

``tests/test_paper.py`` checks that a paper is *internally* consistent — every slot's
marks split into auto + manual, no calibration warnings, compounds share one stem. All
of that stays green while the paper drifts away from its source, because it never
consults the source. This file supplies the missing half: the real paper's skeleton,
transcribed from the paper itself, asserted against what we build.

A skeleton (``tests/skeletons/*.json``) holds question numbers and mark allocations and
nothing else. Both are printed on the question paper, so storing them is the
numbers-and-citation case the corpus provenance rule allows; the exam's wording and its
topic labels stay out, exactly as in ``docs/past-paper-coverage/``.

What this buys is a ratchet rather than a guarantee. The fidelity audit that found these
papers faithful was a one-off act of reading, and its conclusion has been living in a
document while the generators underneath it keep moving. Widening a pool or composing a
new compound has no business changing what slot 5.2 is worth, and from here it cannot do
so quietly.

Divergence is allowed, but only out loud, and in one of two shapes:

- a **deviation** — the number exists in both papers and carries different marks. It
  goes in that paper's ``deviations`` with a reason.
- a **block** — our numbering itself departs from the paper's over a run of questions,
  so no per-slot comparison is even possible. It goes in that paper's ``blocks``, which
  names the questions on each side and the total the block must still be worth.

A third shape, an **omission**: an item the paper asks that we leave out (a
drawing, say). It goes in that paper's ``omitted`` with a reason; the question's and
the paper's totals are then held at what the paper gives less what is left out.

All are self-cleaning: a deviation that comes back into line, or a block whose
questions start matching the paper number-for-number, fails until it is deleted. An
exception list that can only be added to is a rubber stamp.

Adding another year is a skeleton JSON and a ``Pin`` in ``PINS``; every test below is
parametrized over that table.
"""

from __future__ import annotations

import json
import pathlib
from collections.abc import Mapping
from dataclasses import dataclass, field

import pytest

from worksheets.paper import (
    _C0580_P4,
    _C0625_P42,
    _MJ2025_P1,
    _MJ2025_P2,
    _NOV2025_P1,
    _NOV2025_P2,
    PaperSpec,
    build_paper,
    question_of,
)

_SKELETONS = pathlib.Path(__file__).parent / "skeletons"


@dataclass(frozen=True)
class Block:
    """A run of questions where our numbering departs from the paper's wholesale.

    Inside a block there is nothing to compare slot by slot — the paper asks three
    sub-questions where we ask one, or two questions where we ask three — so the
    block is pinned at its total instead, which is the level the fidelity audit
    itself reconciled at.
    """

    paper_questions: tuple[str, ...]
    our_questions: tuple[str, ...]
    marks: int
    reason: str


@dataclass(frozen=True)
class Pin:
    """One shipped paper, held against the real paper it names."""

    name: str  # the skeleton file's stem, and the test id
    spec: PaperSpec
    deviations: Mapping[str, str] = field(default_factory=dict)
    blocks: tuple[Block, ...] = ()
    # the paper's numbers we leave out, each with the reason
    omitted: Mapping[str, str] = field(default_factory=dict)

    @property
    def skeleton(self) -> dict:
        """The transcribed shape of the real paper — numbers and marks, facts only."""
        return json.loads((_SKELETONS / f"{self.name}.json").read_text())


def _built(pin: Pin) -> list[tuple[str, int]]:
    """What our built paper actually prints: (number, marks) per numbered slot.

    A compound's shared stem is skipped — it carries the diagram and the context,
    asks nothing on its own account and is worth nothing, so the real paper has no
    numbered item answering to it.
    """
    return [
        (rs.slot.number, rs.slot.marks)
        for rs in build_paper(pin.spec, seed=0)
        if not rs.is_stem
    ]


def _question(number: str) -> str:
    return question_of(number)


def _blocked(pin: Pin) -> tuple[frozenset[str], frozenset[str]]:
    """The question numbers a block covers, on the paper's side and on ours."""
    return (
        frozenset(q for b in pin.blocks for q in b.paper_questions),
        frozenset(q for b in pin.blocks for q in b.our_questions),
    )


def _comparable(pin: Pin) -> tuple[list[tuple[str, int]], list[tuple[str, int]]]:
    """(ours, theirs) restricted to the questions no block has claimed."""
    theirs_blocked, ours_blocked = _blocked(pin)
    ours = [(n, m) for n, m in _built(pin) if _question(n) not in ours_blocked]
    theirs = [
        (s["number"], s["marks"])
        for s in pin.skeleton["slots"]
        if _question(s["number"]) not in theirs_blocked
        and s["number"] not in pin.omitted
    ]
    return ours, theirs


def _left_out(pin: Pin, question: str | None = None) -> int:
    """The marks of the paper's items we leave out (in one question, or in all)."""
    return sum(
        s["marks"]
        for s in pin.skeleton["slots"]
        if s["number"] in pin.omitted
        and (question is None or _question(s["number"]) == question)
    )


P1 = Pin(
    name="2025_mayjune_p1",
    spec=_MJ2025_P1,
    # Keyed by the paper's number, valued with what we do instead and why. Anything
    # not named here must match.
    deviations={
        "2.2.2": (
            "The paper's 2.2 is one geometric sequence, T_n = 2^(n+2), with four "
            "questions asked about it; 2.2.2 reads T20 off it as a power of 4 (2 "
            "marks). We fill 2.2.1–2.2.4 with four independent flat generators "
            "instead of one shared-stem compound, so our 2.2.2 is a find-n of its "
            "own and prices at 3. The Q2 block still totals the paper's 18 — the "
            "re-apportioning is internal. Closing this wants a shared-stem geometric "
            "compound (docs/past-paper-coverage/README.md records the same precedent "
            "as a known skeleton shortcut)."
        ),
        "2.2.4": (
            "Same cause as 2.2.2, and the mark that 2.2.2 borrowed comes from here. "
            "The paper's 2.2.4 sums the terms of that one sequence that are not "
            "powers of 4 (4 marks); ours is a standalone infinite geometric series "
            "at 3."
        ),
    },
)


P2 = Pin(
    name="2025_mayjune_p2",
    spec=_MJ2025_P2,
    deviations={
        "8.1": (
            "Q8's marks are re-apportioned, not lost: the paper reads 2/4/2 and we "
            "read 3/2/3. The cause is 8.2 (below) — the two marks it does not use "
            "sit here and on 8.3, which are the two slots where a value is actually "
            "computed. The Q8 block still totals the paper's 8."
        ),
        "8.2": (
            "The paper's 8.2 is a 4-mark 'show that'. Ours states the relation to be "
            "shown, so the engine grades nothing here and the slot is 2 hand-marked "
            "marks; the other 2 move to the computed values at 8.1 and 8.3. Closing "
            "this wants per-line marking of a derivation, which is the deferred "
            "tier-3 claim, not a generator change."
        ),
        "8.3": "Same cause as 8.1 — the other mark 8.2 does not use.",
    },
    blocks=(
        # Q6's block was deleted when trig_sum_to_product landed: our 6.1/6.2.1/
        # 6.2.2/6.2.3 now carry the paper's own numbers and marks, and this test
        # file said so before anyone noticed — the dissolution assertion failed
        # until the declaration came out.
        Block(
            paper_questions=("9", "10"),
            our_questions=("9", "10", "11"),
            marks=40,
            reason=(
                "The Euclidean strand is a deliberate substitution, not a drift: "
                "docs/p1-p2-loose-ends-strategy.md lists 'substitute a buildable "
                "archetype at that slot (what we did for geometry Q9–11)' as the "
                "preferred treatment of a resistant stem, because a free-form "
                "deductive proof has no auto-grader. The paper spends 40 marks over "
                "two questions there; we spend the same 40 over three, each one a "
                "4-mark live angle-chase plus a hand-marked static proof pool. Three "
                "questions against two means not one number lines up, so the audit "
                "reconciled this strand at its total and so does this. Closing it "
                "needs a proof-structure verifier, which is out of scope by that "
                "document's own last section."
            ),
        ),
    ),
)


# Built whole question by whole question, so they carry the paper's own numbers
# and marks throughout.
NOV_P1 = Pin(name="2025_nov_p1", spec=_NOV2025_P1)
NOV_P2 = Pin(name="2025_nov_p2", spec=_NOV2025_P2)

# Our first Cambridge paper: 100 marks, parts numbered
# "5(a)" and "14(a)(i)". Built item for item, so it carries the specimen's own
# numbers and marks throughout; its STAND-IN slots differ in what they ask, not in
# what they are worth.
C0580_P4 = Pin(name="0580_2025_specimen_p4", spec=_C0580_P4)


# Our first physics paper, a draft: 80 marks, built item for item from the paper
# ids. The three drawings are left out (the brief: drawings are out, as on the
# maths papers), so it is worth 72.
C0625_P42 = Pin(
    name="0625_2026_mayjune_p42",
    spec=_C0625_P42,
    omitted={
        "6(b)": "a ray diagram to draw: pit has no drawn answers",
        "8(a)(ii)": "field lines to draw: pit has no drawn answers",
        "9(a)(ii)": (
            "a decay curve to sketch: pit has no drawn answers (its value mark "
            "could become a calculation)"
        ),
    },
)


PINS = (P1, P2, NOV_P1, NOV_P2, C0580_P4, C0625_P42)

# What each source paper is worth: an NSC paper 150, a Cambridge 0580 Paper 4
# 100, a Cambridge 0625 Paper 4 80.
_TOTALS = {
    "2025_mayjune_p1": 150,
    "2025_mayjune_p2": 150,
    "2025_nov_p1": 150,
    "2025_nov_p2": 150,
    "0580_2025_specimen_p4": 100,
    "0625_2026_mayjune_p42": 80,
}

_PAPERS = [pytest.param(p, id=p.name) for p in PINS]
_QUESTIONS = [
    pytest.param(p, q, id=f"{p.name}-Q{q}")
    for p in PINS
    for q in sorted(p.skeleton["question_marks"], key=int)
    if q not in _blocked(p)[0]
]
_BLOCKS = [
    pytest.param(p, b, id=f"{p.name}-Q{'+'.join(b.paper_questions)}")
    for p in PINS
    for b in p.blocks
]


@pytest.mark.parametrize("pin", _PAPERS)
def test_the_paper_asks_the_same_numbered_items_in_the_same_order(pin: Pin):
    # numbering is the skeleton: a slot that vanishes, appears or moves is a
    # different paper, whatever the marks add up to
    ours, theirs = _comparable(pin)
    assert [n for n, _ in ours] == [n for n, _ in theirs]


@pytest.mark.parametrize("pin", _PAPERS)
def test_every_slot_is_worth_what_the_paper_gives_it(pin: Pin):
    ours, theirs = _comparable(pin)
    want = dict(theirs)
    off = [
        (num, want[num], marks)
        for num, marks in ours
        if num in want and marks != want[num] and num not in pin.deviations
    ]
    assert off == [], (
        "these slots no longer carry the paper's marks: "
        + "; ".join(
            f"{n} is {mine}, paper gives {theirs_m}" for n, theirs_m, mine in off
        )
        + ". Either put the paper's mark back, or add the slot to this paper's "
        "deviations with the reason it differs."
    )


@pytest.mark.parametrize("pin", _PAPERS)
def test_a_closed_deviation_is_deleted_not_left_lying(pin: Pin):
    # an exception list that only ever grows stops being read; a deviation that has
    # been closed has to leave, so the list always names live divergences only
    ours, theirs = _comparable(pin)
    want = dict(theirs)
    built = dict(ours)
    stale = [n for n in pin.deviations if built.get(n) == want.get(n)]
    assert stale == [], (
        f"{stale} now match the paper — delete them from this paper's deviations "
        "(and if a number disappeared from the paper entirely, delete it too)"
    )


@pytest.mark.parametrize("pin,question", _QUESTIONS)
def test_each_question_block_totals_what_the_paper_gives_it(pin: Pin, question: str):
    # the coarser pin, and the one that survives our re-apportioning inside P1's Q2
    # and P2's Q8: a question may split its marks differently, but it may not be
    # worth a different amount than the question it stands in for
    ours = sum(m for n, m in _built(pin) if _question(n) == question)
    assert ours == pin.skeleton["question_marks"][question] - _left_out(pin, question)


@pytest.mark.parametrize("pin,block", _BLOCKS)
def test_a_renumbered_block_is_still_worth_what_it_replaces(pin: Pin, block: Block):
    theirs = sum(
        s["marks"]
        for s in pin.skeleton["slots"]
        if _question(s["number"]) in block.paper_questions
    )
    assert theirs == block.marks, (
        "the declaration is out of date: the paper's "
        f"Q{'+'.join(block.paper_questions)} is worth {theirs}, not {block.marks}"
    )
    ours = sum(m for n, m in _built(pin) if _question(n) in block.our_questions)
    assert ours == block.marks, (
        f"our Q{'+'.join(block.our_questions)} stands in for the paper's "
        f"Q{'+'.join(block.paper_questions)} and has to be worth the same "
        f"{block.marks}, not {ours}"
    )


@pytest.mark.parametrize("pin,block", _BLOCKS)
def test_a_block_that_matches_the_paper_again_is_dissolved_not_left_lying(
    pin: Pin, block: Block
):
    # the anti-rot for blocks, and the thing that should fire when composable
    # compounds finally let us build the paper's own numbering: once the block's
    # slots agree with the paper number-for-number there is nothing to except, and
    # the declaration has to go so the per-slot pin takes over
    theirs = [
        (s["number"], s["marks"])
        for s in pin.skeleton["slots"]
        if _question(s["number"]) in block.paper_questions
    ]
    ours = [(n, m) for n, m in _built(pin) if _question(n) in block.our_questions]
    assert ours != theirs, (
        f"our Q{'+'.join(block.our_questions)} now matches the paper's "
        f"Q{'+'.join(block.paper_questions)} number-for-number — delete the block "
        "so the per-slot assertions cover it"
    )


@pytest.mark.parametrize("pin", _PAPERS)
def test_the_paper_is_worth_the_marks_the_real_one_is_worth(pin: Pin):
    built = sum(m for _, m in _built(pin))
    assert built == pin.skeleton["total_marks"] - _left_out(pin)
    assert pin.skeleton["total_marks"] == _TOTALS[pin.name]


@pytest.mark.parametrize("pin", _PAPERS)
def test_the_skeleton_is_internally_consistent(pin: Pin):
    # guards the transcription itself: if the per-question headers and the per-slot
    # marks disagree, the reference data is wrong and every test above is worthless
    skeleton = pin.skeleton
    per_question: dict[str, int] = {}
    for slot in skeleton["slots"]:
        per_question.setdefault(_question(slot["number"]), 0)
        per_question[_question(slot["number"])] += slot["marks"]
    assert per_question == skeleton["question_marks"]
    assert sum(skeleton["question_marks"].values()) == skeleton["total_marks"]


@pytest.mark.parametrize("pin", _PAPERS)
def test_an_omission_names_an_item_the_paper_asks_and_we_do_not(pin: Pin):
    # left out out loud, and only while it is: once we build the item, or if the
    # number was never the paper's, the declaration has to go
    paper = {s["number"] for s in pin.skeleton["slots"]}
    built = {n for n, _ in _built(pin)}
    assert [n for n in pin.omitted if n not in paper] == [], "not the paper's numbers"
    assert [n for n in pin.omitted if n in built] == [], (
        "built now: delete them from this paper's omitted"
    )
