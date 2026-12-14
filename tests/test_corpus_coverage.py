"""
Corpus coverage — ``corpus.coverage``.

The matcher learns (object, asks) pairs from built slots and counts every tagged
sub-question with a learned pair as covered. Checked on hand-made records, so the
counts can be worked out by eye, and once on the real tags and papers.
"""

from __future__ import annotations

import pytest

from corpus.coverage import (
    STATIC,
    Filled,
    UnknownObjectError,
    covered,
    gaps,
    groups,
    learn,
    report_group,
    tag_paper_id,
)
from corpus.funnel import Method, Record
from worksheets.paper import question_of


def _rec(paper: str, q: str, marks: int, obj: str, asks: str) -> Record:
    return Record(
        paper=paper,
        q=q,
        marks=marks,
        caps="algebra",
        methods=(Method(ops=("solve.linear",), marks=(marks,)),),
        object=obj,
        asks=asks,
    )


_RECORDS = [
    _rec("2099_nov_p1", "1.1", 3, "quadratic", "roots"),
    _rec("2099_nov_p1", "1.2a", 2, "cubic", "roots"),
    _rec("2099_nov_p1", "1.2b", 2, "cubic", "turning_point"),
    _rec("2098_nov_p1", "4", 5, "quadratic", "roots"),  # another year, same shape
    _rec("2098_nov_p1", "5", 4, "cubic", "inflection"),  # a new ask on a known object
    _rec("2098_nov_p1", "6", 6, "loan", "payment"),  # a new object
]


def test_a_pair_learned_on_one_paper_covers_it_in_every_year():
    learned = learn(_RECORDS, [Filled("2099_nov_p1", "1.1", 3, "quad_gen")])
    assert learned.by_key[("quadratic", "roots")] == {"quad_gen"}
    assert covered(_RECORDS[3], learned)
    assert not covered(_RECORDS[4], learned)


def test_a_slot_covers_the_letter_split_of_its_number_in_order():
    learned = learn(_RECORDS, [Filled("2099_nov_p1", "1.2", 3, "cubic_gen")])
    assert {("cubic", "roots"), ("cubic", "turning_point")} <= learned.by_key.keys()
    # 3 marks over a 2 + 2 split: the first part full, the second short
    assert learned.filled[("2099_nov_p1", "1.2a")] == 2
    assert learned.filled[("2099_nov_p1", "1.2b")] == 1


def test_a_printed_letter_sets_its_tagged_part():
    learned = learn(_RECORDS, [Filled("2099_nov_p1", "1.2(b)", 1, "loan_gen")])
    assert learned.filled == {("2099_nov_p1", "1.2b"): 1}


def test_a_slot_does_not_cover_a_longer_number_it_prefixes():
    learned = learn(_RECORDS, [Filled("2099_nov_p1", "1", 7, STATIC)])
    assert not learned.by_key
    assert [s.number for s in learned.unplaced] == ["1"]


def test_gaps_group_by_object_and_tell_new_asks_from_new_objects():
    learned = learn(_RECORDS, [Filled("2099_nov_p1", "1.2", 4, "cubic_gen")])
    found = {g.object: g for g in gaps(_RECORDS, learned)}
    assert set(found) == {"quadratic", "cubic", "loan"}
    assert found["quadratic"].marks == 8 and found["quadratic"].papers == {
        "2099_nov_p1",
        "2098_nov_p1",
    }
    assert found["cubic"].asks == {"inflection": 4}
    assert [g.object for g in gaps(_RECORDS, learned)] == ["quadratic", "loan", "cubic"]


