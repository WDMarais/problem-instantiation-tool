"""The earlier parts a part uses (``worksheets/part_needs.py``): every name in the table
is a real part, every served question with a shared stem has been looked at, and no
paper asks a part before one it uses. Numbers only."""

import pytest

from worksheets.paper import PAPERS, PartPick, RenderedSlot, build_paper
from worksheets.part_needs import PART_NEEDS, NeededPartMissing, earlier_parts
from worksheets.practice_sets import TITLES, worksheet

SEED = 3


def _built(doc: str) -> list[RenderedSlot]:
    spec = PAPERS[doc] if doc in PAPERS else worksheet(doc)
    return build_paper(spec, seed=SEED)


@pytest.mark.parametrize("doc", [*PAPERS, *TITLES])
def test_every_part_follows_the_parts_it_uses(doc):
    rendered = _built(doc)
    asked: dict[str, set[str]] = {}
    for rs in rendered:
        if rs.part:
            asked.setdefault(rs.slot.problem_id, set()).add(rs.part)
    # a new question with a shared stem gets an entry, empty if no part uses another
    assert set(asked) <= set(PART_NEEDS)
    order = [rs.slot.number for rs in rendered if not rs.is_stem]
    for number, earlier in earlier_parts(rendered).items():
        assert earlier == sorted(set(earlier), key=order.index)
        assert all(order.index(e) < order.index(number) for e in earlier)


def test_the_table_names_only_parts_some_document_asks():
    asked: dict[str, set[str]] = {}
    for doc in [*PAPERS, *TITLES]:
        spec = PAPERS[doc] if doc in PAPERS else worksheet(doc)
        for slot in spec.slots:
            if slot.problem_id not in PART_NEEDS:
                continue
            if slot.parts is None:  # every part: the build test above reads them
                asked.setdefault(slot.problem_id, set()).add("*")
                continue
            picks = [p.key if isinstance(p, PartPick) else p for p in slot.parts]
            asked.setdefault(slot.problem_id, set()).update(picks)
    assert set(asked) == set(PART_NEEDS)
    for problem, needs in PART_NEEDS.items():
        if "*" not in asked[problem]:
            named = {*needs, *(e for earlier in needs.values() for e in earlier)}
            assert named <= asked[problem], problem


def test_the_parts_a_link_brings_along():
    mj_p1 = earlier_parts(_built("2026_mj_p1"))
    assert mj_p1["8.3"] == ["8.1"]  # p, q and r
    assert mj_p1["2.1.3"] == ["2.1.2"]  # the sum formula
    assert mj_p1["4.9"] == ["4.1", "4.6", "4.8"]  # 4.6 uses 4.1's D in turn
    for alone in ("1.1.4", "6.2.2(b)", "7.3.3"):
        assert alone not in mj_p1


def test_a_part_without_one_it_uses_is_refused():
    rendered = [rs for rs in _built("2026_mj_p1") if rs.slot.number != "8.1"]
    with pytest.raises(NeededPartMissing, match="8.2"):
        earlier_parts(rendered)
