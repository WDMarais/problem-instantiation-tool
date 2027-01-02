"""
The demo site — ``demo.app``.

What these pin:

- a page is the generators' own output for its seed: no pool, no second
  rendering path;
- an unseeded URL is sent to a concrete seed, so the address always names the
  variant it shows;
- only listed sheets and papers are served: a name is looked up, never imported
  as given;
- a class set is consecutive students, and each column is that student's own
  variant.
"""

from __future__ import annotations

import hashlib
import html
import importlib
import json
import os
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import demo.app as app_module
import demo.assets as assets
import demo.shell as shell
from content.generators import SHEETS
from content.renderers.a4 import build_html
from content.renderers.katex_static import _deno_bin, inline_style
from demo.app import _PHONE_VIEWPORT as PHONE_VIEWPORT
from demo.app import (
    _SHEET_SECTIONS,
    KATEX_LINK,
    MAX_SEED,
    NEWS_DAYS,
    PRINT_MAX,
    NewsFileError,
    UnknownTier,
    _menu_html,
    _news_in_brief,
    _news_items,
    _section,
    _static,
    app,
)
from demo.app import _THEME_PICKED as THEME_PICKED
from worksheets.paper import PAPERS, build_paper, question_of, render_paper_html


def _have_deno() -> bool:
    try:
        _deno_bin()
    except RuntimeError:
        return False
    return True


needs_deno = pytest.mark.skipif(not _have_deno(), reason="needs Deno (KaTeX)")
client = TestClient(app)


@needs_deno
def test_index_offers_every_sheet_and_paper():
    page = client.get("/")
    assert page.status_code == 200
    for name in SHEETS:
        assert f'data-doc="sheet/{name}"' in page.text
    for pid in PAPERS:
        assert f'data-doc="paper/{pid}"' in page.text
    # the umbrella brand, with this tool as one product under it
    assert 'Chunking Tools <span class="product">· Exam Papers</span>' in page.text
    # rough at the edges, and says so up front; price is a section's, not the site's
    assert '<span class="beta">Beta</span>' in page.text
    masthead = page.text.partition('<header class="masthead">')[2].partition(
        "</header>"
    )[0]
    assert "free" not in masthead.lower()
    # the papers are named after real DBE exams
    assert "not affiliated with or endorsed by" in page.text


@needs_deno
def test_index_says_how_to_use_it_and_where_to_write():
    page = client.get("/").text
    # the title, pitch, how-to and what's new are one dropdown, closed, so the first
    # screen is the tools
    masthead = page.partition('<header class="masthead">')[2].partition("</header>")[0]
    assert masthead.lstrip().startswith('<details class="about">')
    assert masthead.rstrip().endswith("</details>")
    assert "How to use this" in masthead and "What's new" in masthead
    assert 'href="mailto:hello@chunkingtools.com"' in page
    # the menu is a dropdown: closed until the chooser opens it
    assert 'aria-controls="menu"' in page
    assert re.search(r'<nav id="menu" class="picker"[^>]* hidden>', page)


@needs_deno
def test_each_paper_is_named_in_a_few_words_for_the_hand_out_list():
    # the earlier hand-outs say which paper went out, in the paper's own citation
    menu = _menu_html()
    for pid, spec in PAPERS.items():
        assert f'data-doc="paper/{pid}" data-short="{spec.source}"' in menu


@needs_deno
def test_the_papers_lead_the_menu_and_open_by_default():
    # the first document in the menu is the one a bare / opens
    page = client.get("/").text
    first = re.search(r'data-doc="([^"]+)"', page)[1]
    assert first == f"paper/{next(iter(PAPERS))}"


@needs_deno
def test_a_link_to_a_document_opens_with_the_header_folded():
    # a hand-out link lands a student on their paper, not on the pitch and the
    # teacher's controls; folding before first paint keeps the header from flashing
    page = client.get("/").text
    head = page.partition("</head>")[0]
    assert re.search(r"<script>[^<]*\.has\('doc'\)[^<]*'slim'", head)
    assert 'id="more"' in page and 'aria-expanded="false"' in page


def test_the_folded_header_hides_everything_but_the_paper_and_print():
    # a student can't swap their paper for another with one stray tap
    css = (Path(__file__).parents[1] / "demo" / "static" / "demo.css").read_text()
    rule = re.search(r"\.slim :is\(([^)]*)\)\s*\{\s*display: none", css)
    assert rule, "no folded-header rule in demo.css"
    hidden = {s.strip() for s in rule[1].split(",")}
    for control in ("#next", ".view", ".seed", ".bulk", ".choose", "#open"):
        assert control in hidden, control


def _document(served: str) -> str:
    """The served page with the site's own controls taken back off it, and the
    KaTeX fonts it links put back inline.

    The site adds its nav and a report form (and, to a paper, a clock, links to its
    questions, a phone's viewport and, under a memo, self-marking) to a document it
    serves, and links the fonts every page shares; everything else about the page
    has to be the generators'
    output, byte for byte.
    """
    served = served.replace(THEME_PICKED, "", 1).replace(THEME_SWITCH, "", 1)
    served = served.replace(PHONE_VIEWPORT, "", 1)
    assert served.count(NAV) == 1, "the served page carries no nav"
    served = served.replace(NAV, "", 1)
    served = served.replace(ATTEMPTS, "", 1)
    clock, found, rest = served.partition(TIMER)
    if found:
        served = clock + rest.partition("</script>")[2]
    links, found, rest = served.partition(QUESTION_LINKS)
    if found:
        served = links + rest.partition("</script>")[2]
    marking, found, rest = served.partition(SELF_MARKING)
    if found:  # its block ends with selfmark.js, after results.js
        end = f'<script type="module" src="{_static("selfmark.js")}"></script>'
        served = marking + rest.partition(end)[2]
    before, form, after = served.partition(
        f'<link rel="stylesheet" href="{_static("report.css")}">'
    )
    assert form, "the served page carries no report form"
    assert served.count(KATEX_LINK) == 1, "the served page doesn't link the fonts"
    return (before + after.partition("</script>")[2]).replace(
        KATEX_LINK, inline_style()
    )


@needs_deno
def test_sheet_is_the_generators_own_output():
    make_sheet = importlib.import_module("content.generators.linear_balance").make_sheet
    page = client.get("/sheet/linear_balance", params={"seed": 7})
    assert page.status_code == 200
    assert _document(page.text) == build_html(make_sheet(seed=7))


@needs_deno
def test_paper_is_the_generators_own_output():
    spec = PAPERS["2025_mj_p1"]
    page = client.get("/paper/2025_mj_p1", params={"seed": 7})
    assert page.status_code == 200
    expected = render_paper_html(spec, build_paper(spec, seed=7), seed=7)
    assert _document(page.text) == expected


