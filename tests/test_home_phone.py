"""The front page on a phone, in a browser: a newsletter reader lands here first, and
the how-to page is the next tap. At 390 px nothing scrolls sideways on either, every
control is a finger's size (44 px; a link inside a sentence is exempt, as WCAG has
it), both pass axe-core's rules, and the front page's paper picker drives its live
card. A paper page's light/dark switch reaches a finger too. Numbers only: the card
shows a generated paper. Requests go to the app in-process.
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


PAGES = ["/home", "/news", "/help", "/teachers", "/me", "/settings"]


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
    if "/teachers" in phone.url:
        pytest.skip("the viewer's targets reach past their boxes: test_demo_phone")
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


def test_new_numbers_changes_the_second_paper_and_keeps_the_first(home):
    def papers():
        return home.locator(".versions a span").all_inner_texts()

    first, second = papers()
    assert first != second
    # every part is there twice, once from each paper
    for pair in home.locator("#question .pair").all():
        assert pair.locator(".whose").all_inner_texts() == [
            f"Paper {first}",
            f"Paper {second}",
        ]
    home.click("#next")
    home.wait_for_function(
        "was => !document.querySelector('.pair').textContent.includes(was)", arg=second
    )
    assert papers()[0] == first and papers()[1] != second


def test_a_parts_two_workings_open_together(home):
    pair = home.locator("#question .pair:has(details)").first
    pair.locator("summary").first.click()
    home.wait_for_function(
        "() => document.querySelectorAll('.pair details[open]').length === 2"
    )
    pair.locator("summary").last.click()
    home.wait_for_function("() => !document.querySelector('.pair details[open]')")


def test_the_print_links_open_four_papers_and_their_memos(home):
    def links():
        return [
            home.locator(f"#print-{what}").get_attribute("href")
            for what in ("papers", "memos")
        ]

    first = int(home.locator("#first-show").inner_text().lstrip("#"))
    pid = home.locator("#paper").input_value()
    want = [
        f"/print/paper/{pid}?seed={first}&count=4&copy={copy}"
        for copy in ("paper", "memo")
    ]
    assert [href.removeprefix(ORIGIN) for href in links()] == want
    home.click("#next")  # the second version changes; a memo still matches its paper
    assert [href.removeprefix(ORIGIN) for href in links()] == want
    for href, what in zip(want, ("papers", "memos"), strict=True):
        got = client.get(href)
        assert got.status_code == 200 and f"<b>4 {what}</b>" in got.text


def test_the_srs_preview_follows_the_free_card_and_says_it_is_planned_as_paid(home):
    # the SRS is planned as paid: kept apart from the hero
    link = home.locator("#srs-preview")
    box = link.bounding_box()
    assert link.is_visible() and box["height"] >= 44
    card = home.locator("section.card").bounding_box()
    assert box["y"] >= card["y"] + card["height"]
    assert "paid" in home.locator(".coming:has(#srs-preview)").inner_text()
    assert "paid" not in home.locator(".hero").inner_text()


def test_a_papers_theme_switch_reaches_a_finger_without_growing_the_tab_bar(browser):
    # the switch is only on a paper's page; drawn at 36px like the bar's tabs, it
    # has to reach 44px with its invisible margin, and the bar stays as it was
    context = browser.new_context(
        viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True
    )
    context.route(f"{ORIGIN}/**", _serve)
    page = context.new_page()
    page.goto(f"{ORIGIN}/paper/{list(PAPERS)[0]}?seed=4")
    page.wait_for_selector(".pit-theme")
    reach = page.evaluate("""() => {
      const b = document.querySelector('.pit-theme'), r = b.getBoundingClientRect();
      const x = (r.left + r.right) / 2, y = (r.top + r.bottom) / 2;
      const on = (dx, dy) => document.elementFromPoint(x + dx, y + dy) === b;
      const pick = document.querySelector('.qnav select').getBoundingClientRect();
      return {four_ways: on(0, -21.5) && on(0, 21.5) && on(-21.5, 0) && on(21.5, 0),
              drawn: r.height, pick: pick.height};
    }""")
    context.close()
    assert reach["four_ways"]  # 44px across, both ways, all of it the switch
    assert reach["drawn"] < reach["pick"]  # the question picker sets the bar's height


def _home_whose_card_first_gets(browser, status, headers):
    """/home on a phone, its first sample question answered as nginx's busy page
    would be (status, headers); every later request goes to the app."""
    context = browser.new_context(
        viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True
    )
    asked = []

    def serve(route):
        path = route.request.url.removeprefix(ORIGIN)
        if path.startswith("/home/paper/"):
            asked.append(path)
            if len(asked) == 1:
                route.fulfill(status=status, body="busy", headers=headers)
                return
        _serve(route)

    context.route(f"{ORIGIN}/**", serve)
    page = context.new_page()
    page.goto(ORIGIN + "/home")
    return context, page, asked


@pytest.mark.parametrize("status", [429, 503])
def test_a_busy_sample_question_waits_its_retry_after_and_tries_once_more(
    browser, status
):
    context, page, asked = _home_whose_card_first_gets(
        browser, status, {"Retry-After": "1"}
    )
    page.wait_for_selector("#question .busy")  # says it's waiting, not "didn't load"
    page.wait_for_selector("#question .part")
    context.close()
    assert len(asked) == 2 and asked[0] == asked[1]


def test_a_failure_without_retry_after_is_not_retried(browser):
    # the app's own timeout 503 has no Retry-After: re-running a slow draw won't help
    context, page, asked = _home_whose_card_first_gets(browser, 503, {})
    page.wait_for_selector("#question .error")
    page.wait_for_timeout(1500)
    context.close()
    assert len(asked) == 1


axe = pytest.importorskip("axe_playwright_python.sync_playwright").Axe()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_axe_passes_on_a_phone(phone, scheme):
    phone.emulate_media(color_scheme=scheme)
    found = axe.run(phone).response["violations"]
    assert [f"{v['id']}: {[n['target'] for n in v['nodes'][:3]]}" for v in found] == []
