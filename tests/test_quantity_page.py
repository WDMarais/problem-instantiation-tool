"""A quantity item on a paper page, in a browser: the number is typed and the unit
tapped, both kept across a reload, nothing says right or wrong until the memo is
open, and then the line's self-mark is the engine's. The page's copy of the rule is
checked against the engine's over many answers. On paper, a blank for each and no
units. Numbers only."""

from __future__ import annotations

import json
import random

import pytest
from fastapi.testclient import TestClient

import demo.app as app_module
from content.renderers.katex_static import _deno_bin
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from problem_instantiation_tool.verifier import build_verifier_chain
from worksheets.generate import _chrome_slot
from worksheets.items import Quantity, QuantityLayoutError
from worksheets.paper import PaperSlot, PaperSpec, build_paper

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
NUM = "4(b)(iii)"
SPEC = PaperSpec(
    title="Physics quantity (test)",
    source="Cambridge 0625 quantity (test)",
    slots=(PaperSlot(NUM, 2, "pressure", problem_id="pressure_area_cm2"),),
    curriculum="cambridge",
)
PID = "quantity_test"
client = TestClient(app_module.app)


def _serve(route):
    got = client.get(route.request.url.removeprefix(ORIGIN))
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
    context = browser.new_context(viewport={"width": 1280, "height": 900})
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


def _answer(seed) -> dict:
    """The right number per unit, from the item itself."""
    rs = next(r for r in build_paper(SPEC, seed=seed) if r.response is not None)
    return {unit: taken for unit, taken in rs.response.ranges}


def _unit(page, unit):
    return page.locator(f'.quantity .tap-opt:text-is("{unit}")')


def _assert_mark(page, want):
    row = page.locator(".memo-row", has=page.locator(f'.memo-num:text-is("{NUM}")'))
    pressed = row.locator('.sm-pick button[aria-pressed="true"]')
    if want is None:
        expect(pressed).to_have_count(0)
    else:
        expect(pressed).to_have_attribute("data-mark", str(want))


def test_the_answer_is_kept_and_judged_only_with_the_memo_open(page):
    _open(page, 3)
    low, _, _ = _answer(3)["N/cm²"]
    page.locator(".qty-number").fill(low)
    _unit(page, "N/cm²").click()
    page.reload()
    page.wait_for_selector(".sm-tally", state="attached")
    box = page.locator(".qty-number")
    expect(box).to_have_value(low)
    expect(_unit(page, "N/cm²")).to_have_attribute("aria-pressed", "true")
    expect(page.locator(".qty-right, .qty-wrong, .tap-right")).to_have_count(0)
    _assert_mark(page, None)
    page.locator(".q-memo-toggle").click()
    expect(page.locator(".qty-number.qty-right")).to_have_count(1)
    expect(_unit(page, "N/cm²")).to_have_class("tap-opt tap-right")
    _assert_mark(page, 2)
    # another unit: the number was right only in the first
    _unit(page, "Pa").click()
    expect(page.locator(".qty-number.qty-wrong")).to_have_count(1)
    _assert_mark(page, 1)
    _unit(page, "N").click()
    expect(page.locator(".tap-opt.tap-wrong")).to_have_count(1)
    _assert_mark(page, 1)
    page.evaluate("document.dispatchEvent(new CustomEvent('pit:start-over'))")
    expect(box).to_have_value("")


def test_a_number_the_page_cannot_read_says_so_and_marks_nothing(page):
    _open(page, 5)
    page.locator(".qty-number").fill("two")
    note = page.locator(".qty-note")
    expect(note).to_be_hidden()
    page.locator(".q-memo-toggle").click()
    expect(note).to_be_visible()
    _assert_mark(page, None)


def _in_page(page, body, arg):
    """Run *body* with the page's own quantity.js as ``q`` (from a script of the
    site's, so its content policy allows the import)."""
    src = page.locator('script[src*="quantity.js"]').get_attribute("src")
    return page.evaluate(
        "async ([src, arg]) => { const q = await import(src); return ("
        + body
        + ")(q, arg); }",
        [src, arg],
    )


def test_a_typed_number_is_read_however_it_is_written(page):
    _open(page, 1)
    want = {
        "14000": 14000,
        "14 000": 14000,
        "14,000": 14000,
        "1,4": 1.4,
        "1.4e4": 14000,
        "1.4 x 10^4": 14000,
        "1.4 × 10⁴": 14000,
        "1.4*10^(4)": 14000,
        "2.2 × 10⁻³": 0.0022,
        ".5": 0.5,
        "530/380": None,
        "1.4.2": None,
        "1.4 N": None,
    }
    body = (
        "(q, texts) => texts.map(t => { const n = q.readNumber(t);"
        " return n && Number(`${n[0]}e${n[1]}`); })"
    )
    assert dict(zip(want, _in_page(page, body, list(want)))) == want


def test_the_page_marks_as_the_engine_does(page):
    """Random answers near the limits, for many variants, by both rules."""
    _open(page, 1)
    rng = random.Random(7)
    problem = _problem()
    engine = Engine(registry=InMemoryRegistry({problem.id: problem}))
    cases, want = [], []
    for seed in range(40):
        params = engine.instantiate(problem.id, seed=seed).params
        item = Quantity.of(params, problem.verifier_spec, "pressure")
        chain = build_verifier_chain(problem.verifier_spec, params)
        rule = {
            "ranges": dict(item.ranges),
            "marks": 2,
            "figures": 1,
            "shift": 12,
        }
        for unit in (*item.units, None):
            low, high, _ = rng.choice(list(rule["ranges"].values()))
            for text in (low, high, f"{float(low) * rng.uniform(0.9, 1.15):.4g}"):
                number = f"{float(text):f}"
                step = SubmittedStep(value={"number": number, "unit": unit})
                rating = chain.rate(SolutionAttempt(steps=[step]))
                cases.append([number, unit, rule])
                want.append(rating.marks_awarded)
    body = "(q, cases) => cases.map(([n, u, r]) => q.marksFor(q.readNumber(n), u, r))"
    got = _in_page(page, body, json.loads(json.dumps(cases)))
    assert got == want
    assert set(want) == {0, 1, 2}


def _problem():
    from content.problems.pressure_area_cm2 import pressure_area_cm2

    return pressure_area_cm2


def test_on_paper_it_leaves_room_to_work_and_a_blank_for_each(page):
    _open(page, 2)
    page.emulate_media(media="print")
    expect(page.locator(".work-space")).to_be_visible()
    expect(page.locator(".qty-line > .qty-gap")).to_be_visible()
    expect(page.locator(".qty-print")).to_be_visible()
    expect(page.locator(".qty-number")).to_be_hidden()
    expect(_unit(page, "Pa")).to_be_hidden()


def test_a_step_of_another_kind_is_refused():
    with pytest.raises(QuantityLayoutError):
        Quantity.of({"a": 1}, {"kind": "rounded_equality"}, "pressure")
