"""Every served paper's memo ticks add up to its marks (worksheets.ticks).

Every marked slot's memo marks its lines with ``MemoLine``, on every seed the
suite covers: the engine ticks add up to the marks the engine grades, the hand
ticks to the rest, so every served slot shows where its marks are earned."""

from __future__ import annotations

from functools import lru_cache

import pytest

from worksheets.paper import PAPERS, build_paper
from worksheets.ticks import TickMismatch, check_slot, is_ticked

SEEDS = (1, 2, 3)


@lru_cache(maxsize=None)
def _rendered(paper: str, seed: int):
    return build_paper(PAPERS[paper], seed=seed)


def _marked_slots(paper: str, seed: int):
    return [rs for rs in _rendered(paper, seed) if not rs.is_stem]


@pytest.mark.parametrize("paper", list(PAPERS))
def test_every_marked_slot_is_ticked_and_adds_up(paper):
    failures = []
    for seed in SEEDS:
        for rs in _marked_slots(paper, seed):
            where = f"{paper} seed {seed} {rs.slot.number}: "
            if not is_ticked(rs.memo_steps):
                failures.append(f"{where}no ticked line")
                continue
            try:
                check_slot(rs, where=where)
            except TickMismatch as e:
                failures.append(str(e))
    assert not failures, "\n".join(failures)


# ── rendering ────────────────────────────────────────────────────────────────


def test_a_line_that_earns_marks_ends_in_a_tick_per_mark():
    from worksheets.cards import MemoLine
    from worksheets.paper import _ticked_line_html

    html = _ticked_line_html(MemoLine("x = 2", engine=1, hand=1))
    assert 'class="ml earns"' in html
    assert '<span aria-hidden="true">✓✓</span>' in html
    assert '<span class="sr-only">2 marks</span>' in html
    # the tick sits after the line's body, outside the part that scrolls
    assert html.index("ml-body") < html.index("ml-ticks")


@pytest.mark.parametrize("line", ["x = 2", "MEMO"])
def test_a_line_that_earns_nothing_is_quiet(line):
    from worksheets.cards import MemoLine
    from worksheets.paper import _ticked_line_html

    plain = line if line != "MEMO" else MemoLine("x = 2", key="factorise")
    html = _ticked_line_html(plain)
    assert 'class="ml quiet"' in html and "✓" not in html


def test_the_memo_prints_each_question_total_after_its_lines():
    import re

    from worksheets.paper import _memo_section_html

    rendered = _rendered("2025_nov_p1", 1)
    html = _memo_section_html(rendered)
    totals = re.findall(r'<div class="memo-qtotal" data-q="(\d+)">.*?\[(\d+)\]', html)
    want: dict[str, int] = {}
    for rs in rendered:
        want[rs.slot.number.split(".")[0]] = (
            want.get(rs.slot.number.split(".")[0], 0) + rs.slot.marks
        )
    assert [(q, int(m)) for q, m in totals] == list(want.items())
    # after the question's last line, before the next question's first
    assert html.index('data-q="1"') < html.index('<span class="memo-num">2.1.1')


def test_plain_memo_lines_print_as_before():
    # a memo with no MemoLine (an unticked worksheet card, a slot not yet done)
    from worksheets.paper import PaperSlot, RenderedSlot, _memo_row_html

    rs = RenderedSlot(
        slot=PaperSlot("1.1", 2, "t", problem_id="quadratic_formula"),
        instruction="",
        display_math="",
        memo_steps=["x = 1", "x = 2"],
    )
    html = _memo_row_html(rs)
    assert '<div class="ml' not in html and "<div>$x = 1$</div>" in html


# ── term ticks ───────────────────────────────────────────────────────────────


def test_a_line_built_from_parts_reads_as_its_joined_text():
    from worksheets.cards import MemoLine, Ticked

    line = MemoLine.of(
        Ticked("x = 1", engine=1), r" \text{ or } ", Ticked("x = 2", hand=1)
    )
    assert line == r"x = 1 \text{ or } x = 2"  # the text, and so the pins, as before
    assert (line.engine, line.hand) == (1, 1)
    assert line.at == ((5, 1, 0), (len(line), 0, 1))


@pytest.mark.parametrize(
    "kwargs",
    [
        {"engine": 1, "at": ((9, 1, 0),)},  # off the end of the line
        {"engine": 2, "at": ((3, 1, 0), (1, 1, 0))},  # out of order
        {"engine": 1, "at": ((1, 0, 0),)},  # an anchor with no ticks
        {"engine": 1, "at": ((1, 2, 0),)},  # more placed than the line carries
    ],
)
def test_term_ticks_that_do_not_fit_the_line_raise(kwargs):
    from worksheets.cards import MemoLine, TickAnchorError

    with pytest.raises(TickAnchorError):
        MemoLine("x = 1", **kwargs)


def test_a_term_tick_sits_after_its_term_and_the_rest_at_the_end():
    from worksheets.cards import MemoLine, Ticked
    from worksheets.paper import _ticked_line_html

    line = MemoLine.of(Ticked("x = 1", engine=1), r" \text{ or } x = 2", engine=1)
    html = _ticked_line_html(line)
    assert r"x = 1\htmlClass{mt}{\,\checkmark} \text{ or } x = 2$" in html
    assert '<span aria-hidden="true">✓</span>' in html  # the untermed one
    assert '<span class="sr-only">2 marks</span>' in html  # readers hear the total


def test_a_term_tick_in_prose_is_text_and_in_maths_is_maths():
    from worksheets.cards import MemoLine, Ticked
    from worksheets.paper import _with_term_ticks

    line = MemoLine.of(Ticked("$x = 1$", engine=1), " (", Ticked("radii", hand=1), ")")
    out = _with_term_ticks(line)
    assert out.startswith("$x = 1$<span")  # after the closing $: prose
    line = MemoLine.of("$", Ticked("x = 1", engine=1), "$")
    assert _with_term_ticks(line) == r"$x = 1\htmlClass{mt}{\,\checkmark}$"


def test_the_pinned_katex_renders_a_term_tick_and_trusts_nothing_else():
    from content.renderers.katex_static import prerender_body

    assert "enclosing mt" in prerender_body(r"$x = 1\htmlClass{mt}{\,\checkmark}$")
    # any other class stays untrusted: KaTeX shows the command as red source text
    other = prerender_body(r"$\htmlClass{other}{x}$")
    assert "enclosing other" not in other and "#cc0000" in other
