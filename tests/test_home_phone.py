"""The front page on a phone, in a browser: a newsletter reader lands here first, and
the how-to page is the next tap. At 390 px nothing scrolls sideways on either, every
control is a finger's size (44 px; a link inside a sentence is exempt, as WCAG has
it), both pass axe-core's rules, and the front page's paper picker drives its live
card. Numbers only: the card shows a generated paper. Requests go to the app
in-process.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import demo.app as app_module
from content.renderers.katex_static import _deno_bin
from worksheets.generate import _chrome_slot
from worksheets.paper import PAPERS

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


PAGES = ["/home", "/help"]


@pytest.fixture(params=PAGES)
def phone(browser, request):
    context = browser.new_context(
        viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True
    )
    context.route(f"{ORIGIN}/**", _serve)
    page = context.new_page()
    page.goto(ORIGIN + request.param)
    if request.param == "/home":
        page.wait_for_selector("#question .part")  # the live card has loaded
    yield page
    context.close()


@pytest.fixture
def home(phone):
    if not phone.url.endswith("/home"):
        pytest.skip("the live card is on /home")
    return phone


def test_nothing_scrolls_sideways_on_a_phone(phone):
    assert phone.evaluate("document.documentElement.scrollWidth") == 390


# every visible control, unless it is a link set inline in a sentence
SMALL_CONTROLS = """
() => [...document.querySelectorAll('a, button, select, summary')]
  .filter(el => el.getClientRects().length)
  .filter(el => !(el.tagName === 'A' && getComputedStyle(el).display === 'inline'
                  && el.parentElement.textContent.trim() !== el.textContent.trim()))
  .map(el => [el.textContent.trim().slice(0, 30), el.getBoundingClientRect()])
  .filter(([, b]) => b.width < 44 || b.height < 44)
  .map(([t, b]) => `${t} ${Math.round(b.width)}x${Math.round(b.height)}`)
"""


def test_every_control_is_a_fingers_size_on_a_phone(phone):
    for summary in phone.locator("#question details summary").all()[:1]:
        summary.click()  # the open state too
    assert phone.evaluate(SMALL_CONTROLS) == []


def test_picking_a_paper_shows_its_questions_and_links_its_whole_paper(home):
    phone = home
    pid = list(PAPERS)[-1]
    phone.select_option("#paper", pid)
    phone.wait_for_function(
        f"document.getElementById('whole').href.includes('paper/{pid}&')"
    )
    chips = phone.locator("#chips button").all_inner_texts()
    want = phone.locator(f'#paper option[value="{pid}"]').get_attribute("data-qs")
    assert chips == [f"Q{n}" for n in want.split(",")]


def test_the_srs_preview_follows_the_free_card_and_says_it_is_planned_as_paid(home):
    # the SRS is planned as paid: kept apart from "The papers are free" in the hero
    link = home.locator("#srs-preview")
    box = link.bounding_box()
    assert link.is_visible() and box["height"] >= 44
    card = home.locator("section.card").bounding_box()
    assert box["y"] >= card["y"] + card["height"]
    assert "paid" in home.locator(".coming").inner_text()
    assert "paid" not in home.locator(".hero").inner_text()


axe = pytest.importorskip("axe_playwright_python.sync_playwright").Axe()


def test_axe_passes_on_a_phone(phone):
    found = axe.run(phone).response["violations"]
    assert [f"{v['id']}: {[n['target'] for n in v['nodes'][:3]]}" for v in found] == []
