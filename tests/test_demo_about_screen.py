"""The tool's "About" dropdown in a browser: it opens over the page, so nothing below
it moves, and a click elsewhere (the paper included) or Escape closes it. Requests go
to the app in-process.
"""

from __future__ import annotations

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


def _serve(route):
    path = route.request.url.removeprefix(ORIGIN)
    if path.startswith(("/paper/", "/sheet/")):  # any page will do in the frame
        route.fulfill(content_type="text/html", body="<!DOCTYPE html><p>A paper</p>")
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


@pytest.fixture(params=[(1280, 720), (390, 844)], ids=["laptop", "phone"])
def page(browser, request):
    width, height = request.param
    context = browser.new_context(viewport={"width": width, "height": height})
    context.route(f"{ORIGIN}/**", _serve)
    page = context.new_page()
    page.goto(f"{ORIGIN}/")
    page.wait_for_function("document.getElementById('status').textContent === ''")
    yield page
    context.close()


def _is_open(page) -> bool:
    return page.locator(".about-panel").is_visible()


def test_the_about_dropdown_covers_the_page_and_moves_nothing(page):
    before = [page.locator(s).bounding_box() for s in ("#toolbar", "#frame")]
    page.click(".about > summary")
    assert _is_open(page)
    assert [page.locator(s).bounding_box() for s in ("#toolbar", "#frame")] == before
    # on top of the toolbar, inside the screen
    box = page.locator(".about-panel").bounding_box()
    screen = page.viewport_size
    assert box["x"] >= 0 and box["x"] + box["width"] <= screen["width"]
    assert box["y"] + box["height"] <= screen["height"]
    on_top = page.evaluate(
        "([x, y]) => !!document.elementFromPoint(x, y).closest('.about-panel')",
        [box["x"] + 40, box["y"] + 20],
    )
    assert on_top


def test_escape_or_a_click_outside_closes_it(page):
    summary = page.locator(".about > summary")
    summary.click()
    page.keyboard.press("Escape")
    assert not _is_open(page)

    summary.click()
    page.click(".about-panel h2 >> nth=0")  # inside: stays open
    assert _is_open(page)
    page.mouse.click(3, 20)  # the nav's empty edge
    assert not _is_open(page)


def test_a_click_in_the_paper_closes_it(page):
    page.click(".about > summary")
    frame = page.locator("#frame").bounding_box()
    page.mouse.click(frame["x"] + 5, page.viewport_size["height"] - 5)
    page.wait_for_selector(".about-panel", state="hidden")
