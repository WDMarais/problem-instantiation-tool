"""The results record (demo/static/results.js) and the first page that writes it:
marking a paper against its memo. In a browser, on generated pages: a mark becomes one
record, marked again it replaces it, un-marked it goes; what is refused; what sync is
told. And the ids: every marked line of every served paper names a skill the report has
a name and a topic for. Requests go to the app in-process.
"""

from __future__ import annotations

import html
import json
import re

import pytest
from fastapi.testclient import TestClient

import demo.app as app_module
from content.renderers.katex_static import _deno_bin
from demo.assets import STATIC
from placement.skill_names import (
    TOPICS,
    UnnamedTopicError,
    names,
    paper_skills,
    topic_of,
)
from worksheets.generate import PROBLEMS, _chrome_slot
from worksheets.paper import DRAFT_PAPERS, PAPERS, build_paper

playwright = pytest.importorskip("playwright.sync_api")


def _have_deno() -> bool:
    try:
        _deno_bin()
    except RuntimeError:
        return False
    return True


needs_deno = pytest.mark.skipif(not _have_deno(), reason="needs Deno (KaTeX)")

ALL_PAPERS = {**PAPERS, **DRAFT_PAPERS}
client = TestClient(app_module.app)
ORIGIN = "http://pit.test"
PAPER = "/paper/2024_nov_p1?seed=26"
# the characters and length the accounts side stores (board: parallel-run-11.md)
ID = re.compile(r"[A-Za-z0-9_.:/()-]{1,120}")
GOOD = {
    "skill": "part:surd_equation",
    "result": "missed",
    "date": "2026-12-29",
    "how": "self",
    "from": "paper/2024_nov_p1/26/1.1.5",
    "marks": [3, 4],
}


@pytest.mark.parametrize("pid", sorted(ALL_PAPERS))
def test_every_marked_line_names_a_skill_the_report_can_name(pid):
    rendered = build_paper(ALL_PAPERS[pid], seed=7)
    skills = paper_skills(rendered)
    known = names(ALL_PAPERS)
    lines = [
        rs.slot for rs in rendered if not rs.is_stem and rs.slot.problem_id is not None
    ]
    assert list(skills) == [s.number for s in lines]
    # two lines of one paper are never one skill at one number, and two parts of a
    # compound are told apart
    assert len({(n, s) for n, s in skills.items()}) == len(skills)
    for number, skill in skills.items():
        assert ID.fullmatch(skill), skill
        assert ID.fullmatch(f"paper/{pid}/9999/{number}")
        name, topic = known["/".join(skill.split("/")[:1])]
        assert name and topic in TOPICS.values()


def test_every_problem_in_the_library_has_a_topic():
    assert {topic_of(pid) for pid in PROBLEMS} <= set(TOPICS.values())


def test_a_template_module_with_no_topic_is_an_error(monkeypatch):
    monkeypatch.delitem(TOPICS, "algebra")
    with pytest.raises(UnnamedTopicError):
        topic_of("surd_equation")


@needs_deno
def test_the_page_says_what_each_memo_line_tests():
    page = client.get(PAPER).text
    got = re.search(r'class="pit-selfmark"[^>]*data-skills="([^"]*)"', page)[1]
    want = paper_skills(build_paper(PAPERS["2024_nov_p1"], seed=26))
    assert json.loads(html.unescape(got)) == want
    assert want["1.1.5"] == "part:surd_equation"
    assert want["2.1.1"] == "part:arithmetic_series/sum"
    # ahead of the script that uses it
    assert page.index("/static/results.js") < page.index("/static/selfmark.js")


def _serve(route):
    path = route.request.url.removeprefix(ORIGIN)
    if path == "/bare":
        route.fulfill(
            body='<!DOCTYPE html><title>t</title><script src="/r.js"></script>',
            headers={"content-type": "text/html"},
        )
        return
    if path == "/r.js":
        route.fulfill(
            body=(STATIC / "results.js").read_bytes(),
            headers={"content-type": "text/javascript"},
        )
        return
    got = client.get(path)
    route.fulfill(
        status=got.status_code,
        body=got.content,
        headers={"content-type": got.headers.get("content-type", "text/plain")},
    )


@pytest.fixture(scope="module")
def browser():
    with _chrome_slot(), playwright.sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def page(browser):
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    context.route(f"{ORIGIN}/**", _serve)
    page = context.new_page()
    page.goto(f"{ORIGIN}/bare")
    page.evaluate(
        "() => { window.heard = [];"
        " document.addEventListener('pit:results', e => heard.push(e.detail)); }"
    )
    yield page
    context.close()


def _all(page):
    return page.evaluate("pitResults.all()")


