"""What a sitting leaves in the browser, pinned: every key a paper page writes, in
which storage, and the shape of its value; and the result rows a tap on a mark writes
for the report. On a generated paper, under a fake clock. Requests go to the app
in-process.
"""

from __future__ import annotations

import json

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


def _serve(route):
    got = client.get(route.request.url.removeprefix(ORIGIN))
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


def _mark(page, number: str, mark: int) -> None:
    page.click('.qnav a[data-target="memo"]')
    row = page.locator("#memo .memo-row", has=page.locator(f'text="{number}"'))
    row.locator(f'.sm-pick button[data-mark="{mark}"]').click()


def _button(page, text: str) -> None:
    page.click(f".pt-clock .pt-btn:text-is('{text}')")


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
        f"selfmark:{DOC}:26": {"1.1.5": 3, "2.1.1": 2},
        "pit.results": {"v": 1, "results": [_row(*SURD, 3, 4), _row(*SUM, 2, 2)]},
    }
    assert _stored(page, "sessionStorage") == {}


def test_what_the_clock_stores_to_the_finish(page):
    page.click(".pt-start")
    page.click("#q1 .pt-tick >> nth=0")
    page.clock.run_for(90_000)
    _button(page, "Finish")
    began = (START + 1) * 1000
    # kept for the tab only: closing it loses the times
    assert _stored(page, "localStorage") == {}
    assert _stored(page, "sessionStorage") == {
        f"timer:{DOC}:26:": {
            "start": began,
            "paused": began + 90_000,
            "warned": False,
            "ended": False,
            "finished": True,
            "spent": {"q1": 90_000},
        },
        f"done:{DOC}:26:": {"1.1.1": True},
    }


def test_what_start_over_leaves(page):
    page.click(".pt-start")
    _mark(page, "1.1.5", 3)
    _button(page, "Start over")
    assert _stored(page, "localStorage") == {
        f"selfmark:{DOC}:26": {},
        "pit.results": {"v": 1, "results": []},
    }
    assert _stored(page, "sessionStorage") == {f"done:{DOC}:26:": {}}
