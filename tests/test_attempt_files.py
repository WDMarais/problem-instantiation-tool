"""An attempt as a file (demo/static/attempts.js): downloaded from the paper's page, and
added to the report (/me/report) on another device, where it reads as it did on the
first. What is refused, by name, and that a refused file leaves nothing behind. In a
browser, on a generated paper, with made-up marks. Requests go to the app in-process.
"""

from __future__ import annotations

import json

import pytest

from tests.test_attempt_storage import (  # noqa: F401
    DOC,
    ORIGIN,
    PAPER,
    _attempt,
    _button,
    _key,
    _mark,
    _pressed,
    _row,
    _serve,
    _stored,
    browser,
    page,
    pytestmark,
)

REPORT = f"{ORIGIN}/me/report"
TIMED = {
    "started": "2026-12-30T08:00:00.000Z",
    # past midnight at the reader's own clock (UTC+2), so their 31 December
    "finished": "2026-12-30T22:30:00.000Z",
    "took": 7_957_000,
    "spent": {"q1": 1_080_000, "q2": 1_272_000},
}


ASKED = "#my-report .mr-asked"


def _pick(page, text, name="mine.json"):  # noqa: F811
    """Picks a file to add, and waits for the page to ask its day or settle it."""
    page.set_input_files(
        "#my-report input[type=file]",
        {"name": name, "mimeType": "application/json", "buffer": text.encode()},
    )
    said = page.locator("#my-report [role=status]")
    page.wait_for_function(
        "() => document.querySelector('#my-report .mr-asked') || /^Added|was not added/"
        ".test(document.querySelector('#my-report [role=status]').textContent)"
    )
    return said


def _add(page, text, name="mine.json") -> str:  # noqa: F811
    """Adds a file to the report, as sat today if it asks; what the page says of it."""
    said = _pick(page, text, name)
    if page.locator(ASKED).count():
        page.click(f"{ASKED} >> text=Add")
        said.filter(has_text="dded").wait_for()
    return said.inner_text()


def test_an_attempt_goes_to_a_file_and_back_on_another_device(page, browser):  # noqa: F811
    page.click(".pt-start")
    page.clock.run_for(60_000)
    _mark(page, "1.1.5", 3)
    _mark(page, "2.1.1", 2)
    _button(page, "Pause")
    with page.expect_download() as got:
        page.click("text=Download this attempt")
    assert got.value.suggested_filename == "attempt-2024_nov_p1-0026-1.json"
    text = got.value.path().read_text(encoding="utf-8")
    here = _stored(page, "localStorage")
    sent = json.loads(text)
    assert sent == here[_key(1)], "the file is the record"
    assert sent["spent"] == {"q1": 60_001}, "with the clock's times so far"

    context = browser.new_context(timezone_id="Africa/Johannesburg")
    context.route(f"{ORIGIN}/**", _serve)
    other = context.new_page()
    other.clock.install(time=1_798_700_000)
    other.goto(REPORT)
    assert _add(other, text) == (
        "Added: 2024 November P1, paper #0026, attempt 1, with 2 lines marked."
    )
    assert _stored(other, "localStorage") == here, "as if marked there"
    assert "2 questions marked" in other.locator("#my-report").inner_text()
    assert _add(other, text).endswith("it is here already, as attempt 1.")
    assert _stored(other, "localStorage") == here
    other.goto(ORIGIN + PAPER)
    assert _pressed(other) == 2
    context.close()


