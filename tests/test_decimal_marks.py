"""Every served document prints its own syllabus's decimal mark: a comma in the NSC
papers and worksheets, a point in the Cambridge papers (``worksheets/conventions.py``).
A template that formats a number itself, past the conventions, shows up here."""

import re
from collections.abc import Iterator

import pytest

from worksheets.conventions import for_curriculum
from worksheets.paper import PAPERS, PaperSpec, RenderedSlot, build_paper
from worksheets.practice_sets import LIVE, worksheet

SEEDS = (1, 2, 3)

# the decimal mark of the other convention, between digits
_POINT = re.compile(r"\d+\.\d+")
_COMMA = re.compile(r"\d(?:\{,\}|,(?!\d{3}\b))\d+")
_SVG_TEXT = re.compile(r"<text\b[^>]*>(.*?)</text>", re.S)
_TAG = re.compile(r"<[^>]*>", re.S)


def _spec(doc: str) -> PaperSpec:
    return PAPERS[doc] if doc in PAPERS else worksheet(doc)


def _printed(rs: RenderedSlot) -> Iterator[str]:
    """What the page prints for a slot: the question, its memo, and the words and
    numbers in its figures (never a figure's coordinates)."""
    yield rs.instruction
    yield rs.display_math
    yield from map(str, rs.memo_steps)
    for svg in (rs.graph_svg, rs.memo_svg):
        for label in _SVG_TEXT.findall(svg or ""):
            yield label


def _wrong_marks(spec: PaperSpec, seed: int) -> list[str]:
    wrong = _POINT if for_curriculum(spec.curriculum).decimal_text == "," else _COMMA
    rendered = build_paper(spec, seed=seed)
    parts = {rs.slot.number for rs in rendered}  # "the condition in 11.1"
    return [
        f"seed {seed}, {rs.slot.number} ({rs.slot.problem_id}): {found} in {text!r}"
        for rs in rendered
        for text in _printed(rs)
        for found in wrong.findall(_TAG.sub(" ", text))
        if found not in parts
    ]


@pytest.mark.parametrize("doc", [*PAPERS, *LIVE])
def test_a_served_document_prints_its_syllabuss_decimal_mark(doc):
    spec = _spec(doc)
    assert [w for seed in SEEDS for w in _wrong_marks(spec, seed)] == []


@pytest.mark.parametrize(
    ("wrong", "text", "found"),
    [
        (_POINT, r"\theta = 71.57^\circ", ["71.57"]),
        (_POINT, r"\theta = 71{,}57^\circ", []),
        (_COMMA, r"\theta = 71{,}57^\circ", ["1{,}57"]),
        (_COMMA, "13,5 m and 2 000,75 m", ["3,5", "0,75"]),
        (_COMMA, "(3, 4) and 12,000", []),
    ],
)
def test_the_patterns_find_the_wrong_mark(wrong, text, found):
    assert wrong.findall(text) == found