@needs_deno
def test_a_paper_handed_out_before_its_memo_carries_none():
    # a teacher hands the papers out first and the memo later: the same paper, the
    # memo section and its tab left off
    whole = client.get("/paper/2025_mj_p1", params={"seed": 7}).text
    held = client.get("/paper/2025_mj_p1", params={"seed": 7, "memo": 0}).text
    assert 'id="memo"' in whole and 'data-target="memo"' in whole
    assert 'id="memo"' not in held and 'data-target="memo"' not in held
    assert "Marking Memorandum" not in held
    # every question is still there, word for word
    question = re.compile(r'<section class="qsection" id="q.*?</section>', re.S)
    assert question.findall(held) == question.findall(whole)


NAV = shell.nav(shell.PAPERS)
ATTEMPTS = f'<script src="{_static("attempts.js")}" defer></script>'
SELF_MARKING = f'<link rel="stylesheet" href="{_static("selfmark.css")}">'
QUESTION_LINKS = f'<link rel="stylesheet" href="{_static("question.css")}">'
TIMER = f'<link rel="stylesheet" href="{_static("timer.css")}">'
THEME_SWITCH = (
    f'<link rel="stylesheet" href="{_static("theme.css")}">'
    f'<script src="{_static("theme.js")}" defer></script>'
)


@needs_deno
@pytest.mark.parametrize("memo", ["1", "0", "only"])
def test_a_paper_on_screen_can_be_read_dark(memo):
    # the page's own stylesheet holds both themes; the site adds the switch, and
    # applies a theme picked on an earlier page in <head>, before the first paint
    page = client.get("/paper/2025_mj_p1", params={"seed": 7, "memo": memo}).text
    assert page.count(THEME_SWITCH) == 1 and page.count(THEME_PICKED) == 1
    head = page.partition("</head>")[0]
    assert THEME_PICKED in head and ':root[data-theme="dark"]' in head
    for asset in ("theme.js", "theme.css"):
        assert client.get(f"/static/{asset}").status_code == 200


@needs_deno
@pytest.mark.parametrize(
    ("params", "seconds"),
    [
        # 1.2 minutes a mark: 3 hours for the 150-mark paper
        ({"seed": 7}, 3 * 60 * 60),
        ({"seed": 7, "memo": "0"}, 3 * 60 * 60),
        # a redo set is timed for its own parts: 1.1.2 (3) + 4.3 (2) + 9.1 (2)
        ({"seed": 7, "parts": "1.1.2,4.3,9.1"}, None),
    ],
)
def test_a_paper_to_be_worked_carries_an_exam_pace_clock(params, seconds):
    page = client.get("/paper/2025_mj_p1", params=params).text
    assert page.count(TIMER) == 1
    mount = re.search(r'<div class="pit-timer"([^>]*)>', page).group(1)
    attrs = dict(re.findall(r'data-(\w+)="([^"]*)"', mount))
    assert attrs["doc"] == "paper/2025_mj_p1" and attrs["seed"] == "7"
    assert attrs["parts"] == params.get("parts", "")
    if seconds is None:
        # recomputed from the marks the page itself prints for those parts
        marks = re.findall(r'<span class="slot-marks">\((\d+)\)</span>', page)
        seconds = sum(int(m) for m in marks) * 72
    assert int(attrs["seconds"]) == seconds
    # the clock goes ahead of self-marking, so it sits before the marks tally
    if "memo" not in params:
        assert page.index(TIMER) < page.index(SELF_MARKING)
    for asset in ("timer.js", "timer.css"):
        assert client.get(f"/static/{asset}").status_code == 200


def _formulas_attr(path: str) -> str:
    page = client.get(path, params={"seed": 7}).text
    mount = re.search(r'<div class="pit-timer"([^>]*)>', page).group(1)
    return re.search(r'data-formulas="([^"]*)"', mount).group(1)


@needs_deno
def test_an_nsc_paper_s_bar_links_the_formulas_and_a_cambridge_one_not():
    """The formulas page is the NSC's set; a Cambridge paper has its own."""
    assert _formulas_attr("/paper/2025_mj_p1") == "/formulas"
    assert _formulas_attr("/paper/0580_2025_specimen_p4") == ""


@needs_deno
def test_the_formulas_page_is_typeset_and_links_the_official_sheet():
    got = client.get("/formulas")
    assert got.status_code == 200
    body = got.text.split("<body>", 1)[1]
    # every formula typeset on the server: no raw TeX left for the reader
    assert "$" not in body and body.count('class="katex"') >= 30
    assert 'href="https://www.education.gov.za/' in body
    assert "Print this page or copy it out by hand" in " ".join(body.split())
    assert client.get("/static/formulas.css").status_code == 200


@needs_deno
def test_a_memo_sent_on_its_own_has_no_clock():
    page = client.get("/paper/2025_mj_p1", params={"seed": 7, "memo": "only"}).text
    assert TIMER not in page and "pit-timer" not in page


@needs_deno
@pytest.mark.parametrize("memo", ["1", "only"])
def test_a_paper_with_its_memo_can_be_self_marked(memo):
    # the student ticks their marks against the memo; the page says which variant,
    # so marks kept in the browser belong to this paper and no other
    page = client.get("/paper/2025_mj_p1", params={"seed": 7, "memo": memo}).text
    assert page.count(SELF_MARKING) == 1
    assert 'class="pit-selfmark" data-doc="paper/2025_mj_p1" data-seed="7"' in page
    assert f'<script type="module" src="{_static("selfmark.js")}"></script>' in page
    for asset in ("selfmark.js", "selfmark.css"):
        assert client.get(f"/static/{asset}").status_code == 200


# a part's number: 4.3, 6.2.2(b) where a part is lettered, or Cambridge's 14(a)(ii)
NUM = r"[\d.]+(?:\([a-z]+\))*"


@needs_deno
@pytest.mark.parametrize("pid", sorted(PAPERS))
def test_the_memo_carries_what_self_marking_reads(pid):
    # selfmark.js reads each memo line's number and marks off the renderer's markup;
    # if that markup moves, the totals would quietly come out wrong
    page = client.get(f"/paper/{pid}", params={"seed": 7}).text
    memo = page.partition('<section class="qsection" id="memo">')[2]
    # past a row's worth of questions the tabs give way to "qnav long"
    assert '<div class="memo"><h2>' in memo and '<nav class="qnav' in page
    rows = re.findall(
        # a tapped, quantity or self-marked part carries what its marking reads
        rf'<div class="memo-row(?: memo-break)?" id="m{NUM}" data-q="\d+"'
        r'(?: data-(?:taps|quantity|explain)="[^"]*")?>'
        rf'<span class="memo-num">({NUM})</span>'
        r'.*?<span class="memo-marks">\[(\d+)\]</span>',
        memo,
        re.S,
    )
    # a row that starts a printed page carries memo-break too (selfmark.js reads
    # .memo-row, so it still counts)
    assert len(rows) == len(re.findall(r'class="memo-row[ "]', memo))
    assert sum(int(m) for _, m in rows) == PAPERS[pid].total_marks


MEMO_NUMS = re.compile(rf'<span class="memo-num">({NUM})</span>')
SLOT_NUMS = re.compile(rf'<span class="slot-num">({NUM})</span>')


