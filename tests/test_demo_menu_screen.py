"""The tool's menu in a browser: its papers show one exam board at a time, the open
paper's when it is one, else the board last picked (kept in this browser), and
picking a board shows its papers only. Numbers only: the menu names papers by
their sittings. Requests go to the app in-process.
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
CAMBRIDGE = "paper/0580_2025_specimen_p4"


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
def context(browser):
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    context.route(f"{ORIGIN}/**", _serve)
    yield context
    context.close()


def _open_menu(page, path: str = "/") -> None:
    page.goto(ORIGIN + path)
    page.click("#choose")


def _board(page) -> str:
    return page.eval_on_selector(
        '.boards [aria-pressed="true"]', "b => b.dataset.board"
    )


def _shown(page) -> list[str]:
    """The boards whose paper sections show, each once: Cambridge has a section per
    subject (0580, 0625)."""
    boards = page.eval_on_selector_all(
        "section.papers", "ss => ss.filter(s => !s.hidden).map(s => s.dataset.board)"
    )
    return list(dict.fromkeys(boards))


def test_the_open_paper_s_board_shows_and_only_its_papers(context):
    page = context.new_page()
    _open_menu(page)  # a bare / opens the first NSC paper
    assert _board(page) == "nsc" and _shown(page) == ["nsc"]
    assert page.locator(f'button.doc[data-doc="{CAMBRIDGE}"]').is_hidden()
    page.click('.boards button[data-board="cambridge"]')
    assert _board(page) == "cambridge" and _shown(page) == ["cambridge"]
    page.click(f'button.doc[data-doc="{CAMBRIDGE}"]')
    page.click("#choose")
    assert _board(page) == "cambridge"
    assert (
        page.locator("#chosen")
        .inner_text()
        .startswith("Cambridge 0580 · Specimen 2025 · Paper 4")
    )


def test_with_a_sheet_open_the_board_last_picked_shows(context):
    page = context.new_page()
    _open_menu(page)
    page.click('.boards button[data-board="cambridge"]')
    page.click('button.doc[data-doc^="sheet/"]')
    page.click("#choose")
    assert _board(page) == "cambridge" and _shown(page) == ["cambridge"]
    # kept in this browser, for the next visit too
    other = context.new_page()
    other.goto(ORIGIN + "/?doc=sheet/linear_balance&seed=1")
    other.click("#more")  # a link to a document opens with the header folded
    other.click("#choose")
    assert _board(other) == "cambridge"


# axe-core's automated rules over the open menu, each board shown, light and dark
axe = pytest.importorskip("axe_playwright_python.sync_playwright").Axe()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_the_open_menu_passes_axe_on_either_board(browser, scheme):
    context = browser.new_context(
        viewport={"width": 1280, "height": 800}, color_scheme=scheme
    )
    context.route(f"{ORIGIN}/**", _serve)
    page = context.new_page()
    _open_menu(page)
    for board in ("nsc", "cambridge"):
        page.click(f'.boards button[data-board="{board}"]')
        found = axe.run(page, context="#menu").response["violations"]
        got = [f"{v['id']}: {[n['target'] for n in v['nodes'][:3]]}" for v in found]
        assert got == [], board
    context.close()
