"""A paper and a class set on a phone, by touch: 390 px wide, a finger for a pointer.
Nothing scrolls sideways but a long memo line in its own box; every control on a
paper is a 44 px target, measured by where a tap lands rather than by its box; a
class set is a card per question, each answer named by its student; and print is
the printed layout, whatever the screen. Numbers only: the pages are generated.
Requests go to the app in-process.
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
PAPER = "/paper/2025_mj_p1?seed=7"
CLASS_SET = "/classset/paper/2025_mj_p1?seed=7"
PHONE = {"width": 390, "height": 844}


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


@pytest.fixture
def phone(browser):
    context = browser.new_context(viewport=PHONE, is_mobile=True, has_touch=True)
    context.route(f"{ORIGIN}/**", _serve)
    page = context.new_page()
    yield page
    context.close()


def _sideways(page) -> int:
    return page.evaluate("document.documentElement.scrollWidth - innerWidth")


# How tall a control is to a finger: its box, plus however far past its top and
# bottom a tap still lands on it (an invisible margin drawn by ::after counts).
_REACH = """(e) => {
  e.scrollIntoView({block: 'center'});
  const r = e.getBoundingClientRect(), x = r.left + r.width / 2;
  const on = y => { const h = document.elementFromPoint(x, y);
                    return h !== null && (h === e || e.contains(h)); };
  let up = 0, down = 0;
  while (up < 20 && on(r.top - up - 1)) up++;
  while (down < 20 && on(r.bottom + down + 1)) down++;
  return r.height + up + down;
}"""

# a pixel's slack for the rounding of fractional boxes
TARGET = 43


def _reach(page, selector: str) -> float:
    return page.locator(selector).first.evaluate(_REACH)


def test_a_paper_opened_on_a_phone_is_laid_out_at_its_width(phone):
    phone.goto(ORIGIN + PAPER)
    assert phone.evaluate("innerWidth") == PHONE["width"]
    assert _sideways(phone) == 0
    phone.select_option(".qnav select", "memo")
    assert _sideways(phone) == 0


def test_a_display_wider_than_a_phone_scrolls_in_its_own_box(phone):
    # a data table (an array, which maths can't wrap) wider than the column: on its
    # own it widened the whole page to 456px, and a phone shrank it all to fit
    phone.goto(ORIGIN + "/paper/2025_nov_p2?seed=1")  # Q1's table, 9 columns
    assert phone.evaluate("innerWidth") == PHONE["width"]
    assert _sideways(phone) == 0
    table = phone.locator("#q1 .slot-eq").first
    assert table.evaluate("e => e.scrollWidth > e.clientWidth")  # still all there


@pytest.mark.parametrize("width", [390, 600, 667, 780])
def test_a_true_size_drawing_shrinks_to_a_narrow_screen(browser, width):
    # 0580 P4's Q2 prints its construction to size, 146 mm wide: at 390 px the memo's
    # copy widened the page to 609 px, and at 600 px (a phone on its side) to 677 px
    context = browser.new_context(
        viewport={"width": width, "height": 700}, is_mobile=True, has_touch=True
    )
    context.route(f"{ORIGIN}/**", _serve)
    page = context.new_page()
    page.goto(ORIGIN + "/paper/0580_2025_specimen_p4?seed=1")
    for tab, figure in (
        ("q2", "#q2 .slot-graph svg"),
        ("memo", "#m2 .memo-figure svg"),
    ):
        page.select_option(".qnav select", tab)
        column = page.locator(figure).evaluate(
            "e => [e.getBoundingClientRect().right,"
            " e.parentElement.getBoundingClientRect().right]"
        )
        assert column[0] <= column[1] + 1, tab
        assert _sideways(page) == 0, tab
    context.close()


def test_a_keyboard_reaches_the_displays_that_scroll_and_only_those(phone):
    # one of Q1's displays runs past the column: a keyboard can scroll it only once
    # it takes focus, and the displays that fit add no tab stop
    phone.goto(ORIGIN + PAPER)
    stops = phone.evaluate("""[...document.querySelectorAll('.slot-eq')]
      .filter(e => e.getClientRects().length)
      .map(e => [e.scrollWidth > e.clientWidth, e.hasAttribute('tabindex')])""")
    assert any(wide for wide, _ in stops) and not all(wide for wide, _ in stops)
    assert all(wide == stop for wide, stop in stops)


@pytest.mark.parametrize(
    "control",
    [".qnav select", ".pt-start", ".q-memo-toggle", ".sm-pick button", ".pit-open"],
)
def test_a_paper_s_controls_are_44px_targets_by_touch(phone, control):
    phone.goto(ORIGIN + PAPER)
    if control == ".sm-pick button":
        phone.select_option(".qnav select", "memo")
    assert _reach(phone, control) >= TARGET


def test_with_the_clock_running_its_buttons_and_ticks_are_44px_targets(phone):
    phone.goto(ORIGIN + PAPER)
    phone.tap(".pt-start")
    for control in (".pt-btn", ".pt-tick"):
        assert _reach(phone, control) >= TARGET, control


def test_the_report_button_on_a_phone_keeps_its_name(phone):
    phone.goto(ORIGIN + PAPER)
    button = phone.locator(".pit-open")
    # small, so it hides little of the paper, and still named by its words
    assert button.bounding_box()["width"] <= 96
    assert button.evaluate("e => getComputedStyle(e, '::before').content") == (
        '"Issues?"'
    )
    assert button.evaluate("e => e.textContent") == "Something wrong here?"


def test_a_class_set_on_a_phone_is_a_card_per_question(phone):
    phone.goto(ORIGIN + CLASS_SET)
    assert _sideways(phone) == 0
    first = phone.locator("tbody tr").first
    cells = first.locator("td")
    boxes = [cells.nth(i).bounding_box() for i in range(cells.count())]
    # one under the other, the full width of the card
    assert all(a["y"] + a["height"] <= b["y"] + 1 for a, b in zip(boxes, boxes[1:]))
    names = [
        cells.nth(i).evaluate("e => getComputedStyle(e, '::before').content")
        for i in range(cells.count())
    ]
    heads = phone.locator("thead a").all_inner_texts()
    assert names == [f'"{h.removeprefix("Student ")}"' for h in heads]
    for i in range(len(heads)):
        assert _reach(phone, f"thead th:nth-child({i + 2}) a") >= TARGET


def test_a_class_set_printed_from_a_phone_is_the_printed_table(phone):
    phone.goto(ORIGIN + CLASS_SET)
    phone.emulate_media(media="print")
    assert phone.locator("table").evaluate("e => getComputedStyle(e).display") == (
        "table"
    )
    assert phone.locator("thead").evaluate("e => getComputedStyle(e).display") == (
        "table-header-group"
    )


@pytest.mark.parametrize("path", ["/", "/teachers"])
def test_the_viewer_s_toolbar_is_44px_targets_by_touch(phone, path):
    phone.goto(ORIGIN + path)
    assert _sideways(phone) == 0
    controls = phone.locator(
        ".toolbar > :is(button, a, .seed input), .choose > button,"
        " .view button, .bulk > button"
    )
    count = controls.count()
    # chooser, New variant, Print, Open, More; the teachers' also have class controls
    assert count == {"/": 5, "/teachers": 8}[path]
    for i in range(count):
        control = controls.nth(i)
        assert control.evaluate(_REACH) >= TARGET, control.inner_text()
