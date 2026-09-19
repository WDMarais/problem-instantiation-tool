"""
Is the shipped paper still shaped like the paper it names?

``tests/test_paper.py`` checks that a paper is *internally* consistent — every slot's
marks split into auto + manual, no calibration warnings, compounds share one stem. All
of that stays green while the paper drifts away from its source, because it never
consults the source. This file supplies the missing half: the 2025 May/June P1
skeleton, transcribed from the paper itself, asserted against what we build.

The skeleton (``tests/skeletons/2025_mayjune_p1.json``) holds question numbers and mark
allocations and nothing else. Both are printed on the question paper, so storing them
is the numbers-and-citation case the corpus provenance rule allows; the exam's wording
and its topic labels stay out, exactly as in ``docs/past-paper-coverage/``.

What this buys is a ratchet rather than a guarantee. The fidelity audit that found these
papers faithful was a one-off act of reading, and its conclusion has been living in a
document while the generators underneath it keep moving. Widening a pool or composing a
new compound has no business changing what slot 5.2 is worth, and from here it cannot do
so quietly.

A deviation is allowed, but only out loud: it goes in ``DEVIATIONS`` with a reason, and
``test_a_closed_deviation_is_deleted_not_left_lying`` deletes the entry the moment it
stops being true. An exception list that can only be added to is a rubber stamp.

Adding P2 (or another year) is this file's ``_skeleton`` loader, a second JSON, and its
own ``DEVIATIONS`` — the assertions below are already written against the loader.
"""

from __future__ import annotations

import json
import pathlib

import pytest

from worksheets.paper import _MJ2025_P1, build_paper

_SKELETONS = pathlib.Path(__file__).parent / "skeletons"


def _skeleton(name: str) -> dict:
    """The transcribed shape of a real paper — numbers and marks, facts only."""
    return json.loads((_SKELETONS / f"{name}.json").read_text())


def _shipped(spec) -> list[tuple[str, int]]:
    """What our built paper actually prints: (number, marks) per numbered slot.

    A compound's shared stem is skipped — it carries the diagram and the context,
    asks nothing on its own account and is worth nothing, so the real paper has no
    numbered item answering to it.
    """
    return [
        (rs.slot.number, rs.slot.marks)
        for rs in build_paper(spec, seed=0)
        if not rs.is_stem
    ]


P1 = _skeleton("2025_mayjune_p1")


# Deviations from the source, each one acknowledged. Keyed by the paper's number,
# valued with what we do instead and why. Anything not in here must match.
DEVIATIONS = {
    "2.2.2": (
        "The paper's 2.2 is one geometric sequence, T_n = 2^(n+2), with four "
        "questions asked about it; 2.2.2 reads T20 off it as a power of 4 (2 marks). "
        "We fill 2.2.1–2.2.4 with four independent flat generators instead of one "
        "shared-stem compound, so our 2.2.2 is a find-n of its own and prices at 3. "
        "The Q2 block still totals the paper's 18 — the re-apportioning is internal. "
        "Closing this wants a shared-stem geometric compound (docs/past-paper-"
        "coverage/README.md records the same precedent as a known skeleton shortcut)."
    ),
    "2.2.4": (
        "Same cause as 2.2.2, and the mark that 2.2.2 borrowed comes from here. The "
        "paper's 2.2.4 sums the terms of that one sequence that are not powers of 4 "
        "(4 marks); ours is a standalone infinite geometric series at 3."
    ),
}


def test_the_paper_asks_the_same_numbered_items_in_the_same_order():
    # numbering is the skeleton: a slot that vanishes, appears or moves is a
    # different paper, whatever the marks add up to
    assert [n for n, _ in _shipped(_MJ2025_P1)] == [s["number"] for s in P1["slots"]]


def test_every_slot_is_worth_what_the_paper_gives_it():
    want = {s["number"]: s["marks"] for s in P1["slots"]}
    off = [
        (num, want[num], marks)
        for num, marks in _shipped(_MJ2025_P1)
        if marks != want[num] and num not in DEVIATIONS
    ]
    assert off == [], (
        "these slots no longer carry the paper's marks: "
        + "; ".join(f"{n} is {ours}, paper gives {theirs}" for n, theirs, ours in off)
        + ". Either put the paper's mark back, or add the slot to DEVIATIONS with "
        "the reason it differs."
    )


def test_a_closed_deviation_is_deleted_not_left_lying():
    # an exception list that only ever grows stops being read; a deviation that has
    # been closed has to leave, so the list always names live divergences only
    want = {s["number"]: s["marks"] for s in P1["slots"]}
    ours = dict(_shipped(_MJ2025_P1))
    stale = [n for n in DEVIATIONS if ours.get(n) == want.get(n)]
    assert stale == [], (
        f"{stale} now match the paper — delete them from DEVIATIONS (and if a "
        "number disappeared from the paper entirely, delete it too)"
    )


@pytest.mark.parametrize("question", sorted(P1["question_marks"], key=int))
def test_each_question_block_totals_what_the_paper_gives_it(question):
    # the coarser pin, and the one that survives our re-apportioning inside Q2:
    # a block may split its marks differently, but it may not be worth a different
    # amount than the question it stands in for
    ours = sum(
        marks for num, marks in _shipped(_MJ2025_P1) if num.split(".")[0] == question
    )
    assert ours == P1["question_marks"][question]


def test_the_paper_is_worth_the_marks_the_real_one_is_worth():
    assert sum(m for _, m in _shipped(_MJ2025_P1)) == P1["total_marks"] == 150


def test_the_skeleton_is_internally_consistent():
    # guards the transcription itself: if the per-question headers and the per-slot
    # marks disagree, the reference data is wrong and every test above is worthless
    per_question: dict[str, int] = {}
    for slot in P1["slots"]:
        per_question.setdefault(slot["number"].split(".")[0], 0)
        per_question[slot["number"].split(".")[0]] += slot["marks"]
    assert per_question == P1["question_marks"]
    assert sum(P1["question_marks"].values()) == P1["total_marks"]
