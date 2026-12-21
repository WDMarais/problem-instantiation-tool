"""Tap items on a paper page, in a browser: the options are buttons, the picks are
kept across a reload, nothing says right or wrong until the memo is open, and then
each pick does and the line's self-mark is filled in by the engine's rule. The
page's copy of the rule is checked against the engine's on random picks. Numbers
only: the page is a generated paper of tap items.
"""

from __future__ import annotations

import random

import pytest
from fastapi.testclient import TestClient

import demo.app as app_module
from content.renderers.katex_static import _deno_bin
from problem_instantiation_tool.choices import count_right, marks_for
from worksheets.generate import _chrome_slot
from worksheets.paper import PaperSlot, PaperSpec, build_paper

playwright = pytest.importorskip("playwright.sync_api")


def _have_deno() -> bool:
    try:
        _deno_bin()
    except RuntimeError:
        return False
    return True


pytestmark = pytest.mark.skipif(not _have_deno(), reason="needs Deno (KaTeX)")

ORIGIN = "http://pit.test"
SPEC = PaperSpec(
    title="Physics taps (test)",
    source="Cambridge 0625 taps (test)",
    slots=(
        PaperSlot("1(b)(ii)", 2, "vectors", problem_id="vector_quantity_pick"),
        PaperSlot("11(a)", 2, "timescales", problem_id="space_timescale_match"),
    ),
    curriculum="cambridge",
)
PID = "taps_test"
client = TestClient(app_module.app)


def _serve(route):
    path = route.request.url.removeprefix(ORIGIN)
    got = client.get(path)
    route.fulfill(
        status=got.status_code,
        body=got.content,
        headers={"content-type": got.headers.get("content-type", "text/plain")},
    )


@pytest.fixture(scope="module", autouse=True)
def served():
    app_module.SITE_PAPERS[PID] = SPEC
    yield
    del app_module.SITE_PAPERS[PID]


@pytest.fixture(scope="module")
def browser():
    with _chrome_slot(), playwright.sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def page(browser):
    context = browser.new_context(viewport={"width": 390, "height": 900})
    context.route(f"{ORIGIN}/**", _serve)
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(e))
    yield page
    context.close()
    assert not errors


def _open(page, seed):
    page.goto(f"{ORIGIN}/paper/{PID}?seed={seed}")
    page.wait_for_selector(".sm-tally", state="attached")


def _mark(page, num) -> int | None:
    row = page.locator(".memo-row", has=page.locator(f'.memo-num:text-is("{num}")'))
    pressed = row.locator('.sm-pick button[aria-pressed="true"]')
    return int(pressed.inner_text()) if pressed.count() else None


def test_picks_are_buttons_and_stay_unjudged_until_the_memo_opens(page):
    _open(page, 4)
    opts = page.locator("#q1 .tap-opt")
    assert "Tap every one" in page.locator("#q1 .tap-how").inner_text()
    opts.nth(0).click()
    opts.nth(2).click()
    assert opts.nth(0).get_attribute("aria-pressed") == "true"
    assert page.locator(".tap-right, .tap-wrong, .tap-missed").count() == 0
    page.reload()
    page.wait_for_selector(".sm-tally", state="attached")
    assert opts.nth(2).get_attribute("aria-pressed") == "true"
    assert _mark(page, "1(b)(ii)") is None
    page.locator("#q1 .q-memo-toggle").click()
    judged = page.locator("#q1 .tap-right, #q1 .tap-wrong").count()
    assert judged == 2
    assert _mark(page, "1(b)(ii)") is not None


def test_a_gap_shows_its_pick_and_a_second_tap_takes_it_back(page):
    _open(page, 2)
    page.select_option(".qnav select", "q11")
    row = page.locator("#q11 .tap-row").first
    first = row.locator(".tap-opt").first
    first.click()
    assert row.locator(".tap-gap").inner_text() == first.inner_text()
    first.click()
    assert row.locator(".tap-gap").inner_text() == ""


def test_a_hand_mark_stands_until_the_picks_change(page):
    _open(page, 6)
    page.locator("#q1 .tap-opt").first.click()
    page.locator("#q1 .q-memo-toggle").click()
    auto = _mark(page, "1(b)(ii)")
    row = page.locator(".memo-row", has=page.locator('.memo-num:text-is("1(b)(ii)")'))
    other = next(m for m in (0, 1, 2) if m != auto)
    row.locator(f'.sm-pick button[data-mark="{other}"]').click()
    page.locator("#q1 .q-memo-toggle").click()  # close and open again
    page.locator("#q1 .q-memo-toggle").click()
    assert _mark(page, "1(b)(ii)") == other
    # the picks change: the line follows them again
    page.locator("#q1 .tap-opt").nth(1).click()
    taps = build_paper(SPEC, seed=6)[0].response
    picks = [list(taps.blanks[0].options[:2])]
    assert _mark(page, "1(b)(ii)") == marks_for(
        count_right(taps.blanks, picks), taps.marks, taps.thresholds
    )


@pytest.mark.parametrize("seed", [1, 7, 13])
def test_the_page_marks_as_the_engine_does(page, seed):
    rendered = {rs.slot.number: rs for rs in build_paper(SPEC, seed=seed)}
    rng = random.Random(seed)
    _open(page, seed)
    for num, q in (("1(b)(ii)", "q1"), ("11(a)", "q11")):
        page.select_option(".qnav select", q)
        taps = rendered[num].response
        picks = []
        for i, row in enumerate(taps.rows):
            opts = page.locator(f"#{q} .tap-row").nth(i).locator(".tap-opt")
            if row.blank.multi:
                chosen = [j for j in range(opts.count()) if rng.random() < 0.5]
            else:
                chosen = [rng.randrange(opts.count())]
            for j in chosen:
                opts.nth(j).click()
            picks.append([row.blank.options[j] for j in chosen])
        page.locator(f"#{q} .q-memo-toggle").click()
        if not any(picks):
            continue
        want = marks_for(count_right(taps.blanks, picks), taps.marks, taps.thresholds)
        assert _mark(page, num) == want, (num, picks)
        page.locator(f"#{q} .q-memo-toggle").click()