def test_groups_split_target_work_into_wire_and_build():
    # 2099 is being drafted: its 1.1 is set (3 of 3); its 1.2a (cubic roots) is a
    # slot away, since 2098's 7 teaches the pair; its 1.2b (turning point) is set
    # nowhere
    records = [*_RECORDS, _rec("2098_nov_p1", "7", 2, "cubic", "roots")]
    slots = [
        Filled("2099_nov_p1", "1.1", 3, "quad_gen"),
        Filled("2098_nov_p1", "5", 4, "cubic_gen"),
        Filled("2098_nov_p1", "7", 2, "cubic_gen"),
    ]
    learned = learn(records, slots)
    found = {g.object: g for g in groups(records, learned, ["2099_nov_p1"])}
    cubic = found["cubic"]
    assert (cubic.wire, cubic.build) == (2, 2)
    assert cubic.setters == {"cubic_gen"} and cubic.status == "extend"
    assert cubic.gap_asks == {"turning_point": 2}
    assert (found["quadratic"].wire, found["quadratic"].build) == (0, 0)
    assert found["quadratic"].status == "built" and found["loan"].status == "new"
    assert found["loan"].papers == {"2098_nov_p1"} and found["cubic"].last == "2099"
    # target work first: cubic has 4 marks of it, the rest none
    assert groups(records, learned, ["2099_nov_p1"])[0].object == "cubic"


def test_a_stand_in_drafts_its_own_paper_but_teaches_no_pair():
    # 2099's 1.2a is drafted by a stand-in: filled there, but cubic roots stay a
    # gap, so 2098's 7 is build, not wire
    records = [*_RECORDS, _rec("2098_nov_p1", "7", 2, "cubic", "roots")]
    slots = [Filled("2099_nov_p1", "1.2(a)", 2, "cubic_gen", stand_in="figure")]
    learned = learn(records, slots)
    assert not learned.by_key
    assert learned.filled == learned.stood == {("2099_nov_p1", "1.2a"): 2}
    found = {g.object: g for g in groups(records, learned, ["2099_nov_p1"])}
    assert (found["cubic"].stand_in, found["cubic"].wire, found["cubic"].build) == (
        2,
        0,
        2,
    )
    # drafting 2098 instead: both its cubic parts need building
    (cubic,) = [
        g for g in groups(records, learned, ["2098_nov_p1"]) if g.object == "cubic"
    ]
    assert (cubic.wire, cubic.build) == (0, 6)


def test_a_given_stand_in_still_teaches_its_pair():
    # same object and ask on other givens: what any learned pair claims
    slots = [Filled("2099_nov_p1", "1.1", 3, "quad_gen", stand_in="given")]
    learned = learn(_RECORDS, slots)
    assert learned.by_key[("quadratic", "roots")] == {"quad_gen"}
    assert learned.stood == {("2099_nov_p1", "1.1"): 3}
    assert covered(_RECORDS[3], learned)


def test_a_static_slot_is_no_setter():
    learned = learn(_RECORDS, [Filled("2098_nov_p1", "6", 6, STATIC)])
    (loan,) = [g for g in groups(_RECORDS, learned) if g.object == "loan"]
    assert loan.covered == 6 and loan.setters == set()


def test_report_group_refuses_an_unknown_object():
    learned = learn(_RECORDS, [])
    with pytest.raises(UnknownObjectError, match="'kite'"):
        report_group(_RECORDS, learned, [], "kite")


def test_a_built_paper_id_is_named_as_its_tag_file():
    assert tag_paper_id("2025_mj_p1") == "2025_may_p1"
    assert tag_paper_id("2024_nov_p2") == "2024_nov_p2"


def test_the_real_papers_teach_the_matcher_and_leave_little_unplaced():
    from corpus.coverage import built_slots
    from corpus.funnel import load, tag_files

    records = load(tag_files())
    learned = learn(records, built_slots())
    # the live 2025 P1 is the paper the pairs were learned from: every mark covered
    p1 = [r for r in records if r.paper == "2025_may_p1"]
    assert all(covered(r, learned) for r in p1)
    # unplaced: 2025 P2's renumbered Euclidean block. A new one means a built number
    # drifted from its tag. (2023 Nov P2 1.5 left on 2026-11-06, when one slot for
    # three tagged parts became 1.5.1–1.5.3.)
    assert {(s.paper, question_of(s.number)) for s in learned.unplaced} == {
        ("2025_may_p2", "9"),
        ("2025_may_p2", "10"),
        ("2025_may_p2", "11"),
    }