@needs_deno
def test_a_redo_set_is_those_parts_of_that_students_paper():
    # the parts a student dropped marks on, from a fresh paper: each is word for word
    # what the whole paper shows at that seed, so a report or a mark means the same
    params = {"seed": 7, "parts": "1.1.2,4.3,9.1", "redo": "1"}
    redo = client.get("/paper/2025_mj_p1", params=params)
    assert redo.status_code == 200
    whole = client.get("/paper/2025_mj_p1", params={"seed": 7}).text
    assert SLOT_NUMS.findall(redo.text) == MEMO_NUMS.findall(redo.text)
    assert MEMO_NUMS.findall(redo.text) == ["1.1.2", "4.3", "9.1"]
    rows = MEMO_ROW.findall(redo.text)
    assert len(rows) == 3 and set(rows) <= set(MEMO_ROW.findall(whole))
    assert "Redo: 3 parts of" in redo.text and "Paper #0007" in redo.text
    assert 'data-doc="paper/2025_mj_p1" data-seed="7"' in redo.text


PAPER_SUB = re.compile(r'<div class="paper-sub">(.*?)</div>')


@needs_deno
@pytest.mark.parametrize(
    ("parts", "redo", "said"),
    [
        # a link to a question may be someone's first visit: nothing to redo yet
        ("1.1.1", None, "Question 1.1.1 · {} marks"),
        ("4.3,1.1.2", None, "Questions 1.1.2 and 4.3 · {} marks"),
        ("1.1.1,1.1.2,4.3", None, "Questions 1.1.1, 1.1.2 and 4.3 · {} marks"),
        ("1.1.1,1.1.2,1.1.3,4.3,9.1", None, "5 questions from this paper · {} marks"),
        ("1.1.1", "1", "Redo: 1 part of 2025 May/June P1, new numbers · {} marks"),
    ],
)
def test_a_page_of_some_parts_says_which_and_only_a_redo_says_redo(parts, redo, said):
    params = {"seed": 7, "parts": parts} | ({"redo": redo} if redo else {})
    page = client.get("/paper/2025_mj_p1", params=params).text
    marks = re.findall(r'<span class="slot-marks">\((\d+)\)</span>', page)
    assert PAPER_SUB.findall(page) == [said.format(sum(int(m) for m in marks))]


@needs_deno
@pytest.mark.parametrize(
    ("extra", "href"),
    [
        ({}, "/paper/2025_mj_p1?seed=7#q4"),
        # a memo held back stays held back on the whole paper
        ({"memo": "0"}, "/paper/2025_mj_p1?seed=7&amp;memo=0#q4"),
    ],
)
def test_a_page_of_some_parts_leads_to_its_whole_paper(extra, href):
    params = {"seed": 7, "parts": "4.3"} | extra
    page = client.get("/paper/2025_mj_p1", params=params).text
    assert page.count('class="pit-again"') == 1
    assert f'<a href="{href}" target="_top">Open the full paper →</a>' in page
    whole = client.get("/paper/2025_mj_p1", params={"seed": 7} | extra).text
    assert 'class="pit-again"' not in whole
    # both carry the script that copies a link or draws new numbers
    for p in (page, whole):
        assert f'<script src="{_static("question.js")}" defer></script>' in p
    memo = client.get("/paper/2025_mj_p1", params=params | {"memo": "only"}).text
    assert "pit-again" not in memo and "pit-question" not in memo


@needs_deno
def test_a_redo_set_can_name_a_lettered_part():
    # 2026 P1 6.2.2 has parts (a) and (b); dropping marks on (b) redoes (b) alone
    redo = client.get("/paper/2026_mj_p1", params={"seed": 7, "parts": "6.2.2(b)"})
    assert redo.status_code == 200
    assert MEMO_NUMS.findall(redo.text) == ["6.2.2(b)"]


@needs_deno
def test_a_redo_set_can_name_a_cambridge_sub_part():
    # 0580 P4 numbers its parts 14(a)(ii): a lettered part with a roman one under it
    params = {"seed": 7, "parts": "14(a)(ii),22(b)"}
    redo = client.get("/paper/0580_2025_specimen_p4", params=params)
    assert redo.status_code == 200
    assert MEMO_NUMS.findall(redo.text) == ["14(a)(ii)", "22(b)"]
    assert SLOT_NUMS.findall(redo.text) == ["14(a)(ii)", "22(b)"]


MEMO_ROW = re.compile(
    r'<div class="memo-row" id="m[^"]+" data-q="\d+">'
    r'.*?class="memo-meta">.*?</span></div>',
    re.S,
)
# a question 4 stem, up to the first part under it
STEM_4 = re.compile(
    r'<section class="qsection" id="q4">.*?<div class="slot depth-', re.S
)


@needs_deno
def test_a_redo_part_of_a_compound_question_brings_its_stem():
    # 4.3 can't be done without question 4's graph and function
    redo = client.get("/paper/2025_mj_p1", params={"seed": 7, "parts": "4.3"}).text
    whole = client.get("/paper/2025_mj_p1", params={"seed": 7}).text
    stem = STEM_4.search(redo).group()
    assert 'class="slot stem' in stem and "<svg" in stem
    # the same stem as the whole paper's, bar the question's total
    strip = re.compile(r'<span class="q-marks">\[\d+\]</span>')
    assert strip.sub("", stem) == strip.sub("", STEM_4.search(whole).group())
    assert 'id="q5"' not in redo


@pytest.mark.parametrize(
    ("params", "status"),
    [
        ({"seed": 7, "parts": "4"}, 404),  # a stem carries no marks of its own
        ({"seed": 7, "parts": "1.1.2,99.1"}, 404),
        ({"seed": 7, "parts": "1.1.2;4.3"}, 422),
        ({"parts": "1.1.2"}, 422),  # unseeded: a redo set is drawn by the page
    ],
)
def test_a_redo_set_names_real_parts_of_a_seeded_paper(params, status):
    assert client.get("/paper/2025_mj_p1", params=params).status_code == status


@needs_deno
def test_a_paper_handed_out_without_its_memo_has_nothing_to_mark_against():
    page = client.get("/paper/2025_mj_p1", params={"seed": 7, "memo": 0}).text
    assert SELF_MARKING not in page and "pit-selfmark" not in page


@needs_deno
def test_the_memo_sent_later_is_the_memo_alone():
    # sent once the papers are written: the memo, without the paper again
    whole = client.get("/paper/2025_mj_p1", params={"seed": 7}).text
    memo = client.get("/paper/2025_mj_p1", params={"seed": 7, "memo": "only"}).text
    section = re.compile(r'<section class="qsection" id="memo">.*?</section>', re.S)
    assert section.findall(memo) == section.findall(whole) != []
    assert '<section class="qsection" id="q' not in memo
    assert "Paper #0007" in memo  # still says whose it is


_PAPER_LINK = re.compile(r'<p class="memo-paper"><a href="([^"]*)" target="_top">')


