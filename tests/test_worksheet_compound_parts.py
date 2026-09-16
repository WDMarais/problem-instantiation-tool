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
import shutil
import subprocess

import pytest

from content.renderers.katex_static import _deno_bin
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from worksheets.cards import ProblemCard, SubPart
from worksheets.generate import (
    PROBLEMS,
    REGISTRY,
    _answer_key_html,
    _find_chrome,
    _generate_cards,
    _memo_step_html,
    _sections_html,
    build_html,
    html_to_pdf,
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


def test_a_compound_names_the_printed_page_its_sheets_take():
    html = _sections_html([_flat(), _compound()], per_page=2, title='A "B"')
    assert '<section class="page compound-page" style="page: compound-2">' in html
    (rule,) = re.findall(r"@page compound-2 \{.*?\} \}", html)
    assert r'@top-left { content: "A \"B\"";' in rule
    assert '@top-right { content: "Question 2";' in rule


def _have_print_tools() -> bool:
    try:
        _deno_bin()
    except RuntimeError:
        return False
    return bool(_find_chrome() and shutil.which("pdftotext"))


@pytest.mark.skipif(not _have_print_tools(), reason="needs Deno + Chrome + pdftotext")
def test_every_printed_sheet_of_a_compound_carries_the_header(tmp_path):
    page = tmp_path / "acd.html"
    page.write_text(build_html("Triangle ACD", _cards("analytic_geometry_acd", n=2)))
    pdf = tmp_path / "acd.pdf"
    html_to_pdf(page, pdf)
    text = subprocess.run(
        ["pdftotext", "-layout", str(pdf), "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    sheets = text.split("\f")[:-1]
    questions = sheets[: next(i for i, s in enumerate(sheets) if "Worked Answers" in s)]
    headers = [re.match(r"\s*Triangle ACD\s+Question (\d)\n", s) for s in questions]
    assert all(headers), [s[:80] for s, h in zip(questions, headers) if not h]
    numbers = [h.group(1) for h in headers]
    # each card runs onto more than one sheet, and every one of them is headed
    assert numbers == sorted(numbers) and all(numbers.count(q) > 1 for q in "12")