def test_a_record_is_kept_replaced_and_removed(page):
    page.evaluate("r => pitResults.put([r])", GOOD)
    assert _all(page) == [GOOD]
    page.reload()
    assert _all(page) == [GOOD], "kept in this browser"
    other = {**GOOD, "from": "paper/2024_nov_p1/26/1.1.4", "skill": "part:x/y"}
    del other["marks"]
    page.evaluate("r => pitResults.put([r])", other)
    again = {**GOOD, "result": "passed", "marks": [4, 4], "date": "2026-12-30"}
    page.evaluate("r => pitResults.put([r])", again)
    assert _all(page) == [other, again], "one record a line, the newest last"
    page.evaluate("r => pitResults.remove(r.from, r.skill)", GOOD)
    assert _all(page) == [other]
    page.evaluate("pitResults.clear()")
    assert _all(page) == []


def test_what_sync_is_told(page):
    ref = {"from": GOOD["from"], "skill": GOOD["skill"]}
    page.evaluate("r => { pitResults.put([r]); pitResults.put([r]); }", GOOD)
    assert page.evaluate("heard.splice(0)") == [
        {"put": [GOOD], "removed": [], "source": "device"}
    ], "putting the same record again says nothing"
    page.evaluate("r => { pitResults.remove(r.from, r.skill); }", GOOD)
    page.evaluate("r => { pitResults.remove(r.from, r.skill); }", GOOD)
    assert page.evaluate("heard.splice(0)") == [
        {"put": [], "removed": [ref], "source": "device"}
    ]
    page.evaluate("r => pitResults.put([r])", GOOD)
    new = {**GOOD, "from": "check/algebra/3"}
    page.evaluate("r => { heard = []; pitResults.replace([r]); }", new)
    assert page.evaluate("heard") == [
        {"put": [new], "removed": [ref], "source": "sync"}
    ]
    assert _all(page) == [new]


@pytest.mark.parametrize(
    "change",
    [
        {"name": "someone"},
        {"skill": "surd_equation"},
        {"skill": "part:" + "x" * 120},
        {"from": "paper with spaces"},
        {"result": "not sure yet"},
        {"how": "guessed"},
        {"date": "2026-02-30"},
        {"date": "29/12/2026"},
        {"marks": [5, 4]},
        {"marks": [4, 4]},  # full marks, but missed
        {"scaffolded": "yes"},
    ],
)
def test_a_bad_record_is_refused_and_nothing_is_kept(page, change):
    page.evaluate("r => pitResults.put([r])", GOOD)
    for call in ("put", "replace"):
        said = page.evaluate(
            "([call, a, b]) => { try { pitResults[call]([a, b]); return ''; }"
            " catch (e) { return e.name; } }",
            [call, {**GOOD, "from": "check/new/1"}, {**GOOD, **change}],
        )
        assert said == "ResultRecordError"
    assert _all(page) == [GOOD]


def test_a_list_it_cannot_read_is_set_aside_not_written_over(page):
    page.evaluate("localStorage.setItem('pit.results', '{\"v\": 99}')")
    page.evaluate("r => pitResults.put([r])", GOOD)
    assert _all(page) == [GOOD]
    assert page.evaluate("localStorage.getItem('pit.results.unread')") == '{"v": 99}'


def test_with_no_storage_the_visit_still_works(page):
    page.evaluate(
        "() => { Storage.prototype.getItem = Storage.prototype.setItem ="
        " () => { throw new Error('blocked'); }; }"
    )
    page.evaluate("r => pitResults.put([r])", GOOD)
    assert _all(page) == [GOOD]
    assert page.evaluate("pitResults.saved()") is False


@needs_deno
def test_marking_a_paper_keeps_a_result_per_line(page):
    page.goto(ORIGIN + PAPER)
    page.click('.qnav a[data-target="memo"]')
    row = page.locator("#memo .memo-row", has=page.locator('text="1.1.5"'))
    today = page.evaluate("pitResults.today()")
    row.locator("button", has_text="3").click()
    want = {**GOOD, "date": today}
    assert _all(page) == [want]
    row.locator("button", has_text="4").click()
    assert _all(page) == [{**want, "result": "passed", "marks": [4, 4]}]
    row.locator("button", has_text="4").click()  # a second tap takes it back
    assert _all(page) == []
    row.locator("button", has_text="0").click()
    page.on("dialog", lambda d: d.accept())
    page.click(".sm-clear")
    assert _all(page) == []


@needs_deno
def test_a_refused_result_does_not_stop_the_marking(page):
    said, broke = [], []
    page.on("console", lambda m: said.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: broke.append(str(e)))
    page.clock.set_fixed_time(400_000_000_000)  # seconds: a clock past the year 9999
    page.goto(ORIGIN + PAPER)
    page.click('.qnav a[data-target="memo"]')
    page.evaluate(
        "document.addEventListener('pit:scores', () => { window.scored = 1; })"
    )
    before = page.locator(".sm-tally").inner_text()
    row = page.locator("#memo .memo-row", has=page.locator('text="1.1.5"'))
    row.locator("button", has_text="3").click()
    assert page.evaluate("window.scored") == 1
    assert page.locator(".sm-tally").inner_text() != before
    assert _all(page) == []
    assert any("not kept for the report" in t for t in said)
    assert broke == []
