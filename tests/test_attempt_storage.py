"""What a sitting leaves in the browser, pinned: every key a paper page writes, in
which storage, and the shape of its value; and the result rows a tap on a mark writes
for the report. On a generated paper, under a fake clock. Requests go to the app
in-process.

The marks are in an attempt record (demo/static/attempts.js), one a sitting: Start over
begins another beside it, and marks kept before there were attempts become the first.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from functools import lru_cache

import pytest
from fastapi.testclient import TestClient

import demo.app as app_module
from content.renderers.katex_static import _deno_bin
from worksheets.generate import _chrome_slot

playwright = pytest.importorskip("playwright.sync_api")


def _have_deno() -> bool:
    try:
        _deno_bin()
    except RuntimeError:
        return False
    return True


pytestmark = pytest.mark.skipif(not _have_deno(), reason="needs Deno (KaTeX)")

client = TestClient(app_module.app)
ORIGIN = "http://pit.test"
DOC = "paper/2024_nov_p1"
PAPER = f"/{DOC}?seed=26"
START = 1_798_700_000  # seconds: 31 Dec 2026


@lru_cache(maxsize=None)  # a paper takes seconds to build, and every test opens one
def _get(path: str):
    return client.get(path)


def _serve(route):
    got = _get(route.request.url.removeprefix(ORIGIN))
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
    context = browser.new_context(
        viewport={"width": 1280, "height": 800}, timezone_id="Africa/Johannesburg"
    )
    context.route(f"{ORIGIN}/**", _serve)
    page = context.new_page()
    page.clock.install(time=START)
    page.clock.pause_at(START + 1)
    page.goto(ORIGIN + PAPER)
    page.on("dialog", lambda d: d.accept())
    yield page
    context.close()


def _stored(page, storage: str) -> dict:
    """Everything in localStorage or sessionStorage, decoded."""
    got = page.evaluate(f"Object.entries({storage})")
    return {k: json.loads(v) for k, v in got}


def _memo(page) -> None:
    # the page picks its tab once more just after loading: let that timer run first
    page.clock.run_for(1)
    page.click('.qnav a[data-target="memo"]')


def _mark(page, number: str, mark: int) -> None:
    _memo(page)
    row = page.locator("#memo .memo-row", has=page.locator(f'text="{number}"'))
    row.locator(f'.sm-pick button[data-mark="{mark}"]').click()


def _button(page, text: str) -> None:
    page.click(f".pt-clock .pt-btn:text-is('{text}')")


def _attempt(number=1, **fields):
    return {
        "v": 1,
        "doc": DOC,
        "seed": 26,
        "parts": "",
        "attempt": number,
        "started": None,
        "finished": None,
        "took": None,
        "marked_by": "self",
        "lines": {},
        "spent": {},
        "confidence": {},
        **fields,
    }


def _key(number: int) -> str:
    return f"attempt:{DOC}:26:{number}"


HERE = f"attempt-here:{DOC}:26:"


def _pressed(page) -> int:
    _memo(page)
    return page.locator('.sm-pick button[aria-pressed="true"]').count()


def _row(number, skill, got, out, seed="26"):
    return {
        "skill": skill,
        "result": "passed" if got == out else "missed",
        "date": "2026-12-31",
        "how": "self",
        "from": f"{DOC}/{seed}/{number}",
        "marks": [got, out],
    }


SURD = ("1.1.5", "part:surd_equation")
SUM = ("2.1.1", "part:arithmetic_series/sum")


def test_an_untouched_paper_stores_nothing(page):
    assert _stored(page, "localStorage") == {}
    assert _stored(page, "sessionStorage") == {}


def test_what_a_tap_on_a_mark_stores(page):
    _mark(page, "1.1.5", 3)
    _mark(page, "2.1.1", 2)
    assert _stored(page, "localStorage") == {
        _key(1): _attempt(lines={"1.1.5": 3, "2.1.1": 2}),
        "pit.results": {"v": 1, "results": [_row(*SURD, 3, 4), _row(*SUM, 2, 2)]},
    }
    assert _stored(page, "sessionStorage") == {HERE: 1}


def _iso(ms: int) -> str:
    at = datetime.fromtimestamp(ms / 1000, UTC)
    return at.strftime("%Y-%m-%dT%H:%M:%S.") + f"{ms % 1000:03}Z"


def test_finish_puts_the_clock_s_times_in_the_attempt(page):
    page.click(".pt-start")
    page.click("#q1 .pt-tick >> nth=0")
    page.clock.run_for(90_000)
    _button(page, "Pause")
    page.clock.run_for(60_000)
    _button(page, "Resume")
    page.click('.qnav a[data-target="q2"]')
    page.clock.run_for(30_000)
    # until then the clock is the tab's alone
    assert _stored(page, "localStorage") == {}
    _button(page, "Finish")
    began = (START + 1) * 1000
    times = {"q1": 90_000, "q2": 30_000}
    # the pause is in the time of day, and not in the time taken
    timed = _attempt(
        started=_iso(began), finished=_iso(began + 180_000), took=120_000, spent=times
    )
    assert _stored(page, "localStorage") == {_key(1): timed}
    assert _stored(page, "sessionStorage") == {
        HERE: 1,
        f"timer:{DOC}:26:": {
            "began": began,
            "start": began + 60_000,
            "paused": began + 180_000,
            "warned": False,
            "ended": False,
            "finished": True,
            "spent": times,
        },
        f"done:{DOC}:26:": {"1.1.1": True},
    }
    # the tab closed, the paper is marked in another: the same attempt has both
    other = page.context.new_page()
    page.close()
    other.goto(ORIGIN + PAPER)
    _mark(other, "1.1.5", 3)
    assert _stored(other, "localStorage")[_key(1)] == {**timed, "lines": {"1.1.5": 3}}


def test_the_clock_again_on_a_finished_paper_is_another_attempt(page):
    page.click(".pt-start")
    page.clock.run_for(5_000)
    _button(page, "Finish")
    first = _stored(page, "localStorage")[_key(1)]
    other = page.context.new_page()
    other.goto(ORIGIN + PAPER)
    other.once("dialog", lambda d: d.dismiss())
    other.click(".pt-start")
    assert other.locator(".pt-start").is_visible(), "a no changes nothing"
    assert _stored(other, "localStorage") == {_key(1): first}
    other.once("dialog", lambda d: d.accept())
    other.click(".pt-start")
    other.clock.run_for(7_000)
    _button(other, "Finish")
    stored = _stored(other, "localStorage")
    assert stored[_key(1)] == first
    assert (stored[_key(2)]["took"], stored[_key(2)]["spent"]) == (7_000, {"q1": 7_000})


def test_a_tab_closed_without_finish_keeps_its_times(page):
    page.click(".pt-start")
    page.clock.run_for(5_000)
    page.goto("about:blank")
    other = page.context.new_page()
    other.goto(ORIGIN + PAPER)
    first = _stored(other, "localStorage")[_key(1)]
    assert (first["took"], first["spent"]) == (5_000, {"q1": 5_000})
    assert first["started"] and first["finished"] is None
    # timing it again asks, and is another attempt: the first's times stay
    other.once("dialog", lambda d: d.accept())
    other.click(".pt-start")
    other.clock.run_for(2_000)
    _button(other, "Finish")
    stored = _stored(other, "localStorage")
    assert stored[_key(1)] == first
    assert stored[_key(2)]["took"] == 2_000


def test_times_with_no_start_are_not_written_over(page):
    # a sitting timed away from the site, and added from a file
    first = _attempt(took=60_000, spent={"q1": 60_000}, lines={"1.1.5": 3})
    page.evaluate(
        "([k, v]) => localStorage.setItem(k, v)", [_key(1), json.dumps(first)]
    )
    page.reload()
    page.click(".pt-start")  # asked, and accepted
    page.clock.run_for(2_000)
    _button(page, "Finish")
    stored = _stored(page, "localStorage")
    assert stored[_key(1)] == first
    assert (stored[_key(2)]["took"], stored[_key(2)]["lines"]) == (2_000, {})


def test_a_clock_from_before_attempts_stays_one_sitting(page):
    page.click(".pt-start")
    page.clock.run_for(5_000)
    page.evaluate(
        "k => { const s = JSON.parse(sessionStorage.getItem(k)); delete s.began;"
        " window.addEventListener('pagehide',"
        " () => sessionStorage.setItem(k, JSON.stringify(s))); }",
        f"timer:{DOC}:26:",
    )
    page.evaluate("localStorage.clear()")
    page.reload()
    assert "began" in _stored(page, "sessionStorage")[f"timer:{DOC}:26:"]
    page.reload()  # writes the times
    _button(page, "Pause")
    page.clock.run_for(60_000)
    _button(page, "Resume")
    page.clock.run_for(5_000)
    _button(page, "Finish")
    attempts = [k for k in _stored(page, "localStorage") if k.startswith("attempt:")]
    assert attempts == [_key(1)]


def test_two_tabs_clocks_do_not_write_over_each_other(page):
    page.click(".pt-start")
    page.clock.run_for(5_000)
    other = page.context.new_page()
    other.goto(ORIGIN + PAPER)
    other.click(".pt-start")
    _button(page, "Finish")
    first = _stored(page, "localStorage")[_key(1)]
    other.clock.run_for(9_000)
    _button(other, "Finish")
    stored = _stored(other, "localStorage")
    assert stored[_key(1)] == first
    assert stored[_key(2)]["started"] > first["started"]


def test_start_over_begins_an_attempt_beside_the_old_one(page):
    page.click(".pt-start")
    page.clock.run_for(4_000)
    _mark(page, "1.1.5", 3)
    _button(page, "Start over")
    assert _pressed(page) == 0
    _mark(page, "1.1.5", 4)
    # never finished, and what it took is kept all the same
    began = _iso((START + 1) * 1000)
    first = _attempt(lines={"1.1.5": 3}, started=began, took=4_001, spent={"q1": 4_001})
    assert _stored(page, "localStorage") == {
        _key(1): first,
        _key(2): _attempt(2, lines={"1.1.5": 4}),
        # the re-sit's result is its own, and says which attempt it is from
        "pit.results": {
            "v": 1,
            "results": [_row(*SURD, 3, 4), _row(*SURD, 4, 4, seed="26:2")],
        },
    }
    page.reload()
    assert _pressed(page) == 1, "still on the second"
    # Clear my marks empties this attempt, not the first
    page.click(".sm-clear")
    assert _stored(page, "localStorage") == {
        _key(1): first,
        _key(2): _attempt(2),
        "pit.results": {"v": 1, "results": [_row(*SURD, 3, 4)]},
    }
    # and with nothing in it, starting over again needs no third
    page.click('.qnav a[data-target="q1"]')
    page.click("#q1 .pt-tick >> nth=0")
    _button(page, "Start over")
    assert _key(3) not in _stored(page, "localStorage")


def test_a_tab_stays_on_its_attempt_and_a_new_one_opens_the_latest(page):
    _mark(page, "1.1.5", 3)
    other = page.context.new_page()
    other.on("dialog", lambda d: d.accept())
    other.goto(ORIGIN + PAPER)
    assert _pressed(other) == 1, "the same attempt, to mark it later"
    _button(other, "Start over")
    page.reload()
    assert _pressed(page) == 1
    third = page.context.new_page()
    third.goto(ORIGIN + PAPER)
    assert _pressed(third) == 0


def test_a_redo_set_is_an_attempt_of_its_own(page):
    _mark(page, "1.1.5", 3)
    page.goto(f"{ORIGIN}{PAPER}&parts=1.1.5,2.1.1")
    assert _pressed(page) == 0
    _mark(page, "1.1.5", 4)
    stored = _stored(page, "localStorage")
    assert stored[_key(1)] == _attempt(1, lines={"1.1.5": 3})
    assert stored[_key(2)] == _attempt(2, parts="1.1.5,2.1.1", lines={"1.1.5": 4})


@pytest.mark.parametrize(
    "parts, marks, whose",
    [
        ("", {"1.1.5": 3, "2.1.1": 2}, ""),
        # found by a redo set that has every line: it was that set's
        ("1.1.5,2.1.1", {"1.1.5": 3}, "1.1.5,2.1.1"),
        # a line it lacks: the whole paper's, and the redo set starts blank
        ("2.1.1", {"1.1.5": 3, "2.1.1": 2}, ""),
    ],
)
def test_marks_from_before_attempts_become_the_first(page, parts, marks, whose):
    old = f"selfmark:{DOC}:26"
    page.evaluate("([k, v]) => localStorage.setItem(k, v)", [old, json.dumps(marks)])
    page.goto(f"{ORIGIN}{PAPER}" + (f"&parts={parts}" if parts else ""))
    assert _pressed(page) == (len(marks) if whose == parts else 0)
    want = {_key(1): _attempt(parts=whose, lines=marks)}
    assert _stored(page, "localStorage") == want


def test_old_marks_it_cannot_read_are_left_alone(page):
    old = f"selfmark:{DOC}:26"
    page.evaluate('k => localStorage.setItem(k, \'{"1.1.5": "x"}\')', old)
    page.reload()
    assert _pressed(page) == 0
    assert _stored(page, "localStorage") == {old: {"1.1.5": "x"}}


def test_an_attempt_it_cannot_read_is_not_written_over(page):
    odd = {**_attempt(), "v": 99}
    page.evaluate("([k, v]) => localStorage.setItem(k, v)", [_key(1), json.dumps(odd)])
    page.reload()
    _mark(page, "1.1.5", 3)
    stored = _stored(page, "localStorage")
    assert stored[_key(1)] == odd
    assert stored[_key(2)] == _attempt(2, lines={"1.1.5": 3})


def test_with_no_storage_the_visit_still_works(page):
    page.add_init_script(
        "Storage.prototype.getItem = Storage.prototype.setItem ="
        " () => { throw new Error('blocked'); };"
    )
    page.reload()
    _mark(page, "1.1.5", 3)
    _mark(page, "2.1.1", 2)
    assert _pressed(page) == 2
    _button(page, "Start over")
    assert _pressed(page) == 0
