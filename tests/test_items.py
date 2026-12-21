"""Item kinds on cards and papers (worksheets.items): a tap item's memo ticks add
up to its marks as every slot's must, its student copy prints the options to
circle, and its marking data is out of the maths pass's reach. Numbers only."""

from __future__ import annotations

import pytest

from problem_instantiation_tool.choices import Blank
from worksheets.items import TapLayoutError, TapRow, Taps
from worksheets.paper import PaperSlot, PaperSpec, _slot_html, build_paper
from worksheets.ticks import check_slot

SPEC = PaperSpec(
    title="taps",
    source="Cambridge 0625 taps (test)",
    slots=(
        PaperSlot("1(b)(ii)", 2, "vectors", problem_id="vector_quantity_pick"),
        PaperSlot("11(a)", 2, "timescales", problem_id="space_timescale_match"),
    ),
    curriculum="cambridge",
)


@pytest.mark.parametrize("seed", range(1, 30))
def test_a_tap_item_s_ticks_add_up_to_its_marks(seed):
    for rs in build_paper(SPEC, seed=seed):
        check_slot(rs)


def test_the_student_copy_prints_options_to_circle_in_place_of_working_space():
    html = _slot_html(build_paper(SPEC, seed=1)[0])
    assert "work-space" not in html
    assert "Circle every one that applies" in html
    assert html.count('class="tap-opt"') == 6


def test_one_mark_per_pick_ticks_each_answer_line():
    gaps = tuple(
        TapRow(f"gap {i}", Blank(("a", "b"), frozenset({"a"})), ".") for i in range(3)
    )
    lines = Taps(gaps, marks=3).memo_lines()
    assert [line.engine for line in lines] == [1, 1, 1]
    assert lines[0] == "gap 0 <b>a</b>."


def test_marking_data_hides_its_dollars_from_the_maths_pass():
    blank = Blank(("$x$", "$y$"), frozenset({"$x$"}))
    data = Taps((TapRow("", blank),), marks=1).marking_data()
    assert "$" not in data and "&quot;" in data


def test_a_tap_item_is_one_choices_step_with_a_lead_per_blank():
    params = {"blanks": [{"options": ["a", "b"], "accepted": ["a"]}]}
    spec = {"kind": "choices", "marks_possible": 1}
    with pytest.raises(TapLayoutError):
        Taps.of(params, spec, leads=["one", "two"])
    with pytest.raises(TapLayoutError):
        Taps.of(params, [spec, spec], leads=["one"])