@needs_deno
@pytest.mark.parametrize(
    ("path", "parts"),
    [
        ("/paper/2025_mj_p1", None),
        ("/paper/2025_mj_p1", "1.1.2,4.3"),
        (f"/worksheet/{sorted(app_module.LIVE_WORKSHEETS)[0]}", None),
    ],
)
def test_a_memo_sent_on_its_own_leads_to_its_paper(path, parts):
    params = {"seed": 7} | ({"parts": parts} if parts else {})
    memo = client.get(path, params=params | {"memo": "only"}).text
    (href,) = _PAPER_LINK.findall(memo)
    got = client.get(html.unescape(href))
    assert got.status_code == 200
    # the very page handed out: this seed, these parts, and still no memo on it
    assert got.text == client.get(path, params=params | {"memo": "0"}).text
    assert 'id="memo"' not in got.text
    # a page with its questions on it needs no such link
    for setting in ("1", "0"):
        page = client.get(path, params=params | {"memo": setting}).text
        assert not _PAPER_LINK.search(page)


def test_a_memo_setting_that_is_not_one_is_refused():
    page = client.get("/paper/2025_mj_p1", params={"seed": 7, "memo": "maybe"})
    assert page.status_code == 422


@needs_deno
def test_class_set_is_consecutive_students_wrapping_past_the_last_id():
    page = client.get("/classset/sheet/linear_balance", params={"seed": MAX_SEED - 1})
    assert page.status_code == 200
    students = re.findall(r"Student #(\d{4})", page.text)
    assert students == ["9998", "9999", "0001", "0002"]


@needs_deno
@pytest.mark.parametrize("copy", ["paper", "memo"])
def test_a_class_print_is_every_students_own_copy_in_order(copy):
    page = client.get(
        "/print/paper/2025_mj_p1",
        params={"seed": MAX_SEED - 1, "count": 3, "copy": copy},
    ).text
    body = page.partition("<body>")[2]  # the title names the first and last
    # the masthead prints each copy's ID once; the memo's heading prints it again
    ids = list(dict.fromkeys(re.findall(r"Paper #(\d{4})", body)))
    assert ids == ["9998", "9999", "0001"]
    assert ('id="memo"' in page) == (copy == "memo")
    assert ('id="q1"' in page) == (copy == "paper")


@needs_deno
def test_a_class_print_pads_each_copy_to_whole_sheets():
    # P1's student copy prints at 21 pages: each one gets a blank page after it
    page = client.get(
        "/print/paper/2025_mj_p1", params={"seed": 5, "count": 3, "copy": "paper"}
    ).text
    assert page.count('<div class="sheet-pad"></div>') == 3


@pytest.mark.parametrize("count", [0, PRINT_MAX + 1])
def test_a_class_print_is_a_few_copies_at_most(count):
    page = client.get("/print/paper/2025_mj_p1", params={"seed": 1, "count": count})
    assert page.status_code == 422


def test_an_unseeded_class_print_keeps_its_size_and_copy():
    page = client.get(
        "/print/paper/2025_mj_p2",
        params={"count": 2, "copy": "memo"},
        follow_redirects=False,
    )
    assert page.status_code == 307
    assert re.fullmatch(
        r"/print/paper/2025_mj_p2\?seed=\d+&count=2&copy=memo",
        page.headers["location"],
    )


def test_a_class_print_of_an_unlisted_paper_is_404():
    page = client.get("/print/paper/1999_nov_p2", params={"seed": 1})
    assert page.status_code == 404


# KaTeX keeps each formula's source, HTML-escaped, in the output it renders
@needs_deno
def test_sheet_class_set_shows_each_students_own_examples():
    make_sheet = importlib.import_module("content.generators.linear_collect").make_sheet
    page = client.get("/classset/sheet/linear_collect", params={"seed": 412})
    for seed in range(412, 416):
        for ex in make_sheet(seed=seed).collapsed:
            assert html.escape(ex.equation) in page.text
            assert html.escape(ex.answer) in page.text


@needs_deno
def test_paper_class_set_shows_each_students_own_questions():
    spec = PAPERS["2025_mj_p1"]
    page = client.get("/classset/paper/2025_mj_p1", params={"seed": 412})
    for seed in range(412, 416):
        for rs in build_paper(spec, seed=seed):
            if rs.generated and not rs.is_stem and rs.display_math:
                assert html.escape(rs.display_math) in page.text


@needs_deno
def test_every_menu_section_shows_its_tier():
    menu = _menu_html()
    headings = re.findall(r"<h2>(.*?)</h2>", menu)
    # the papers, a section per board's group, the sheets, then the worksheets
    groups = {app_module._paper_name(s.source).group for s in PAPERS.values()}
    worksheets = bool(app_module.LIVE_WORKSHEETS or app_module.DRAFTS)
    assert len(headings) == len(_SHEET_SECTIONS) + len(groups) + worksheets
    for heading in headings:
        assert re.search(r'<span class="tier tier-[a-z]+">', heading), heading


def test_a_paper_is_named_by_its_sitting_and_number():
    assert app_module._paper_label("2026 May/June P1") == "May/June 2026 · Paper 1"
    assert app_module._paper_label("2024 November P2 (partial)") == (
        "November 2024 · Paper 2"
    )
    with pytest.raises(app_module.UnlabelledPaper, match="Grade 11"):
        app_module._paper_label("2024 November Grade 11")


def test_a_cambridge_paper_is_named_by_its_syllabus_sitting_and_number():
    assert app_module._paper_label("Cambridge 0580 2025 Specimen P4") == (
        "Cambridge 0580 · Specimen 2025 · Paper 4"
    )
    with pytest.raises(app_module.UnlabelledPaper, match="Paper 4"):
        app_module._paper_label("Cambridge 0580 2025 specimen Paper 4")


@needs_deno
def test_the_menu_names_no_paper_in_house_jargon():
    menu = _menu_html()
    for pid, spec in PAPERS.items():
        # the button's own words, its lead included (the chooser shows them all)
        button = re.search(rf'data-doc="paper/{pid}"[^>]*>(.*?)</button>', menu)[1]
        form = re.search(r'<span class="doc-form">(.*?)</span><span', button)[1]
        text = html.unescape(re.sub(r"<[^>]+>", "", form))
        assert text == app_module._paper_label(spec.source)
    assert "Variable instantiation" not in menu and "—" not in menu


def test_a_section_with_an_unknown_tier_raises():
    with pytest.raises(UnknownTier, match="tier 'gratis' is not one of"):
        _section("Somewhere", "gratis", [])


def _paper_sections(menu: str) -> dict[str, str]:
    """Each board's paper sections, joined: a board with two subjects (Cambridge's
    0580 and 0625) has a section for each."""
    sections: dict[str, str] = {}
    for board, body in re.findall(
        r'<section class="menu-section papers" data-board="([a-z]+)">'
        r"(.*?)</section>",
        menu,
    ):
        sections[board] = sections.get(board, "") + body
    return sections


@needs_deno
def test_the_papers_are_grouped_by_board_each_with_its_own_disclaimer():
    sections = _paper_sections(_menu_html())
    assert list(sections) == ["nsc", "cambridge"]
    for pid, spec in PAPERS.items():
        assert f'data-doc="paper/{pid}"' in sections[spec.curriculum], pid
    assert "Department of Basic Education" in sections["nsc"]
    assert "Cambridge" not in sections["nsc"]
    assert "Cambridge University Press &amp; Assessment" in sections["cambridge"]
    assert "Department of Basic Education" not in sections["cambridge"]


