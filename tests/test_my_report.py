"""The report on a student's own results (/me/report), in a browser on made-up records:
what it calls right, missed and not sure yet; what it says to do next; that a script in
the page's data can't run; the text export; that nothing goes to the server; and that a
full report prints on one A4 page. Requests go to the app in-process.
"""

from __future__ import annotations

import json
import re

import pytest
from fastapi.testclient import TestClient

import demo.app as app_module
from demo.my_report import names_block, report_names
from worksheets.generate import _chrome_slot
from worksheets.paper import PAPERS

playwright = pytest.importorskip("playwright.sync_api")

client = TestClient(app_module.app)
ORIGIN = "http://pit.test"
REPORT = "/me/report"


def rec(skill, result, date, number, how="self", seed=26, paper="2024_nov_p1", **more):
    return {
        "skill": skill,
        "result": result,
        "date": date,
        "how": how,
        "from": f"paper/{paper}/{seed}/{number}",
        **more,
    }


SURD, INEQ = "part:surd_equation", "part:quadratic_inequality"
FORMULA, SUM = "part:quadratic_formula", "part:arithmetic_series/sum"
RECORDS = [
    # missed, then right: one of the two was a slip or luck
    rec(INEQ, "missed", "2026-12-01", "1.1.3", marks=[1, 4]),
    rec(INEQ, "passed", "2026-12-20", "1.1.3", seed=9, marks=[4, 4]),
    # wrong long ago, right the last two times
    rec(FORMULA, "missed", "2026-12-02", "1.1.2", marks=[0, 4]),
    rec(FORMULA, "passed", "2026-12-03", "1.1.2", seed=3, marks=[4, 4]),
    rec(FORMULA, "passed", "2026-12-04", "1.1.2", seed=4, how="checked"),
    rec(SURD, "missed", "2026-12-28", "1.1.5", marks=[3, 4]),
    rec(SUM, "passed", "2026-12-28", "2.1.1", marks=[3, 3]),
]


def test_the_data_block_cannot_end_its_own_element(monkeypatch):
    block = names_block(PAPERS)
    assert block.count("<") == 2, "only the element's own tags"
    data = json.loads(block.partition(">")[2].rpartition("</script>")[0])
    want = json.loads(json.dumps(report_names(PAPERS)))
    assert data == want
    assert data["papers"]["2024_nov_p1"] == "2024 November P1"
    # an NSC student isn't told that physics or 0580's number topic is missing
    assert "Sequences and series" in data["expected"]
    assert not {"Physics", "Number"} & set(data["expected"])


@pytest.fixture(scope="module")
def browser():
    with _chrome_slot(), playwright.sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def open_report(browser):
    """Opens the report on these records; ``page.asked`` is every request it made."""
    context = browser.new_context(viewport={"width": 1366, "height": 768})
    asked = []

    def serve(route):
        asked.append((route.request.method, route.request.url.removeprefix(ORIGIN)))
        got = client.get(asked[-1][1])
        route.fulfill(
            status=got.status_code, body=got.content, headers=dict(got.headers)
        )

    context.route(f"{ORIGIN}/**", serve)

    def go(records):
        page = context.new_page()
        page.errors = []
        page.on("pageerror", lambda e: page.errors.append(str(e)))
        page.on(
            "console",
            lambda m: page.errors.append(m.text) if m.type == "error" else None,
        )
        kept = json.dumps(json.dumps({"v": 1, "results": records}))
        page.add_init_script(
            "if (!localStorage.getItem('pit.results'))"
            f" localStorage.setItem('pit.results', {kept});"
        )
        page.goto(ORIGIN + REPORT)
        page.asked = asked
        return page

    yield go
    context.close()


def _under(page, heading):
    """The names listed under a heading."""
    return page.evaluate(
        "h => { const at = [...document.querySelectorAll('#my-report h2')]"
        ".find(e => e.textContent === h); if (!at) return null; let e = at;"
        " while (e && e.tagName !== 'UL') e = e.nextElementSibling;"
        " return [...e.querySelectorAll('.mr-name')].map(n => n.textContent); }",
        heading,
    )


def _name(skill):
    return report_names(PAPERS)["skills"][skill.split("/")[0]][0]


def test_the_last_two_results_decide(open_report):
    page = open_report(RECORDS)
    assert _under(page, "Work on these next") == [_name(SURD)]
    assert _under(page, "Not sure yet") == [_name(INEQ)]
    assert _under(page, "Right") == [_name(SUM), _name(FORMULA)]
    assert page.errors == []


