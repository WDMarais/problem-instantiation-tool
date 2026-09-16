"""
A worksheet prints a compound (shared-stem) card's numbered parts, not just its
stem: each part's number, instruction, marks and working space under the stem, and
each part's memo in the answer key.

A compound's parts don't fit a fixed A4 page beside other questions, so a compound
takes a section of its own that grows with its parts. Flat cards still fill fixed
pages ``per_page`` at a time, numbered among themselves.
"""

from __future__ import annotations

import random
import re

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from worksheets.cards import ProblemCard, SubPart
from worksheets.generate import (
    PROBLEMS,
    REGISTRY,
    _answer_key_html,
    _generate_cards,
    _memo_step_html,
    _sections_html,
)

_ENGINE = Engine(registry=InMemoryRegistry(REGISTRY))


def _cards(pid: str, n: int = 1, seed: int = 3) -> list[ProblemCard]:
    return _generate_cards(_ENGINE, PROBLEMS[pid], random.Random(seed), n, n)


def _flat(text: str = "flat") -> ProblemCard:
    return ProblemCard(instruction=text, display_math="", worked_steps=["x=1"], marks=2)


def _compound(text: str = "stem") -> ProblemCard:
    parts = [
        SubPart("1", "first part", 2, ["a=1"], auto_marks=1),
        SubPart("2", "second part", 3, ["b=2"], auto_marks=1, display_math="y=2x"),
    ]
    return ProblemCard(
        instruction=text, display_math="", worked_steps=[], marks=5, subparts=parts
    )


def test_a_compound_worksheet_card_is_worth_its_parts_headline_marks():
    (card,) = _cards("analytic_geometry_acd")
    assert card.marks == sum(sp.marks for sp in card.subparts) == 19


def test_every_part_is_printed_under_the_stem_with_its_number_and_marks():
    (card,) = _cards("analytic_geometry_acd")
    html = _sections_html([card], per_page=2, title="T")
    assert html.index(card.instruction) < html.index(card.subparts[0].instruction)
    assert "(19 marks)" in html
    for sp in card.subparts:
        assert sp.instruction in html
        n = "mark" if sp.marks == 1 else "marks"
        assert f"1.{sp.suffix}" in html and f"({sp.marks} {n})" in html


def test_a_dotted_suffix_numbers_under_the_question():
    (card,) = _cards("trig_graph_analysis")
    html = _sections_html([card], per_page=2, title="T")
    assert "1.4.1" in html and "1.4.2" in html


def test_a_part_prints_its_own_givens():
    html = _sections_html([_compound()], per_page=2, title="T")
    assert "$$y=2x$$" in html


def test_the_answer_key_gives_every_parts_memo_under_its_number():
    (card,) = _cards("analytic_geometry_acd")
    key = _answer_key_html([card])
    assert "[19]" in key
    at = 0
    for sp in card.subparts:
        at = key.index(f"1.{sp.suffix}", at)
        for step in sp.memo_steps:
            at = key.index(_memo_step_html(step), at)


def test_a_compound_takes_a_growing_section_between_fixed_pages():
    cards = [_flat("f1"), _flat("f2"), _flat("f3"), _compound(), _flat("f4")]
    html = _sections_html(cards, per_page=2, title="T")
    sections = re.findall(r'<section class="([^"]+)".*?</section>', html, re.S)
    assert sections == ["page", "page", "page compound-page", "page"]
    # questions keep their order and numbers; fixed pages count among themselves
    order = [html.index(s) for s in ("f1", "f2", "f3", "stem", "f4")]
    assert order == sorted(order)
    assert "Question 4" in html and "Question 5" in html
    assert re.findall(r"Page \d of \d", html) == [
        "Page 1 of 3",
        "Page 2 of 3",
        "Page 3 of 3",
    ]


def test_a_flat_only_sheet_has_no_compound_section():
    html = _sections_html([_flat(), _flat()], per_page=2, title="T")
    assert "compound" not in html