@needs_deno
def test_a_sitting_s_papers_share_its_row():
    nsc = _paper_sections(_menu_html())["nsc"]
    row = re.search(
        r'<li class="sitting"><span class="sitting-name">'
        r"May/June 2026</span>(.*?)</ul></li>",
        nsc,
    )[1]
    assert re.findall(r'data-doc="paper/([^"]+)"', row) == ["2026_mj_p1", "2026_mj_p2"]


@needs_deno
def test_the_board_switch_names_each_board_the_menu_holds():
    switch = re.search(r'<div class="boards"[^>]*>(.*?)</div>', _menu_html())[1]
    assert re.findall(r'data-board="([a-z]+)"[^>]*>([^<]+)<', switch) == [
        ("nsc", "NSC"),
        ("cambridge", "Cambridge"),
    ]


def test_a_paper_of_an_unknown_board_raises(monkeypatch):
    monkeypatch.delitem(app_module._BOARDS, "cambridge")
    with pytest.raises(app_module.UnknownPaperGroup, match="board 'cambridge'"):
        app_module._paper_group("p", PAPERS["0580_2025_specimen_p4"])


def test_a_paper_outside_the_menu_s_groups_raises():
    from dataclasses import replace

    spec = PAPERS["0580_2025_specimen_p4"]
    biology = replace(spec, source="Cambridge 0610 2025 Specimen P4")
    with pytest.raises(app_module.UnknownPaperGroup, match="'cambridge 0610'"):
        app_module._paper_group("p", biology)
    wrong_board = replace(spec, source="2025 May/June P1")
    with pytest.raises(app_module.UnknownPaperGroup, match="curriculum is 'cambridge'"):
        app_module._paper_group("p", wrong_board)


def test_the_front_page_lists_its_papers_by_board():
    page = client.get("/home").text
    groups = re.findall(r'<optgroup label="([^"]+)">(.*?)</optgroup>', page)
    assert [label for label, _ in groups] == [
        "NSC Grade 12 Maths",
        "Cambridge IGCSE Maths 0580",
        "Cambridge IGCSE Physics 0625",
    ]
    assert '<option value="0580_2025_specimen_p4"' in groups[1][1]
    assert ">Specimen 2025 · Paper 4</option>" in groups[1][1]
    assert '<option value="0625_2026_mj_p42"' in groups[2][1]
    assert ">May/June 2026 · Paper 42</option>" in groups[2][1]


@pytest.mark.parametrize(
    "path",
    [
        "/sheet/linear_balance",
        "/paper/2025_mj_p1",
        "/classset/sheet/linear_balance",
        "/classset/paper/2025_mj_p1",
    ],
)
def test_unseeded_url_is_pinned_to_a_seed(path):
    page = client.get(path, follow_redirects=False)
    assert page.status_code == 307
    m = re.fullmatch(re.escape(path) + r"\?seed=(\d+)", page.headers["location"])
    assert m and 1 <= int(m.group(1)) <= MAX_SEED


# `base` is a real module under content.generators, just not a sheet
@pytest.mark.parametrize(
    "path",
    [
        "/sheet/base",
        "/sheet/nope",
        "/paper/nope",
        "/classset/sheet/base",
        "/classset/paper/nope",
    ],
)
def test_unlisted_document_is_404(path):
    assert client.get(path, params={"seed": 1}).status_code == 404


@pytest.mark.parametrize("seed", [0, MAX_SEED + 1])
def test_seed_outside_the_id_range_is_rejected(seed):
    page = client.get("/sheet/linear_balance", params={"seed": seed})
    assert page.status_code == 422


# ── serving it ────────────────────────────────────────────────────────────────


def test_health_check_answers_without_generating_anything():
    page = client.get("/healthz")
    assert page.status_code == 200
    assert page.text == "ok"


def test_the_site_asks_not_to_be_indexed():
    robots = client.get("/robots.txt")
    assert robots.status_code == 200
    # search engines are kept out; the general group closes the file
    assert robots.text.splitlines()[-2:] == ["User-agent: *", "Disallow: /"]
    # a crawler that skips robots.txt still sees the header on every page
    for path in ("/healthz", "/robots.txt", "/sheet/nope", "/static/demo.css"):
        assert client.get(path).headers["x-robots-tag"] == "noindex, nofollow"


def test_every_response_carries_the_browser_safety_headers():
    """Pages may be framed only by the site's own viewer, files are taken as the type
    they're sent as, and a link followed off the site carries only the origin."""
    for path in ("/healthz", "/", "/sheet/nope", "/static/demo.css"):
        headers = client.get(path).headers
        assert headers["x-frame-options"] == "SAMEORIGIN"
        assert headers["x-content-type-options"] == "nosniff"
        assert headers["referrer-policy"] == "strict-origin-when-cross-origin"


def test_link_preview_fetchers_may_read_the_site():
    """Facebook's fetcher obeys robots.txt: without its own Allow group, a link
    posted to a group would show as a bare URL with no card."""
    groups = [g.splitlines() for g in client.get("/robots.txt").text.split("\n\n")]
    previews = groups[0]
    assert "User-agent: facebookexternalhit" in previews
    assert previews[-1] == "Allow: /"


@needs_deno
@pytest.mark.parametrize(
    ("path", "url"),
    [
        ("/", "https://beta.chunkingtools.com/"),
        (
            "/classset/paper/2025_mj_p1?seed=42",
            "https://beta.chunkingtools.com/classset/paper/2025_mj_p1?seed=42",
        ),
    ],
)
def test_a_shared_page_carries_a_preview_card(path, url):
    page = client.get(path).text
    meta = dict(re.findall(r'<meta property="(og:[a-z:]+)" content="([^"]*)"', page))
    assert meta["og:url"] == html.escape(url)
    # absolute, because the fetcher asks for the image itself
    image = meta["og:image"]
    assert image == "https://beta.chunkingtools.com/static/preview.png"
    served = client.get(image.removeprefix("https://beta.chunkingtools.com"))
    assert served.status_code == 200
    assert served.headers["content-type"] == "image/png"
    assert '<meta name="twitter:card" content="summary_large_image">' in page


# ── reporting a problem ───────────────────────────────────────────────────────


@pytest.fixture
def reports(tmp_path, monkeypatch):
    """Send reports to a temporary file, as systemd's StateDirectory does on the box."""
    monkeypatch.setenv("STATE_DIRECTORY", str(tmp_path))
    return tmp_path / "reports.jsonl"


