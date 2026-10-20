"""
The hand-mark screen — ``worksheets.audit_hand_marks``.

The other ledger. ``audit_marks`` asks whether the engine's marks are earned;
this asks whether the marks the engine *cannot* grade are. Both halves rot the
same two ways, so they are pinned the same two ways:

- **no unreviewed candidates.** A slot whose memo shows less working than it pays
  for fails until someone reads it and records what the student does for the money.
- **no stale reviews.** A verdict whose slot is no longer a candidate fails until
  the note is deleted — the self-cleaning rule the skeleton pin and the hollow-mark
  screen already use.
- **the verdicts are true**, as far as they can be checked mechanically: a verdict
  that says "the work is a drawing" is checked against a slot that really does grade
  nothing, and the one hollow verdict is checked by looking at what the card prints.
"""

from __future__ import annotations

from worksheets.audit_hand_marks import (
    _REVIEWED,
    _SEEDS,
    report,
    rows,
    stale_reviews,
    unreviewed,
)
from worksheets.paper import DRAFT_PAPERS, PAPERS, build_paper


def test_every_thin_memo_has_been_read():
    assert unreviewed() == [], (
        "these slots pay more hand marks than their memo shows working for, and "
        f"carry no verdict in audit_hand_marks._REVIEWED: {unreviewed()}. Read "
        "them — look at the card and say what the student does for the marks."
    )


def test_no_review_outlives_the_thing_it_describes():
    assert stale_reviews() == [], (
        f"these slots carry a verdict but are no longer candidates: "
        f"{stale_reviews()}. Delete the notes."
    )


def test_the_screen_still_sees_the_papers():
    # a renamed field or a changed auto_marks default could empty this silently,
    # and an empty screen reads exactly like a clean one
    found = rows()
    assert len(found) > 50
    assert sum(r.manual_marks for r in found) > 100
    assert any(r.is_candidate for r in found)


def test_the_candidate_set_does_not_wobble_by_seed():
    # the screen reports the thinnest memo a slot produced over _SEEDS; if a slot
    # were thin on one draw only, the verdict list would flap between runs. It
    # doesn't today, and this says so rather than leaving it to luck.
    papers = {**PAPERS, **DRAFT_PAPERS}
    per_seed = []
    for seed in _SEEDS:
        flagged = set()
        for pid, spec in papers.items():
            for rs in build_paper(spec, seed=seed):
                if rs.is_stem or rs.auto_marks is None:
                    continue
                manual = rs.slot.marks - rs.auto_marks
                if manual > 0 and max(len(rs.memo_steps) - 1, 0) < manual:
                    flagged.add(f"{pid} {rs.slot.number}")
        per_seed.append(flagged)
    assert per_seed[0] == per_seed[1] == per_seed[2]


# ── the verdicts, checked against the papers rather than believed ─────────────


def test_the_sketch_verdicts_really_do_grade_nothing():
    # "the work is the drawing" is only honest where the slot grades nothing at
    # all; a sketch slot that also graded a value would be a different claim
    by_key = {r.key: r for r in rows()}
    for key in ("2025_mj_p1 5.3", "2025_mj_p1 9.4", "2025_mj_p2 2.1"):
        assert by_key[key].auto_marks == 0, key
        assert not _REVIEWED[key].hollow


def test_the_show_that_verdicts_sit_on_show_that_slots():
    # a show-that never grades its stated result (8baa16a), so auto 0 is the rule
    # and not a gap — the verdicts say so and the instructions must agree
    by_key = {r.key: r for r in rows()}
    for key in ("2025_mj_p1 9.1", "2025_mj_p2 3.5", "2025_mj_p2 4.4", "2025_mj_p2 8.2"):
        row = by_key[key]
        assert row.auto_marks == 0, key
        assert "how that" in row.instruction, row.instruction


def test_nothing_is_hollow_because_the_three_were_fixed_not_annotated():
    # 1.1.2 was the only one this screen could see, and the fix was to print the
    # form the source prints rather than to record a verdict. Guard the fix here so
    # a revert shows up as a failing claim and not as a quietly emptier report.
    assert not any(v.hollow for v in _REVIEWED.values())
    printed = {}
    for seed in _SEEDS:
        for rs in build_paper(DRAFT_PAPERS["2024_nov_p1"], seed=seed):
            if rs.slot.number in ("1.1.2", "1.1.4", "1.1.5"):
                printed.setdefault(rs.slot.number, []).append((rs.display_math, rs))
    # 1.1.2 arrives with terms on the right of the equals sign …
    for math, rs in printed["1.1.2"]:
        assert not math.rstrip().endswith("= 0"), math
        assert "collect to standard form" in rs.memo_steps[0]
    # … 1.1.5 with the radical not alone on its side …
    for math, rs in printed["1.1.5"]:
        lhs = math.split("=")[0]
        assert r"\sqrt" in lhs and lhs.rstrip().endswith("x"), math
        assert "isolate the radical" in rs.memo_steps[0]
    # … and 1.1.4 with the middle term's coefficient folded into the exponent
    for math, rs in printed["1.1.4"]:
        assert "^{x + " in math, math
        assert r"\cdot" in rs.memo_steps[0]


def test_the_report_names_what_has_to_be_read():
    text = report()
    assert "225 marks in total" in text
    assert "CONFIRMED HOLLOW — 0 of 225" in text
    assert "UNREVIEWED" not in text  # nothing outstanding today


def test_an_unread_candidate_is_listed_not_crashed_on(monkeypatch):
    # the report exists to show what has to be read, so a candidate with no verdict
    # must land under NEW — not count as hollow and then fail to find its verdict
    key = next(iter(_REVIEWED))
    monkeypatch.delitem(_REVIEWED, key)
    text = report([key.split(" ")[0]])
    assert "NEW — UNREVIEWED" in text and key in text
    assert "CONFIRMED HOLLOW — 0 of" in text