def test_the_order_within_a_day_is_the_order_done(open_report):
    twice = [
        rec(SURD, "passed", "2026-12-28", "1.1.5", seed=1),
        rec(SURD, "missed", "2026-12-28", "1.1.5", seed=2),
        rec(SURD, "missed", "2026-12-28", "1.1.5", seed=3),
    ]
    assert _under(open_report(twice), "Work on these next") == [_name(SURD)]


def test_a_missed_question_can_be_tried_again_with_new_numbers(open_report):
    page = open_report(RECORDS)
    href = page.locator(".mr-again").first.get_attribute("href")
    m = re.fullmatch(r"(/paper/2024_nov_p1)\?seed=(\d+)&parts=1\.1\.5", href)
    assert m and 1 <= int(m[2]) <= 9999


def test_the_topic_table_counts_and_says_what_is_missing(open_report):
    page = open_report(RECORDS)
    rows = [r.split("\t") for r in page.locator(".mr-topics").inner_text().split("\n")]
    assert ["Algebra", "1", "1", "1", "28 Dec 2026"] in rows
    assert ["Sequences and series", "1", "0", "0", "28 Dec 2026"] in rows
    said = page.locator("#my-report").inner_text()
    assert "Nothing marked yet in: Functions and graphs, " in said
    assert (
        "7 questions marked, 1 Dec 2026 to 28 Dec 2026: 6 marked by the student" in said
    )


def test_with_nothing_missed_there_is_still_something_to_do(open_report):
    page = open_report([rec(SURD, "passed", "2026-12-28", "1.1.5")])
    said = page.locator("#my-report").inner_text()
    assert "What to do next" in said and "Sequences and series" in said


def test_with_no_results_it_says_how_to_get_some(open_report):
    page = open_report([])
    said = page.locator("#my-report").inner_text()
    assert "Nothing to report yet" in said
    # someone opening it on another device is told where the results are
    assert "stay in the browser they were marked in" in said
    # or how to bring them here, with the button that takes the file on the page
    assert "Download this attempt" in said and "add the file below" in said
    assert page.locator("text=Add an attempt from a file").is_visible()
    assert page.errors == []


def test_no_result_promises_a_pass(open_report):
    page = open_report(RECORDS)
    page.click("text=Copy as text")
    text = page.locator("textarea").input_value()
    for said in (page.locator("#my-report").inner_text(), text):
        assert "doesn't predict an exam mark" in said
        assert not re.search(r"you('d| would| will) pass|%", said)


def test_the_text_has_every_result_and_how_to_read_it(open_report):
    page = open_report(RECORDS)
    page.click("text=Copy as text")
    text = page.locator("textarea").input_value()
    assert (
        "2026-12-01 1/4 (marked by the student; 2024 November P1, question 1.1.3"
        in (text)
    )
    assert "2026-12-04 passed (marked by the site" in text
    assert len(re.findall(r"\(marked by the (?:student|site)", text)) == len(RECORDS)
    assert "## Missed (1)" in text and "## Right (2)" in text
    with page.expect_download() as got:
        page.click("text=Download as text")
    assert got.value.suggested_filename.startswith("maths-report-")
    assert got.value.path().read_text(encoding="utf-8") == text


def test_nothing_is_sent(open_report):
    page = open_report(RECORDS)
    page.click("text=Copy as text")
    page.wait_for_timeout(200)
    assert {method for method, _ in page.asked} == {"GET"}
    for _, path in page.asked:
        assert path == REPORT or path.startswith("/static/"), path


def test_clearing_asks_first_and_empties_the_report(open_report):
    page = open_report(RECORDS)
    page.once("dialog", lambda d: d.dismiss())
    page.click("text=Clear these results")
    assert len(page.evaluate("pitResults.all()")) == len(RECORDS)
    page.once("dialog", lambda d: d.accept())
    page.click("text=Clear these results")
    assert page.evaluate("pitResults.all()") == []
    assert "Nothing to report yet" in page.locator("#my-report").inner_text()


def test_a_skill_with_no_name_is_shown_not_dropped(open_report):
    page = open_report([rec("node:gone.move", "missed", "2026-12-28", "1")])
    assert _under(page, "Work on these next") == ["node:gone.move"]
    assert page.locator(".mr-topics tbody th").inner_text() == "Other"


def test_a_full_report_prints_on_one_page(open_report):
    parts = [k for k in report_names(PAPERS)["skills"] if k.startswith("part:")]
    many = []
    for i, skill in enumerate(parts):
        n, day = f"{i % 12 + 1}.1", f"2026-12-{i % 28 + 1:02}"
        many.append(rec(skill, "missed" if i % 3 else "passed", day, n))
        if i % 5 == 0:
            many.append(rec(skill, "passed", day, n, seed=2))
    page = open_report(many)
    pdf = page.pdf(prefer_css_page_size=True)
    assert len(re.findall(rb"/Type\s*/Page\b", pdf)) == 1