def _lines(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_a_report_records_the_variant_it_is_about(reports):
    sent = {"doc": "paper/2025_mj_p1", "seed": 4173, "question": "4.2", "text": "3 dp"}
    assert client.post("/report", json=sent).status_code == 204
    (recorded,) = _lines(reports)
    # doc and seed are what make it replayable: they regenerate that exact page
    assert {k: recorded[k] for k in sent} == sent
    assert recorded["at"].endswith("+00:00")


@pytest.fixture
def pushes(monkeypatch):
    """Catch the phone pushes a report sends, rather than posting them to ntfy."""
    sent = []
    monkeypatch.setattr(app_module, "_post", lambda req: sent.append(req))
    return sent


def test_a_report_pushes_to_the_phone_with_a_link_to_its_page(
    reports, pushes, monkeypatch
):
    monkeypatch.setenv("PIT_NTFY_TOPIC", "pit-test-topic")
    sent = {"doc": "paper/2025_mj_p1", "seed": 412, "question": "1.1.1", "text": "hi"}
    assert client.post("/report", json=sent).status_code == 204
    (req,) = pushes
    assert req.full_url == "https://ntfy.sh/pit-test-topic"
    assert req.data.decode() == "hi"
    assert "Q1.1.1" in req.headers["Title"] and "#0412" in req.headers["Title"]
    assert req.headers["Click"] == (
        "https://beta.chunkingtools.com/paper/2025_mj_p1?seed=412"
    )
    assert len(_lines(reports)) == 1  # the file is the record; the push is a nudge


def test_without_a_topic_a_report_is_only_recorded(reports, pushes, monkeypatch):
    monkeypatch.delenv("PIT_NTFY_TOPIC", raising=False)
    sent = {"doc": "paper/2025_mj_p1", "seed": 412, "text": "hi"}
    assert client.post("/report", json=sent).status_code == 204
    assert pushes == [] and len(_lines(reports)) == 1


def test_a_failed_push_still_records_the_report_and_says_so(
    reports, monkeypatch, caplog
):
    def down(req):
        raise OSError("ntfy unreachable")

    monkeypatch.setattr(app_module, "_post", down)
    monkeypatch.setenv("PIT_NTFY_TOPIC", "pit-test-topic")
    sent = {"doc": "paper/2025_mj_p1", "seed": 412, "text": "hi"}
    with caplog.at_level("ERROR"):
        assert client.post("/report", json=sent).status_code == 204
    assert len(_lines(reports)) == 1
    assert "ntfy unreachable" in caplog.text


def test_reports_accumulate_rather_than_replace(reports):
    for i in (1, 2, 3):
        body = {"doc": "sheet/linear_balance", "seed": i, "text": f"report {i}"}
        assert client.post("/report", json=body).status_code == 204
    assert [r["text"] for r in _lines(reports)] == ["report 1", "report 2", "report 3"]


@pytest.mark.parametrize(
    "bad",
    [
        {"doc": "paper/nope", "seed": 1, "text": "x"},  # not a document we serve
        {"doc": "../../etc/passwd", "seed": 1, "text": "x"},
        {"doc": "classset/paper/nope", "seed": 1, "text": "x"},
        {"doc": "classset/../paper/2025_mj_p1", "seed": 1, "text": "x"},
        {"doc": "paper/2025_mj_p1", "seed": 0, "text": "x"},  # outside the id range
        {"doc": "paper/2025_mj_p1", "seed": MAX_SEED + 1, "text": "x"},
        {"doc": "paper/2025_mj_p1", "seed": 1, "text": ""},  # nothing said
        {"doc": "paper/2025_mj_p1", "seed": 1, "text": "x" * 501},  # an essay
    ],
)
def test_a_report_that_names_no_real_page_is_refused(reports, bad):
    assert client.post("/report", json=bad).status_code in (404, 422)
    assert not reports.exists()


@needs_deno
@pytest.mark.parametrize(
    "doc",
    [
        "sheet/linear_balance",
        "paper/2025_mj_p1",
        "classset/sheet/linear_balance",
        "classset/paper/2025_mj_p1",
    ],
)
def test_a_generated_page_carries_the_report_form(doc):
    page = client.get(f"/{doc}", params={"seed": 7})
    assert f'data-doc="{doc}" data-seed="7"' in page.text
    assert "/static/report.js" in page.text


@pytest.mark.parametrize(
    "doc", ["classset/sheet/linear_balance", "classset/paper/2025_mj_p1"]
)
def test_a_class_set_is_reported_against_as_itself(reports, doc):
    # its findings are about the set — four students too alike, a row that doesn't
    # vary — so the report names the class set, and its URL brings all four back
    body = {"doc": doc, "seed": 7, "question": "4.1", "text": "same for all four"}
    assert client.post("/report", json=body).status_code == 204
    assert _lines(reports)[0]["doc"] == doc


@needs_deno
@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/sheet/linear_balance?seed=7",
        "/paper/2025_mj_p1?seed=7",
        "/classset/paper/2025_mj_p1?seed=7",
    ],
)
def test_a_served_page_links_the_fonts_rather_than_carrying_them(path):
    # the fonts are most of a page's weight and the same on every page, so a reader
    # downloads them once rather than with every variant
    page = client.get(path).text
    assert KATEX_LINK in page
    assert "font/woff2;base64" not in page


@needs_deno
def test_the_linked_fonts_are_served_and_kept():
    href = re.search(r'href="([^"]+)"', KATEX_LINK)[1]
    css = client.get(href)
    assert css.status_code == 200
    assert css.headers["content-type"].startswith("text/css")
    assert "immutable" in css.headers["cache-control"]
    fonts = set(re.findall(r"url\((fonts/[^)]+\.woff2)\)", css.text))
    assert len(fonts) > 10
    for font in fonts:  # the stylesheet's own relative URLs, as a browser takes them
        got = client.get(href.rsplit("/", 1)[0] + "/" + font)
        assert got.status_code == 200, font
        assert got.headers["content-type"] == "font/woff2"
        assert "immutable" in got.headers["cache-control"]


@needs_deno
@pytest.mark.parametrize(
    "path",
    [
        "/static/katex/0.0.1/katex.css",  # a version other than the pinned one
        "/static/katex/{v}/fonts/nope.woff2",
        "/static/katex/{v}/fonts/..%2F..%2Fpackage.json",
        "/static/katex/{v}/katex.js",
    ],
)
def test_only_the_pinned_katex_stylesheet_and_fonts_are_served(path):
    version = re.search(r"/static/katex/([^/]+)/", KATEX_LINK)[1]
    assert client.get(path.format(v=version)).status_code == 404


@needs_deno
def test_a_rendered_document_still_carries_its_fonts():
    # printed and saved copies stand alone: only the site links the fonts
    spec = PAPERS["2025_mj_p1"]
    doc = render_paper_html(spec, build_paper(spec, seed=7), seed=7)
    assert inline_style() in doc and KATEX_LINK not in doc


@needs_deno
def test_the_report_form_is_the_site_not_the_document():
    # the renderers' own output is untouched, so printing and the PDF path can't
    # pick the form up
    make_sheet = importlib.import_module("content.generators.linear_balance").make_sheet
    assert "pit-report" not in build_html(make_sheet(seed=7))


# ── the front page ────────────────────────────────────────────────────────────


