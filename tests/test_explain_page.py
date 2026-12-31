"""Explain items on a paper page, in a browser: a box to write in that keeps what
was written across a reload, and once the memo is open a box per point, whose
ticks fill the line's self-mark by the engine's rule. The page's copy of the rule
is checked against the engine's on random rules. Numbers only: the page is a
generated paper of explain items.
"""

from __future__ import annotations

import json
import random

import pytest
from fastapi.testclient import TestClient

import demo.app as app_module
from content.renderers.katex_static import _deno_bin
from problem_instantiation_tool.points import groups_of, marks_for
from worksheets.generate import _chrome_slot
from worksheets.paper import PaperSlot, PaperSpec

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
NUM = "5(a)"
SPEC = PaperSpec(
    title="Physics explain (test)",
    source="Cambridge 0625 explain (test)",
    slots=(PaperSlot(NUM, 3, "evaporation", problem_id="evaporation_cooling_explain"),),
    curriculum="cambridge",
)
PID = "explain_test"
# a page whose only item to tick is a drawing, so it has no box to write in
DRAWN_SPEC = PaperSpec(
    title="Physics drawing (test)",
    source="Cambridge 0625 drawing (test)",
    slots=(PaperSlot(NUM, 3, "a decay curve", problem_id="decay_curve_draw"),),
    curriculum="cambridge",
)
DRAWN_PID = "drawn_test"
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
    app_module.SITE_PAPERS |= {PID: SPEC, DRAWN_PID: DRAWN_SPEC}
    yield
    del app_module.SITE_PAPERS[PID], app_module.SITE_PAPERS[DRAWN_PID]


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


def _open(page, seed, pid=PID):
    page.goto(f"{ORIGIN}/paper/{pid}?seed={seed}")
    page.wait_for_selector(".sm-tally", state="attached")


def _row(page):
    return page.locator(".memo-row", has=page.locator(f'.memo-num:text-is("{NUM}")'))


def _assert_mark(page, want: int | None) -> None:
    """Wait for the self-mark to read *want* (None: no mark): the page script
    sets it after the event that changes it, not within the click."""
    pressed = _row(page).locator('.sm-pick button[aria-pressed="true"]')
    if want is None:
        expect(pressed).to_have_count(0)
    else:
        expect(pressed).to_have_count(1)
        expect(pressed).to_have_attribute("data-mark", str(want))


def test_what_is_written_stays_across_a_reload(page):
    _open(page, 3)
    box = page.locator("#q5 .explain-text")
    assert box.is_visible()
    assert not page.locator("#q5 .explain-lines").is_visible()
    box.fill("The fast ones leave.")
    page.reload()
    page.wait_for_selector(".sm-tally", state="attached")
    expect(page.locator("#q5 .explain-text")).to_have_value("The fast ones leave.")


def test_ticking_the_points_made_fills_the_mark(page):
    _open(page, 4)
    ticks = _row(page).locator(".ex-pt input")
    expect(ticks).to_have_count(3)
    _assert_mark(page, None)
    page.locator("#q5 .q-memo-toggle").click()
    ticks.nth(0).check()
    ticks.nth(2).check()
    _assert_mark(page, 2)
    # the point's line is a target too, not only its box
    _row(page).locator(".ml").nth(1).locator(".ml-body").click()
    expect(ticks.nth(1)).to_be_checked()
    _assert_mark(page, 3)
    # a hand mark stands, until the ticks change
    _row(page).locator('.sm-pick button[data-mark="1"]').click()
    _assert_mark(page, 1)
    ticks.nth(2).uncheck()
    _assert_mark(page, 2)
    page.reload()
    page.wait_for_selector(".sm-tally", state="attached")
    ticks = _row(page).locator(".ex-pt input")
    expect(ticks).to_have_count(3)
    expect(ticks.nth(0)).to_be_checked()
    expect(ticks.nth(1)).to_be_checked()
    expect(ticks.nth(2)).not_to_be_checked()


def test_start_over_clears_the_writing_and_the_ticks(page):
    _open(page, 5)
    page.locator("#q5 .explain-text").fill("Something.")
    page.locator("#q5 .q-memo-toggle").click()
    _row(page).locator(".ex-pt input").first.check()
    page.evaluate("document.dispatchEvent(new CustomEvent('pit:start-over'))")
    expect(page.locator("#q5 .explain-text")).to_have_value("")
    expect(_row(page).locator(".ex-pt input:checked")).to_have_count(0)
    page.reload()
    page.wait_for_selector(".sm-tally", state="attached")
    expect(page.locator("#q5 .explain-text")).to_have_value("")


def test_a_drawing_s_points_are_ticked_beside_its_model(page):
    _open(page, 3, DRAWN_PID)
    assert page.locator("#q5 .slot-graph svg").is_visible()
    assert page.locator("#q5 .drawn-how").is_visible()
    expect(page.locator("#q5 textarea")).to_have_count(0)
    page.locator("#q5 .q-memo-toggle").click()
    expect(_row(page).locator(".memo-figure svg")).to_be_visible()
    ticks = _row(page).locator(".ex-pt input")
    expect(ticks).to_have_count(3)
    ticks.nth(0).check()
    ticks.nth(1).check()
    _assert_mark(page, 2)
    page.reload()
    page.wait_for_selector(".sm-tally", state="attached")
    expect(_row(page).locator(".ex-pt input:checked")).to_have_count(2)
    page.evaluate("document.dispatchEvent(new CustomEvent('pit:start-over'))")
    expect(_row(page).locator(".ex-pt input:checked")).to_have_count(0)


def _random_rule(rng):
    groups = []
    for _ in range(rng.randint(1, 3)):
        size = rng.randint(1, 4)
        groups.append(
            {"points": [f"p{i}" for i in range(size)], "cap": rng.randint(1, size)}
        )
    flat = sum(len(g["points"]) for g in groups)
    # a point needs an earlier one now and then, so needs never loop
    needs = [
        rng.randrange(i) if i and rng.random() < 0.3 else None for i in range(flat)
    ]
    n = 0
    for g in groups:
        for i, text in enumerate(g["points"]):
            if needs[n] is not None:
                g["points"][i] = {"text": text, "needs": needs[n]}
            n += 1
    marks = rng.randint(1, sum(g["cap"] for g in groups))
    ticks = [i for i in range(flat) if rng.random() < 0.5]
    rule = {
        "groups": [{"size": len(g["points"]), "cap": g["cap"]} for g in groups],
        "needs": needs,
        "marks": marks,
    }
    return groups, marks, ticks, rule


def test_the_page_s_rule_is_the_engine_s(page):
    _open(page, 1)
    rng = random.Random(0)
    cases = [_random_rule(rng) for _ in range(300)]
    want = [marks_for(groups_of(g), t, m) for g, m, t, _ in cases]
    url = page.locator('script[src*="explain.js"]').get_attribute("src")
    got = page.evaluate(
        """async ([url, cases]) => {
            const { marksFor } = await import(url);
            return cases.map(([rule, ticks]) => marksFor(rule, ticks));
        }""",
        [url, [[rule, t] for _, _, t, rule in cases]],
    )
    assert got == want, json.dumps([c[3] for c in cases][:3])
