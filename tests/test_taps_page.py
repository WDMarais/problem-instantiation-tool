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
from problem_instantiation_tool.choices import count_right, groups_right, marks_for
from worksheets.generate import _chrome_slot
from worksheets.paper import PaperSlot, PaperSpec, PartPick, build_paper

playwright = pytest.importorskip("playwright.sync_api")
expect = playwright.expect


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
        PaperSlot(
            "8(b)",
            4,
            "a relay circuit",
            problem_id="sensor_relay_tap",
            parts=(PartPick("component", 1, "(i)"), PartPick("why", 3, "(ii)")),
        ),
        PaperSlot("12", 2, "power station", problem_id="power_station_tap"),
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


def _pressed(page, num):
    row = page.locator(".memo-row", has=page.locator(f'.memo-num:text-is("{num}")'))
    return row.locator('.sm-pick button[aria-pressed="true"]')


def _assert_mark(page, num, want: int | None) -> None:
    """Wait for *num*'s self-mark to read *want* (None: no mark): the page
    script sets it after the event that changes it, not within the click."""
    pressed = _pressed(page, num)
    if want is None:
        expect(pressed).to_have_count(0)
    else:
        expect(pressed).to_have_count(1)
        expect(pressed).to_have_attribute("data-mark", str(want))


def _read_mark(page, num) -> int:
    """Wait for *num* to have a self-mark, and read it."""
    pressed = _pressed(page, num)
    expect(pressed).to_have_count(1)
    return int(pressed.get_attribute("data-mark"))


def test_picks_are_buttons_and_stay_unjudged_until_the_memo_opens(page):
    _open(page, 4)
    opts = page.locator("#q1 .tap-opt")
    assert "Tap every one" in page.locator("#q1 .tap-how").inner_text()
    opts.nth(0).click()
    opts.nth(2).click()
    expect(opts.nth(0)).to_have_attribute("aria-pressed", "true")
    expect(page.locator(".tap-right, .tap-wrong, .tap-missed")).to_have_count(0)
    page.reload()
    page.wait_for_selector(".sm-tally", state="attached")
    expect(opts.nth(2)).to_have_attribute("aria-pressed", "true")
    _assert_mark(page, "1(b)(ii)", None)
    page.locator("#q1 .q-memo-toggle").click()
    expect(page.locator("#q1 .tap-right, #q1 .tap-wrong")).to_have_count(2)
    _read_mark(page, "1(b)(ii)")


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
    auto = _read_mark(page, "1(b)(ii)")
    row = page.locator(".memo-row", has=page.locator('.memo-num:text-is("1(b)(ii)")'))
    other = next(m for m in (0, 1, 2) if m != auto)
    row.locator(f'.sm-pick button[data-mark="{other}"]').click()
    page.locator("#q1 .q-memo-toggle").click()  # close and open again
    page.locator("#q1 .q-memo-toggle").click()
    _assert_mark(page, "1(b)(ii)", other)
    # the picks change: the line follows them again
    page.locator("#q1 .tap-opt").nth(1).click()
    taps = build_paper(SPEC, seed=6)[0].response
    picks = [list(taps.blanks[0].options[:2])]
    want = marks_for(count_right(taps.blanks, picks), taps.marks, taps.thresholds)
    _assert_mark(page, "1(b)(ii)", want)


@pytest.mark.parametrize("seed", [1, 7, 13])
def test_the_page_marks_as_the_engine_does(page, seed):
    rendered = {rs.slot.number: rs for rs in build_paper(SPEC, seed=seed)}
    rng = random.Random(seed)
    _open(page, seed)
    for num, q in (("1(b)(ii)", "q1"), ("11(a)", "q11"), ("12", "q12")):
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
        if taps.groups is not None:
            want = groups_right(taps.blanks, picks, taps.groups)
        else:
            count = count_right(taps.blanks, picks)
            want = marks_for(count, taps.marks, taps.thresholds)
        _assert_mark(page, num, want)
        page.locator(f"#{q} .q-memo-toggle").click()


def test_the_page_marks_gaps_that_share_a_mark_as_the_engine_does(page):
    """8(b)(ii): five gaps for three marks. Right throughout, then one of a pair
    changed, which costs the pair's mark, then the other pair's too."""
    rendered = {rs.slot.number: rs for rs in build_paper(SPEC, seed=3)}
    taps = rendered["8(b)(ii)"].response
    _open(page, 3)
    page.select_option(".qnav select", "q8")
    rows = page.locator('#q8 .taps[data-num="8(b)(ii)"] .tap-row')
    picks = [[next(iter(b.accepted))] for b in taps.blanks]
    for i, pick in enumerate(picks):
        rows.nth(i).locator(f'.tap-opt:text-is("{pick[0]}")').click()
    page.locator("#q8 .q-memo-toggle").click()
    _assert_mark(page, "8(b)(ii)", 3)
    for i, want in ((0, 2), (3, 1)):
        blank = taps.blanks[i]
        wrong = next(o for o in blank.options if o not in blank.accepted)
        rows.nth(i).locator(f'.tap-opt:text-is("{wrong}")').click()
        picks[i] = [wrong]
        assert groups_right(taps.blanks, picks, taps.groups) == want
        _assert_mark(page, "8(b)(ii)", want)


def test_gaps_that_share_a_mark_earn_it_together(page):
    """12's first two gaps are one mark: one right is nothing, both right is it."""
    taps = next(r for r in build_paper(SPEC, seed=3) if r.slot.number == "12").response
    _open(page, 3)
    page.select_option(".qnav select", "q12")

    def pick(i, right):
        b = taps.blanks[i]
        j = next(k for k, o in enumerate(b.options) if (o in b.accepted) == right)
        page.locator("#q12 .tap-row").nth(i).locator(".tap-opt").nth(j).click()

    pick(0, True)
    pick(1, False)
    page.locator("#q12 .q-memo-toggle").click()
    _assert_mark(page, "12", 0)
    pick(1, True)
    _assert_mark(page, "12", 1)
    pick(2, True)
    _assert_mark(page, "12", 2)