@needs_deno
def test_the_front_page_has_an_entry_per_paper_listing_its_generated_questions():
    page = client.get("/home").text
    for pid in PAPERS:
        entry = re.search(rf'data-pid="{pid}" data-qs="([^"]+)"', page)
        assert entry, pid
        generated = {
            question_of(rs.slot.number)
            for rs in build_paper(PAPERS[pid], seed=1)
            if rs.generated
        }
        assert set(entry[1].split(",")) == generated


@needs_deno
def test_a_front_page_question_carries_its_parts_and_memo():
    r = client.get("/home/paper/2025_mj_p1", params={"seed": 7, "q": "1"})
    assert r.status_code == 200
    for number in ("1.1.1", "1.2", "1.3"):
        assert f'<span class="num">{number}</span>' in r.text
    assert r.text.count('class="memo"') >= 7
    assert "$" not in r.text  # typeset on the box, not in the reader's browser


@needs_deno
def test_a_front_page_question_shows_its_diagram_once_above_the_parts():
    r = client.get("/home/paper/2025_mj_p1", params={"seed": 7, "q": "4"})
    assert r.text.count('class="stem"') == 1
    assert r.text.index("<svg") < r.text.index('<span class="num">4.1</span>')


@needs_deno
def test_a_front_page_tap_part_shows_its_sentence_options_and_whole_memo(monkeypatch):
    # 0625 P42's 7(a)(i): three gaps, four options each
    monkeypatch.setattr(app_module, "SITE_PAPERS", app_module._site_papers("1"))
    r = client.get("/home/paper/0625_2026_mj_p42", params={"seed": 3, "q": "7"})
    assert r.status_code == 200
    part = r.text[r.text.index(">7(a)(i)<") : r.text.index(">7(a)(ii)<")]
    question, memo = part.split('class="memo"')
    options = re.findall(r'class="tap-opt">([^<]*)<', question)
    answers = re.findall(r"<b>([^<]*)</b>", memo)
    assert question.count('class="tap-words"') == question.count("tap-gap") == 3
    assert len(answers) == 3 and set(answers) <= set(options)
    assert "<button" not in part and "<details" not in part


@needs_deno
def test_a_new_student_gets_new_numbers_on_the_front_page():
    ask = {"q": "1"}
    first = client.get("/home/paper/2025_mj_p1", params={**ask, "seed": 1}).text
    second = client.get("/home/paper/2025_mj_p1", params={**ask, "seed": 2}).text
    assert first != second


@pytest.mark.parametrize(
    "path,params,status",
    [
        ("/home/paper/2025_mj_p1", {"seed": 1, "q": "99"}, 404),
        ("/home/paper/no_such_paper", {"seed": 1, "q": "1"}, 404),
        ("/home/paper/2025_mj_p1", {"q": "1"}, 422),
        ("/home/paper/2025_mj_p1", {"seed": 10000, "q": "1"}, 422),
        ("/home/paper/2025_mj_p1", {"seed": 1, "q": "1", "beside": 0}, 422),
    ],
)
def test_a_front_page_question_that_isnt_there_is_refused(path, params, status):
    assert client.get(path, params=params).status_code == status


# ── the how-to page ───────────────────────────────────────────────────────────


def test_the_how_to_page_is_served_and_its_contents_links_land():
    page = client.get("/help")
    assert page.status_code == 200
    ids = set(re.findall(r'<section id="([^"]+)"', page.text))
    toc = page.text.partition('class="toc"')[2].partition("</nav>")[0]
    targets = re.findall(r'href="#([^"]+)"', toc)
    assert targets and set(targets) <= ids


