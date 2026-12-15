"""The paper page's notebook tabs, driven in a browser: the Memo tab opens at the
question being worked, a memo line's number goes back to its part, and a link to a
memo line (#m4.3) opens the memo there; a question shows its own memo lines under
it. Numbers only: the page is a generated paper.
"""

from __future__ import annotations

import pytest

from content.renderers.katex_static import _deno_bin
from worksheets.generate import _chrome_slot
from worksheets.paper import (
    DRAFT_PAPERS,
    PAPERS,
    build_paper,
    question_of,
    render_paper_html,
)

playwright = pytest.importorskip("playwright.sync_api")


def _have_deno() -> bool:
    try:
        _deno_bin()
    except RuntimeError:
        return False
    return True


pytestmark = pytest.mark.skipif(not _have_deno(), reason="needs Deno (KaTeX)")

# the distance from the viewport's top to an element's, and the active tab
WHERE = """sel => {
  const el = document.querySelector(sel);
  return {
    top: el.getBoundingClientRect().top,
    nav: document.querySelector('.qnav').offsetHeight,
    tab: document.querySelector('.qnav a.active').dataset.target,
  };
}"""


@pytest.fixture(scope="module")
def page_file(tmp_path_factory):
    spec = PAPERS["2026_mj_p1"]
    path = tmp_path_factory.mktemp("tabs") / "paper.html"
    path.write_text(render_paper_html(spec, build_paper(spec, seed=7), seed=7))
    return path.as_uri()


@pytest.fixture(scope="module")
def cambridge_file(tmp_path_factory):
    # lettered parts with no dots in their numbers: 5(a), 14(a)(ii)
    spec = DRAFT_PAPERS["0580_2025_specimen_p4"]
    path = tmp_path_factory.mktemp("tabs") / "c0580.html"
    path.write_text(render_paper_html(spec, build_paper(spec, seed=7), seed=7))
    return path.as_uri()


@pytest.fixture(scope="module")
def browser():
    with _chrome_slot(), playwright.sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def _under_the_tabs(where) -> bool:
    # scrolled so the element sits just below the sticky tab bar
    return where["nav"] <= where["top"] <= where["nav"] + 16


def test_the_memo_tab_opens_at_the_question_being_worked(browser, page_file):
    page = browser.new_page(viewport={"width": 1100, "height": 800})
    page.goto(page_file)
    page.click('.qnav a[data-target="q6"]')
    page.click('.qnav a[data-target="memo"]')
    # 6.1 is question 6's first line: the memo opens there, not at its heading
    where = page.evaluate(WHERE, '[id="m6.1"]')
    assert where["tab"] == "memo" and _under_the_tabs(where)
    page.close()


def test_a_memo_number_goes_back_to_its_part(browser, page_file):
    page = browser.new_page(viewport={"width": 1100, "height": 800})
    page.goto(page_file + "#memo")
    page.click('[id="m4.3"] .memo-num')
    # the part's own slot, scrolled to under the tab bar of question 4's tab
    num = page.locator("#q4 .slot-num", has_text="4.3")
    num.evaluate("el => el.parentNode.setAttribute('data-probe', '')")
    where = page.evaluate(WHERE, "[data-probe]")
    assert where["tab"] == "q4" and _under_the_tabs(where)
    page.close()


def test_a_link_to_a_memo_line_opens_the_memo_there(browser, page_file):
    page = browser.new_page(viewport={"width": 1100, "height": 800})
    # a lettered part, whose id has brackets in it
    page.goto(page_file + "#m6.2.2(b)")
    where = page.evaluate(WHERE, '[id="m6.2.2(b)"]')
    assert where["tab"] == "memo" and _under_the_tabs(where)
    page.close()


ROWS = """sel => [...document.querySelectorAll(sel + ' .memo-row')]
  .map(r => r.querySelector('.memo-num').textContent.trim())"""


