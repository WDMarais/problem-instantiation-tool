"""Item kinds on cards and papers (worksheets.items): a tap or explain item's memo
ticks add up to its marks as every slot's must, its student copy prints a line
to write a one-answer blank's word on, the options of a pick-every blank to circle,
or the lines to write an explanation on, and its marking data is out of the
maths pass's reach. Numbers only."""

from __future__ import annotations

import re

import pytest

from content.problems.loudspeaker_tap import loudspeaker_tap
from problem_instantiation_tool.choices import Blank
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.points import PointsSpecError, groups_of
from problem_instantiation_tool.registry import InMemoryRegistry
from worksheets.items import (
    DRAWN_HOW,
    PLACEHOLDER_LINE,
    Drawn,
    DrawnLayoutError,
    Explain,
    ExplainLayoutError,
    Placeholder,
    TapLayoutError,
    TapRow,
    Taps,
)
from worksheets.paper import _PAPER_CSS, PaperSlot, PaperSpec, _slot_html, build_paper
from worksheets.templates.physics_recall import template_loudspeaker_tap
from worksheets.ticks import check_slot

SPEC = PaperSpec(
    title="taps",
    source="Cambridge 0625 taps (test)",
    slots=(
        PaperSlot("1(b)(ii)", 2, "vectors", problem_id="vector_quantity_pick"),
        PaperSlot("11(a)", 2, "timescales", problem_id="space_timescale_match"),
        PaperSlot("5(a)", 3, "evaporation", problem_id="evaporation_cooling_explain"),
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


def test_a_one_answer_blank_prints_a_line_to_write_on_and_no_options():
    one = Blank(("a", "b"), frozenset({"a"}))
    every = Blank(("a", "b"), frozenset({"a"}), multi=True)
    in_words = Taps((TapRow("gap", one, "."),), marks=1).question_html("1")
    bare = Taps((TapRow("", one),), marks=1).question_html("2")
    listed = Taps((TapRow("", every),), marks=1).question_html("3")
    assert 'class="tap-gap"' in in_words and "tap-line" not in in_words
    assert 'class="tap-line"' in bare
    assert "tap-line" not in listed
    printed = _PAPER_CSS[_PAPER_CSS.index("@media print {") :]
    assert '.tap-row[data-multi="0"] .tap-opts { display: none; }' in printed


def test_a_preview_has_the_same_words_and_options_with_nothing_to_press():
    engine = Engine(registry=InMemoryRegistry({loudspeaker_tap.id: loudspeaker_tap}))
    params = engine.instantiate(loudspeaker_tap.id, seed=1).params
    taps = template_loudspeaker_tap(params).response
    live, preview = (taps.question_html("7", buttons=b) for b in (True, False))
    for tag in ("button", "aria-pressed", 'role="group"', "Circle"):
        assert tag in live and tag not in preview, tag
    words = re.compile(r'class="tap-words">(.*?)</div>')
    options = re.compile(r'class="tap-opt"[^>]*>([^<]*)<')
    assert words.findall(preview) == words.findall(live) != []
    assert options.findall(preview) == options.findall(live)
    assert len(options.findall(preview)) == sum(len(b.options) for b in taps.blanks)


def test_one_mark_per_pick_ticks_each_answer_line():
    gaps = tuple(
        TapRow(f"gap {i}", Blank(("a", "b"), frozenset({"a"})), ".") for i in range(3)
    )
    lines = Taps(gaps, marks=3).memo_lines()
    assert [line.engine for line in lines] == [1, 1, 1]
    assert lines[0] == "gap 0 <b>a</b>."


def test_a_group_of_gaps_is_one_memo_line_with_one_tick():
    gap = Blank(("a", "b"), frozenset({"a"}))
    rows = (TapRow("the", gap), TapRow("of it", gap, "."), TapRow("then", gap, "."))
    item = Taps(rows, marks=2, groups=((0, 1), (2,)))
    lines = item.memo_lines()
    assert [line.engine for line in lines] == [1, 1, 0]
    assert lines[:2] == ["the <b>a</b> of it <b>a</b>.", "then <b>a</b>."]
    assert "every word" in lines[2]
    assert "groups" in item.marking_data()
    # without groups the page's data is as it was, so served links don't move
    # (the pins hash the repr)
    assert "groups" not in Taps(rows, marks=3).marking_data()
    assert "groups" not in repr(Taps(rows, marks=3))
    assert "groups=((0, 1), (2,))" in repr(item)


def test_a_tap_item_of_a_compound_reads_its_own_part_s_step():
    params = {
        "one": [{"options": ["a", "b"], "accepted": ["a"]}],
        "two": [{"options": ["c", "d"], "accepted": ["d"]}],
    }
    spec = [
        {"kind": "choices", "param_key": k, "part": k, "marks_possible": 1}
        for k in params
    ]
    assert Taps.of(params, spec, leads=[""], part="two").blanks[0].options == ("c", "d")
    with pytest.raises(TapLayoutError):
        Taps.of(params, spec, leads=[""], part="three")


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


def _explain(groups, marks, lines=3):
    return Explain(groups_of(groups), marks, lines)


def test_the_student_copy_gives_lines_to_write_on_in_place_of_working_space():
    html = _slot_html(build_paper(SPEC, seed=1)[2])
    assert "work-space" not in html
    assert '<div class="explain-lines" style="--lines:4">' in html
    assert 'class="explain-text"' in html


def test_separate_points_tick_each_line_with_a_box_to_tick():
    groups = [{"points": ["a"], "cap": 1}, {"points": ["b"], "cap": 1}]
    lines = _explain(groups, 2).memo_lines()
    assert [line.engine for line in lines] == [1, 1]
    assert all('class="ex-pt"' in line for line in lines)
    assert [line.prose for line in lines] == [True, True]


def test_any_two_of_puts_the_ticks_on_its_head_line():
    lines = _explain([{"points": ["a", "b", "c"], "cap": 2}], 2).memo_lines()
    assert lines[0] == "<i>Any two of:</i>" and lines[0].engine == 2
    assert [line.engine for line in lines[1:]] == [0, 0, 0]


def test_caps_past_the_marks_leave_the_ticks_to_a_closing_line():
    groups = [{"points": ["a", "b"], "cap": 2}, {"points": ["c", "d"], "cap": 2}]
    lines = _explain(groups, 3).memo_lines()
    assert lines[-1] == "<i>3 marks at most</i>" and lines[-1].engine == 3
    assert sum(line.engine for line in lines) == 3


def test_a_point_that_needs_another_says_so():
    groups = [
        {
            "points": ["a", {"text": "b", "needs": 0}, {"text": "c", "needs": 0}],
            "cap": 3,
        }
    ]
    lines = _explain(groups, 3).memo_lines()
    assert "only with the point above" in lines[1]
    assert "only with: a" in lines[2]


def test_explain_marking_data_names_no_points_and_no_dollars():
    data = _explain([{"points": ["$E = mc^2$ secret"], "cap": 1}], 1).marking_data()
    assert "$" not in data and "secret" not in data and "&quot;cap&quot;" in data


def test_an_explain_item_is_one_points_step_with_lines():
    params = {"points": [{"points": ["a"], "cap": 1}]}
    spec = {"kind": "points", "marks_possible": 1}
    with pytest.raises(ExplainLayoutError):
        Explain.of(params, [spec, spec], lines=2)
    with pytest.raises(ExplainLayoutError):
        Explain.of(params, {"kind": "choices"}, lines=2)
    with pytest.raises(ExplainLayoutError):
        Explain.of(params, spec, lines=0)
    with pytest.raises(PointsSpecError):
        Explain.of(params, {**spec, "marks_possible": 2}, lines=2)


_POINTS = {"points": [{"points": ["a"], "cap": 1}, {"points": ["b"], "cap": 1}]}
_TWO = {"kind": "points", "marks_possible": 2}


def _drawn(spec=_TWO, **kw):
    kw = {
        "setup": lambda p: "<svg>setup</svg>",
        "model": lambda p: f"<svg>{len(p['points'])} strokes</svg>",
    } | kw
    return Drawn.of(_POINTS, spec, **kw)


def test_a_drawn_item_draws_both_figures_from_its_params_and_ticks_its_points():
    drawn = _drawn()
    assert drawn.setup_svg == "<svg>setup</svg>"
    assert drawn.model_svg == "<svg>2 strokes</svg>"
    lines = drawn.memo_lines()
    assert [line.engine for line in lines] == [1, 1]
    assert all('class="ex-pt"' in line for line in lines)
    assert drawn.memo_attr().startswith(' data-explain="')


def test_a_drawn_item_says_how_to_answer_and_leaves_room_only_for_working():
    html = _drawn().question_html("6(b)")
    assert DRAWN_HOW in html and 'data-num="6(b)"' in html
    assert "work-space" not in html and "<textarea" not in html
    assert 'style="height:16mm"' in _drawn(working_mm=16).question_html("9")
    # the line is for the screen: a printed page is drawn on
    assert ".drawn-how { display: none; }" in _PAPER_CSS


def test_a_drawn_item_is_one_points_step_with_two_different_figures():
    with pytest.raises(DrawnLayoutError):
        _drawn([_TWO, _TWO])
    with pytest.raises(DrawnLayoutError):
        _drawn({"kind": "choices"})
    with pytest.raises(DrawnLayoutError):
        _drawn(model=lambda p: "<svg>setup</svg>")
    with pytest.raises(DrawnLayoutError):
        _drawn(setup=lambda p: "")
    with pytest.raises(DrawnLayoutError):
        _drawn(working_mm=-1)
    with pytest.raises(PointsSpecError):
        _drawn({**_TWO, "marks_possible": 3})


HELD = PaperSpec(
    title="held",
    source="Cambridge 0625 held (test)",
    slots=(
        PaperSlot("1(a)", 2, "vectors", problem_id="vector_quantity_pick"),
        PaperSlot("1(b)", 3, "a drawing", static=Placeholder()),
    ),
    curriculum="cambridge",
)


def test_a_placeholder_keeps_its_number_and_marks_with_nothing_to_answer():
    held = build_paper(HELD, seed=1)[1]
    check_slot(held)  # nothing to mark, so no ticks are owed
    html = _slot_html(held)
    assert PLACEHOLDER_LINE in html
    assert '<span class="slot-num">1(b)</span>' in html
    assert '<span class="slot-marks">(3)</span>' in html
    assert "work-space" not in html and "tap-opt" not in html
    assert [str(line) for line in held.memo_steps] == [PLACEHOLDER_LINE]


def test_a_placeholder_takes_no_parts_or_auto_marks():
    with pytest.raises(ValueError):
        PaperSlot("1(b)", 3, "a drawing", static=Placeholder(), auto_marks=1)
