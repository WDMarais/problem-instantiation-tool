"""
Corpus coverage — ``corpus.coverage``.

The matcher learns (object, asks) pairs from built slots and counts every tagged
sub-question with a learned pair as covered. Checked on hand-made records, so the
counts can be worked out by eye, and once on the real tags and papers.
"""

from __future__ import annotations

from corpus.coverage import (
    STATIC,
    Filled,
    covered,
    gaps,
    learn,
    tag_paper_id,
)
from corpus.funnel import Method, Record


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
    # unplaced: 2025 P2's renumbered Euclidean block, and 2023 Nov P2 1.5 (one slot
    # for three tagged parts). A new one means a built number drifted from its tag.
    assert {(s.paper, s.number.split(".")[0]) for s in learned.unplaced} == {
        ("2025_may_p2", "9"),
        ("2025_may_p2", "10"),
        ("2025_may_p2", "11"),
        ("2023_nov_p2", "1"),
    }