def test_a_question_shows_its_own_memo_and_the_memo_tab_stays_whole(browser, page_file):
    page = browser.new_page(viewport={"width": 1100, "height": 800})
    page.goto(page_file)
    whole = page.evaluate(ROWS, "#memo")
    page.click('.qnav a[data-target="q4"]')
    toggle = page.locator("#q4 .q-memo-toggle")
    # closed until asked for: a student working the question sees no answers
    assert toggle.inner_text() == "Show the memo for Q4"
    assert page.locator("#q4 .q-memo").is_hidden()
    toggle.click()
    assert page.evaluate(ROWS, "#q4") == [n for n in whole if question_of(n) == "4"]
    # the Memo tab has every line again, in order, and Q4 still has it open after
    page.click('.qnav a[data-target="memo"]')
    assert page.evaluate(ROWS, "#memo") == whole
    page.click('.qnav a[data-target="q4"]')
    assert page.locator("#q4 .q-memo").is_visible()
    assert toggle.inner_text() == "Hide the memo for Q4"
    toggle.click()
    assert page.evaluate(ROWS, "#memo") == whole
    page.close()


def test_a_screen_reader_hears_which_tab_is_showing(browser, page_file):
    page = browser.new_page(viewport={"width": 1100, "height": 800})
    page.goto(page_file)
    current = (
        "() => [...document.querySelectorAll('.qnav a[aria-current]')]"
        ".map(a => a.dataset.target)"
    )
    assert page.evaluate(current) == ["q1"]
    page.click('.qnav a[data-target="q4"]')
    assert page.evaluate(current) == ["q4"]
    # found by its name, then held by place: its name turns to "Hide ..." when open
    assert page.get_by_role("button", name="Show the memo for Q4").count() == 1
    toggle = page.locator("#q4 .q-memo-toggle")
    assert toggle.get_attribute("aria-expanded") == "false"
    toggle.click()
    box = page.locator("#" + toggle.get_attribute("aria-controls"))
    assert box.is_visible() and toggle.get_attribute("aria-expanded") == "true"
    page.close()


@pytest.mark.parametrize("tab", ["q4", "memo"])
def test_a_link_to_a_tab_opens_it_at_the_top(browser, page_file, tab):
    page = browser.new_page(viewport={"width": 1100, "height": 800})
    page.goto(page_file + "#" + tab)
    page.wait_for_load_state("load")
    page.wait_for_timeout(100)
    # the masthead in view, not the browser's own jump to the section
    assert page.evaluate("scrollY") == 0
    assert page.evaluate(WHERE, ".qsection.active")["tab"] == tab
    page.close()


def test_a_cambridge_question_shows_its_own_lettered_memo_lines(
    browser, cambridge_file
):
    page = browser.new_page(viewport={"width": 1100, "height": 800})
    page.goto(cambridge_file)
    whole = page.evaluate(ROWS, "#memo")
    page.click('.qnav a[data-target="q14"]')
    page.locator("#q14 .q-memo-toggle").click()
    assert page.evaluate(ROWS, "#q14") == [n for n in whole if question_of(n) == "14"]
    assert len(page.evaluate(ROWS, "#q14")) > 1
    page.close()


def test_a_cambridge_memo_number_goes_back_to_its_part(browser, cambridge_file):
    page = browser.new_page(viewport={"width": 1100, "height": 800})
    page.goto(cambridge_file + "#memo")
    page.click('[id="m14(a)(ii)"] .memo-num')
    num = page.locator("#q14 .slot-num", has_text="14(a)(ii)")
    num.evaluate("el => el.parentNode.setAttribute('data-probe', '')")
    where = page.evaluate(WHERE, "[data-probe]")
    assert where["tab"] == "q14" and _under_the_tabs(where)
    page.close()


def test_a_cambridge_memo_tab_opens_at_the_lettered_question(browser, cambridge_file):
    page = browser.new_page(viewport={"width": 1100, "height": 800})
    page.goto(cambridge_file)
    page.click('.qnav a[data-target="q14"]')
    page.click('.qnav a[data-target="memo"]')
    # 14(a)(i) is question 14's first line
    where = page.evaluate(WHERE, '[id="m14(a)(i)"]')
    assert where["tab"] == "memo" and _under_the_tabs(where)
    page.close()