def test_a_tutor_s_marking_is_added_beside_the_student_s_own(page):  # noqa: F811
    _mark(page, "1.1.5", 4)
    page.goto(REPORT)
    theirs = _attempt(marked_by="tutor", lines={"1.1.5": 3}, **TIMED)
    assert ", attempt 2, with 1 line marked." in _add(page, json.dumps(theirs))
    stored = _stored(page, "localStorage")
    assert stored[_key(1)] == _attempt(1, lines={"1.1.5": 4})
    assert stored[_key(2)] == {**theirs, "attempt": 2}
    surd = ("1.1.5", "part:surd_equation")
    assert stored["pit.results"]["results"] == [
        _row(*surd, 4, 4),
        # on the reader's day it was finished
        {**_row(*surd, 3, 4, seed="26:2"), "date": "2026-12-31"},
    ]
    said = page.locator("#my-report").inner_text()
    assert "1 self-marked against the memo, 1 tutor-marked." in said
    assert "Auto-marked:" not in said, "nothing here was"
    assert "question 1.1.5, paper #0026, attempt 2" in said
    page.click("text=Copy as text")
    text = page.locator("textarea").input_value()
    assert "3/4 (tutor-marked; 2024 November P1, question 1.1.5" in text
    # a mark the student then changes makes it their own marking
    page.goto(ORIGIN + PAPER)
    page.evaluate("sessionStorage.clear()")
    page.reload()
    _mark(page, "2.1.1", 2)
    assert _stored(page, "localStorage")[_key(2)]["marked_by"] == "self"


def test_an_attempt_with_no_times_asks_for_its_day(page):  # noqa: F811
    page.goto(REPORT)
    before = _stored(page, "localStorage")
    text = json.dumps(_attempt(marked_by="ai", lines={"1.1.5": 3}))
    said = _pick(page, text)
    assert "When was this paper sat?" in page.locator(ASKED).inner_text()
    day = page.locator(f"{ASKED} input")
    today = page.evaluate("pitResults.today()")
    assert day.input_value() == today == day.get_attribute("max")
    page.click(f"{ASKED} >> text=Cancel")
    said.filter(has_text="was not added").wait_for()
    assert said.inner_text() == "mine.json was not added: no date was given."
    assert page.locator(ASKED).count() == 0
    assert _stored(page, "localStorage") == before, "nothing is kept"

    _pick(page, text)
    for refused in ("", "2099-01-01"):
        day.fill(refused)
        page.click(f"{ASKED} >> text=Add")
        assert page.locator(ASKED).count() == 1, "it still asks"
        assert _stored(page, "localStorage") == before
    day.fill("2026-12-01")
    page.click(f"{ASKED} >> text=Add")
    said.filter(has_text="Added: ").wait_for()
    stored = _stored(page, "localStorage")
    assert [r["date"] for r in stored["pit.results"]["results"]] == ["2026-12-01"]
    assert stored[_key(1)]["started"] is None, "a day is not a time on the clock"
    assert "1 question marked, 1 Dec 2026: " in page.locator("#my-report").inner_text()


def test_a_cleared_report_takes_its_attempt_back(page):  # noqa: F811
    """Clearing the report leaves the attempt stored, so its file fills the report again
    rather than being refused as here already."""
    page.goto(REPORT)
    text = json.dumps(_attempt(marked_by="ai", lines={"1.1.5": 3, "2.1.1": 2}))
    _add(page, text)
    first = _stored(page, "localStorage")
    page.click("text=Clear these results")
    assert "Nothing to report yet" in page.locator("#my-report").inner_text()

    said = _pick(page, text)
    page.fill(f"{ASKED} input", "2026-12-01")
    page.click(f"{ASKED} >> text=Add")
    said.filter(has_text="Added: ").wait_for()
    assert said.inner_text().endswith("attempt 1, with 2 lines marked.")
    stored = _stored(page, "localStorage")
    assert stored.keys() == first.keys(), "no second attempt"
    assert stored[_key(1)] == first[_key(1)]
    assert stored["pit.results"]["results"] == [
        {**r, "date": "2026-12-01"} for r in first["pit.results"]["results"]
    ]
    assert "2 questions marked, 1 Dec 2026: " in page.locator("#my-report").inner_text()
    assert _add(page, text).endswith("it is here already, as attempt 1.")
    assert _stored(page, "localStorage") == stored