def _words(text: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", "", text)).split())


@pytest.mark.parametrize(
    ("control", "where"),
    [
        ("Hand out to a class", "index.html"),
        ("Students", "index.html"),
        ("New class…", "index.html"),
        ("Memo at the end of each paper", "index.html"),
        ("Copy memo list, for later", "index.html"),
        ("Earlier hand-outs", "index.html"),
        ("Copy list", "index.html"),
        ("Versions", "index.html"),
        ("Class set", "index.html"),
        ("Edit class", "index.html"),
        ("Back up classes", "index.html"),
        ("Restore", "index.html"),
        ("New variant", "index.html"),
        ("Variant #", "index.html"),
        ("Print / PDF", "index.html"),
        ("Clear my marks", "static/selfmark.js"),
        ("Redo what I dropped marks on", "static/selfmark.js"),
        ("Something wrong here?", "static/report.js"),
    ],
)
def test_the_how_to_page_names_controls_the_site_has(control, where):
    # the guide tells people which button to press; a renamed button would leave
    # them looking for one that isn't there
    guide = _words(client.get("/help").text)
    assert control in guide
    source = (Path(app_module.__file__).parent / where).read_text()
    # a script's comparisons look like tags to _words, so it is searched as written
    assert control in (source if where.endswith(".js") else _words(source))


def test_the_tool_s_how_to_use_names_the_report_button_as_a_phone_shows_it():
    # on a phone the corner button draws a short label in place of its words; a
    # reader told only "Something wrong here?" would look for a button not there
    guide = _words((Path(app_module.__file__).parent / "index.html").read_text())
    item = guide.partition("Something wrong? Use")[2].partition("It records")[0]
    shown = re.search(
        r'\.pit-open::before \{ content: "([^"]+)"',
        (Path(app_module.__file__).parent / "static/report.css").read_text(),
    )
    assert shown and shown[1] == "Issues?"
    assert "Something wrong here?" in item and shown[1] in item


@needs_deno
def test_the_front_page_and_the_tool_link_the_how_to_page():
    for page in ("/", "/home"):
        assert 'href="/help"' in client.get(page).text


# ── the landing page on the bare domain ───────────────────────────────────────

site = TestClient(app_module.app, base_url="https://chunkingtools.com")


@needs_deno
def test_the_bare_domain_is_the_landing_page_and_links_into_the_tool():
    page = site.get("/")
    assert page.status_code == 200 and "What's new" in page.text
    # the one page meant to be found
    assert "x-robots-tag" not in page.headers
    assert page.headers["x-frame-options"] == "SAMEORIGIN"
    # every way into the tool names the tool's own address, where saved data lives
    assert "__TOOL__" not in page.text
    assert 'data-tool="https://beta.chunkingtools.com"' in page.text
    links = set(re.findall(r'<a [^>]*href="([^"]+)"', page.text))
    assert "https://beta.chunkingtools.com/" in links
    # but the brand, which leads to this page itself
    assert {a for a in links if a.startswith("/")} == {"/"}
    assert 'content="https://chunkingtools.com/"' in page.text  # og:url


@needs_deno
def test_the_front_pages_srs_preview_link_opens_the_teaser_on_either_host():
    # on the tool's host a relative link; on the bare domain the tool's address
    for front, want in (
        (client.get("/home").text, "/srs/simulated"),
        (site.get("/").text, "https://beta.chunkingtools.com/srs/simulated"),
    ):
        href = re.search(r'<a id="srs-preview" href="([^"]+)"', front)[1]
        assert href == want
        page = client.get(href.removeprefix("https://beta.chunkingtools.com"))
        assert page.status_code == 200 and "Preview" in page.text


@needs_deno
def test_the_landing_page_fetches_its_question_on_its_own_host():
    r = site.get("/home/paper/2025_mj_p1", params={"seed": 7, "q": "1"})
    assert r.status_code == 200 and '<span class="num">1.1.1</span>' in r.text
    assert site.get("/static/home.js").status_code == 200


@pytest.mark.parametrize(
    "path", ["/paper/2025_mj_p1?seed=7&memo=only", "/help", "/home", "/api/problems"]
)
def test_the_rest_of_the_bare_domain_goes_to_the_tool(path):
    r = site.get(path, follow_redirects=False)
    assert r.status_code == 302
    assert r.headers["location"] == f"https://beta.chunkingtools.com{path}"


def test_the_bare_domain_may_be_indexed_and_the_tool_may_not():
    assert site.get("/robots.txt").text == "User-agent: *\nAllow: /\n"
    assert "Disallow: /" in client.get("/robots.txt").text


@needs_deno
def test_the_landing_page_on_the_tools_host_links_relatively():
    page = client.get("/home").text
    assert 'data-tool=""' in page and 'href="/help"' in page and "__TOOL__" not in page


# ── HEAD, for uptime monitors and link checkers ───────────────────────────────


@pytest.mark.parametrize(
    "path",
    ["/healthz", "/paper/2025_mj_p1?seed=7", "/sheet/linear_balance?seed=7", "/help"],
)
def test_head_answers_like_get_without_the_body(path):
    get, head = client.get(path), client.head(path)
    assert head.status_code == get.status_code == 200
    assert head.content == b""
    assert head.headers["content-type"] == get.headers["content-type"]
    assert head.headers["x-robots-tag"] == "noindex, nofollow"  # the headers still run


def test_head_on_a_missing_page_is_still_a_404():
    assert client.head("/sheet/nope?seed=1").status_code == 404


def test_head_on_the_landing_host():
    assert site.head("/").status_code == 200
    sent = site.head("/paper/2025_mj_p1?seed=7", follow_redirects=False)
    assert sent.status_code == 302


# --- drafts, behind PIT_DRAFTS ---------------------------------------------


@pytest.fixture
def a_draft(monkeypatch):
    """A draft to test with when none is being filled in: a served spec under a
    sitting of its own, added to DRAFT_PAPERS for the one test."""
    from dataclasses import replace

    from worksheets.paper import DRAFT_PAPERS, PAPERS

    spec = replace(
        PAPERS["2023_nov_p2"],
        title="Mathematics P2 · November 2022 (draft)",
        source="2022 November P2 (partial)",
    )
    monkeypatch.setitem(DRAFT_PAPERS, "2022_nov_p2", spec)
    return "2022_nov_p2"


def test_drafts_stay_off_the_site_unless_the_flag_is_set(a_draft):
    from worksheets.paper import DRAFT_PAPERS, PAPERS

    assert app_module._site_papers("") == PAPERS
    assert app_module._site_papers("1") == {**PAPERS, **DRAFT_PAPERS}
    with pytest.raises(app_module.BadDraftsFlag):
        app_module._site_papers("yes")
    # the suite runs without the flag, so a draft is a 404 like any unknown paper
    assert app_module.SITE_PAPERS == PAPERS
    assert client.get(f"/paper/{a_draft}?seed=1").status_code == 404
    assert "Draft" not in _menu_html()


def test_with_the_flag_a_draft_is_served_and_labelled(monkeypatch, a_draft):
    from worksheets.paper import DRAFT_PAPERS

    monkeypatch.setattr(app_module, "SITE_PAPERS", app_module._site_papers("1"))
    _menu_html.cache_clear()
    try:
        menu = _menu_html()
        assert "November 2022 · </span>Paper 2" in menu and "Draft · " in menu
        assert client.get(f"/paper/{a_draft}?seed=1").status_code == 200
        assert set(DRAFT_PAPERS) <= set(app_module.SITE_PAPERS)
    finally:
        _menu_html.cache_clear()


def test_whats_new_is_whole_on_its_page_and_the_newest_days_elsewhere():
    # one list, demo/news.html, feeds all three: /news shows it all, the tool's header
    # fold-out the newest days, the landing page those days' bold words only
    def dates(page: str) -> list[str]:
        return re.findall(r'<li><time datetime="([^"]+)"', page)

    everything = client.get("/news").text
    tool = client.get("/").text
    landing = client.get("/home").text
    days = dates(everything)
    assert len(days) > NEWS_DAYS
    assert days == sorted(set(days), reverse=True)  # newest first, a day once
    assert dates(tool) == dates(landing) == days[:NEWS_DAYS]
    assert 'href="/news"' in tool and 'href="/news"' in landing
    # an entry's detail is on /news and in the tool, its bold words on all three
    detail = "saves your marks and times as a file"
    assert [detail in _words(p) for p in (everything, tool, landing)] == [
        True,
        True,
        False,
    ]
    assert all("Back up your marks" in p for p in (everything, tool, landing))
    # from the landing page's own host, the link goes to the tool's
    on_site = client.get("/", headers={"host": app_module.SITE_HOST}).text
    assert f'href="{app_module.PUBLIC_URL}/news"' in on_site


def test_every_entry_of_whats_new_has_its_bold_words():
    for day in _news_items():
        assert "<b>" in _news_in_brief(day)
    with pytest.raises(NewsFileError):
        _news_in_brief(
            '<li><time datetime="2027-01-01">x</time><ul><li><b>One.</b> a</li>'
            "<li>no bold words</li></ul></li>"
        )


# ── our own scripts and styles, addressed by their contents ───────────────────

STATIC_LINK = re.compile(r'(?:src|href)="(/static/[^"]+)"')


@needs_deno
@pytest.mark.parametrize(
    "path",
    [
        "/",
        "/help",
        "/home",
        "/paper/2025_mj_p1?seed=7",
        "/sheet/linear_balance?seed=7",
        "/classset/sheet/linear_balance?seed=7",
    ],
)
def test_every_link_to_our_own_files_names_their_contents(path):
    # a browser holding last week's selfmark.js must not run it against this
    # week's page: the address changes with the file
    from pathlib import Path

    static = Path(app_module.__file__).parent / "static"
    links = [
        u for u in STATIC_LINK.findall(client.get(path).text) if "/katex/" not in u
    ]
    assert links, f"{path} links none of our files"
    for url in links:
        name, _, version = url.removeprefix("/static/").partition("?v=")
        digest = hashlib.sha256((static / name).read_bytes()).hexdigest()
        assert version and digest.startswith(version), url
        assert client.get(url).status_code == 200


def test_a_changed_file_gets_a_new_address(tmp_path, monkeypatch):
    monkeypatch.setattr(assets, "STATIC", tmp_path)
    f = tmp_path / "x.js"
    f.write_text("one")
    first = assets.static("x.js")
    f.write_text("two")
    os.utime(f, ns=(f.stat().st_atime_ns, f.stat().st_mtime_ns + 1_000_000))
    assert assets.static("x.js") != first
    with pytest.raises(assets.StaticAssetNotFound):
        assets.static("missing.js")
