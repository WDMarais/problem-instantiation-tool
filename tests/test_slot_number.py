"""SlotNumber: a slot's printed number, parsed once.

The reference functions below are the string helpers SlotNumber replaced, kept
verbatim so the replacement is checked against what they did on every number a
paper prints."""

import itertools

import pytest

from worksheets.paper import DRAFT_PAPERS, PAPERS, build_paper
from worksheets.slot_number import BadSlotNumber, SlotNumber


def _old_question_of(number: str) -> str:
    import re

    return re.split(r"[.(]", number, maxsplit=1)[0]


def _old_part_number(parent: str, suffix: str) -> str:
    return f"{parent}{suffix}" if suffix.startswith("(") else f"{parent}.{suffix}"


def _old_is_part_of(number: str, parent: str) -> bool:
    return number.startswith(parent + ".") or number.startswith(parent + "(")


def _every_number() -> list[str]:
    seen: dict[str, None] = {}
    for spec in {**PAPERS, **DRAFT_PAPERS}.values():
        for slot in spec.slots:
            seen.setdefault(slot.number)
        for rs in build_paper(spec, seed=1):
            seen.setdefault(rs.slot.number)
    return list(seen)


_NUMBERS = _every_number()


@pytest.mark.parametrize(
    ("text", "question", "dotted", "bracketed"),
    [
        ("4", "4", (), ()),
        ("6.2.2", "6", ("2", "2"), ()),
        ("6.2.2(a)", "6", ("2", "2"), ("a",)),
        ("14(a)(i)", "14", (), ("a", "i")),
        ("10.1", "10", ("1",), ()),
    ],
)
def test_a_number_splits_into_question_dotted_and_bracketed_levels(
    text, question, dotted, bracketed
):
    n = SlotNumber.parse(text)
    assert (n.question, n.dotted, n.bracketed) == (question, dotted, bracketed)
    assert str(n) == text


@pytest.mark.parametrize("text", ["", "a", "4.", "4(a).1", "4(A)", "(a)", "4..1", "4 "])
def test_a_malformed_number_is_refused_by_name(text):
    with pytest.raises(BadSlotNumber):
        SlotNumber.parse(text)


def test_every_printed_number_reads_back_as_written():
    assert [str(SlotNumber.parse(n)) for n in _NUMBERS] == _NUMBERS


def test_the_question_is_what_the_old_split_gave_on_every_printed_number():
    assert [SlotNumber.parse(n).question for n in _NUMBERS] == [
        _old_question_of(n) for n in _NUMBERS
    ]


def test_part_of_agrees_with_the_old_prefix_test_on_every_pair_of_numbers():
    parsed = {n: SlotNumber.parse(n) for n in _NUMBERS}
    differ = [
        (a, b)
        for a, b in itertools.product(_NUMBERS, repeat=2)
        if parsed[a].is_part_of(parsed[b]) != _old_is_part_of(a, b)
    ]
    assert differ == []


def test_ten_point_one_is_not_a_part_of_one():
    assert not SlotNumber.parse("10.1").is_part_of(SlotNumber.parse("1"))
    assert SlotNumber.parse("1.10").is_part_of(SlotNumber.parse("1"))


@pytest.mark.parametrize("suffix", ["1", "3", "1.2", "(a)", "(b)(ii)"])
def test_a_child_is_numbered_as_the_old_join_numbered_it(suffix):
    for n in _NUMBERS:
        parent = SlotNumber.parse(n)
        if parent.bracketed and not suffix.startswith("("):
            continue
        assert str(parent.child(suffix)) == _old_part_number(n, suffix)


def test_a_dotted_part_below_a_bracketed_level_is_refused():
    with pytest.raises(BadSlotNumber):
        SlotNumber.parse("14(a)").child("1")


@pytest.mark.parametrize("suffix", ["", "a", ".1", "(A)"])
def test_a_malformed_suffix_is_refused(suffix):
    with pytest.raises(BadSlotNumber):
        SlotNumber.parse("4").child(suffix)


def test_a_paper_slot_with_a_malformed_number_is_refused_when_built():
    from worksheets.paper import PaperSlot, StaticContent

    with pytest.raises(BadSlotNumber):
        PaperSlot(
            "4(a).1", 1, "t", static=StaticContent(instruction="x", memo_steps=("x",))
        )