def test_an_attempt_with_times_or_a_fault_is_not_asked_its_day(page):  # noqa: F811
    page.goto(REPORT)
    _pick(page, json.dumps(_attempt(lines={"1.9": 1})))
    assert page.locator(ASKED).count() == 0, "refused before it is asked"
    said = _pick(page, json.dumps(_attempt(lines={"1.1.5": 3}, **TIMED)))
    said.filter(has_text="Added: ").wait_for()
    assert page.locator(ASKED).count() == 0


@pytest.mark.parametrize(
    "marker, kept, label",
    [
        ("ai", "ai", "AI-marked"),
        ("ai_checked", "ai_checked", "AI-marked, checked by a person"),
        ("hub", "ai", "AI-marked"),  # what the first files said
    ],
)
def test_an_ai_s_marking_says_so_and_whether_a_person_checked_it(
    page,  # noqa: F811
    marker,
    kept,
    label,
):
    page.goto(REPORT)
    _add(page, json.dumps(_attempt(marked_by=marker, lines={"1.1.5": 3})))
    assert _stored(page, "localStorage")[_key(1)]["marked_by"] == kept
    told = "Auto-marked: checked by fixed rules, with no AI. AI-marked: an AI read "
    said = page.locator("#my-report").inner_text()
    assert f": 1 {label}." in said and told in said
    page.click("text=Copy as text")
    text = page.locator("textarea").input_value()
    assert f"3/4 ({label}; 2024" in text and f"- {told}" in text


def test_a_kept_attempt_that_says_hub_still_reads(page):  # noqa: F811
    page.goto(REPORT)
    _add(page, json.dumps(_attempt(marked_by="ai", lines={"1.1.5": 3})))
    page.evaluate(
        "k => localStorage.setItem(k, localStorage.getItem(k)"
        """.replace('"marked_by":"ai"', '"marked_by":"hub"'))""",
        _key(1),
    )
    assert _stored(page, "localStorage")[_key(1)]["marked_by"] == "hub"
    page.reload()
    assert ": 1 AI-marked." in page.locator("#my-report").inner_text()


@pytest.mark.parametrize(
    "change, why",
    [
        ({"lines": {"1.1.5": 3, "1.9": 1}}, "its paper has no line: 1.9"),
        ({"lines": {"1.1.5": 5}}, "more marks than the line carries: 1.1.5 (5 of 4)"),
        ({"parts": "2.1.1", "lines": {"1.1.5": 3}}, "its paper has no line: 1.1.5"),
        ({**TIMED, "spent": {"q40": 5}}, "its paper has no question: q40"),
        ({"doc": "paper/1999_nov_p1"}, "this site has no paper/1999_nov_p1 number 26"),
        ({"parts": "99.1"}, f"this site has no {DOC} number 26 with parts 99.1"),
        ({"doc": "../me"}, "doc is not a paper"),
        ({"v": 2}, "its version is 2, not 1"),
        ({"seed": 0}, "seed is not 1 to 9999"),
        ({"lines": {"1.1.5": -1}}, "the mark for 1.1.5 is not one"),
        ({"marked_by": "me"}, "marked_by is not self, tutor, ai, ai_checked"),
        ({"name": "someone"}, "it has fields an attempt doesn't: name"),
        ({"finished": TIMED["finished"]}, "it is finished but never started"),
        ({"started": "2099-01-01T00:00:00.000Z"}, "started is in the future"),
        ({"confidence": {"1.1.5": "sure"}}, "confidence is not used yet"),
    ],
)
def test_a_file_that_does_not_fit_is_refused_by_name(page, change, why):  # noqa: F811
    page.goto(REPORT)
    said = _add(page, json.dumps({**_attempt(), **change}))
    assert said == f"mine.json was not added: {why}."
    assert _stored(page, "localStorage") == {}


def test_a_file_that_is_not_an_attempt_is_refused(page):  # noqa: F811
    page.goto(REPORT)
    assert _add(page, "hello") == "mine.json was not added: it is not JSON."
    assert _add(page, "[]") == "mine.json was not added: it is not an attempt record."
    assert _stored(page, "localStorage") == {}
    name = "a<img src=x>.json"  # shown as written, never as markup
    assert _add(page, "", name).startswith(name)
