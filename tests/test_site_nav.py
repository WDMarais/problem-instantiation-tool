"""The header nav (demo/shell.py): on every page a visitor can open, once, with the
same areas; the reader's own area marked; on the landing host leading to the tool.
In a browser it is not drawn in the tool's frame, on paper, or over a hand-out link
on a phone until More is tapped. Requests go to the app in-process.
"""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from content.renderers.katex_static import _deno_bin
from demo import checks, shell
from demo.app import PUBLIC_URL, SITE_HOST, app
from worksheets.generate import _chrome_slot

client = TestClient(app)
site = TestClient(app, base_url=f"https://{SITE_HOST}", follow_redirects=False)

AREAS = ["/", "/teachers", "/me", "/settings", "/help"]
PAPER = "/paper/2025_mj_p1?seed=7"
# each kind of page, and the area it says it is in
PAGES = {
    "/": "/",
    "/home": None,
    "/help": "/help",
    "/teachers": "/teachers",
    "/me": "/me",
    "/settings": "/settings",
    PAPER: "/",
    f"{PAPER}&memo=only": "/",
    "/sheet/linear_balance?seed=7": "/",
    "/classset/sheet/linear_balance?seed=7": "/teachers",
    "/print/paper/2025_mj_p1?seed=7&count=1": "/teachers",
    "/srs/simulated?day=0": None,
    "/check/algebra": None,
    "/check/sequences": None,
    "/check/algebra/result?r=1-1101010": None,
}


def _have_deno() -> bool:
    try:
        _deno_bin()
    except RuntimeError:
        return False
    return True


needs_deno = pytest.mark.skipif(not _have_deno(), reason="needs Deno (KaTeX)")


def _nav(page: str) -> str:
    navs = re.findall(r'<nav class="site-nav".*?</nav>', page, re.S)
    assert len(navs) == 1
    return navs[0]


@needs_deno
@pytest.mark.parametrize(("path", "area"), PAGES.items())
def test_every_page_carries_the_nav_and_says_where_it_is(path, area):
    page = client.get(path)
    assert page.status_code == 200
    nav = _nav(page.text)
    assert re.findall(r'<li><a href="([^"]+)"', nav) == AREAS
    current = re.findall(r'<a href="([^"]+)" aria-current="page"', nav)
    assert current == ([area] if area else [])


@needs_deno
def test_every_area_opens():
    for path in AREAS:
        assert client.get(path).status_code == 200, path


@needs_deno
def test_on_the_landing_host_the_nav_leads_to_the_tool_and_the_brand_stays():
    nav = _nav(site.get("/").text)
    assert re.findall(r'<li><a href="([^"]+)"', nav) == [PUBLIC_URL + a for a in AREAS]
    assert '<a class="sn-brand" href="/">' in nav


def test_a_page_of_the_site_s_own_escapes_its_title_and_versions_its_links():
    page = shell.page(
        "Yours & <mine>", '<img src="/static/preview.png">', area=shell.ME
    )
    assert "<h1>Yours &amp; &lt;mine&gt;</h1>" in page
    assert re.search(r'src="/static/preview\.png\?v=\w{10}"', page)


def test_an_unknown_area_or_a_page_without_a_body_raises():
    with pytest.raises(shell.UnknownAreaError):
        shell.nav("/nowhere")
    with pytest.raises(shell.PageHasNoBodyError):
        shell.with_nav("<p>a fragment</p>")


# ── in a browser ──────────────────────────────────────────────────────────────

ORIGIN = "http://pit.test"
LAPTOP = {"viewport": {"width": 1280, "height": 720}}
PHONE = {
    "viewport": {"width": 390, "height": 844},
    "is_mobile": True,
    "has_touch": True,
}
HANDOUT = "/?doc=paper/2025_mj_p1&seed=7"


def _serve(route):
    got = client.get(route.request.url.removeprefix(ORIGIN))
    headers = {k: v for k, v in got.headers.items() if k != "content-length"}
    route.fulfill(status=got.status_code, body=got.content, headers=headers)


@pytest.fixture(scope="module")
def browser():
    playwright = pytest.importorskip("playwright.sync_api")
    with _chrome_slot(), playwright.sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def open_page(browser):
    contexts = []

    def _open(path: str, screen: dict):
        context = browser.new_context(**screen)
        contexts.append(context)
        context.route(f"{ORIGIN}/**", _serve)
        page = context.new_page()
        page.goto(ORIGIN + path, wait_until="networkidle")
        return page

    yield _open
    for context in contexts:
        context.close()


@needs_deno
@pytest.mark.parametrize("screen", [LAPTOP, PHONE], ids=["laptop", "phone"])
def test_the_paper_in_the_tool_s_frame_draws_no_second_nav(open_page, screen):
    page = open_page("/", screen)
    assert page.locator(".site-nav").is_visible()
    assert page.frame_locator("#frame").locator(".site-nav").is_hidden()


@needs_deno
def test_the_nav_is_not_printed(open_page):
    page = open_page(PAPER, LAPTOP)
    assert page.locator(".site-nav").is_visible()
    page.emulate_media(media="print")
    assert page.locator(".site-nav").is_hidden()


@needs_deno
def test_a_hand_out_link_on_a_phone_keeps_the_nav_behind_more(open_page):
    # the paper has the whole screen; on a laptop there is room for both
    page = open_page(HANDOUT, PHONE)
    assert page.locator(".site-nav").is_hidden()
    page.click("#more")
    assert page.locator(".site-nav").is_visible()
    assert open_page(HANDOUT, LAPTOP).locator(".site-nav").is_visible()


@needs_deno
def test_a_paper_and_a_class_set_with_the_nav_fit_a_phone(open_page):
    for path in (PAPER, "/classset/sheet/linear_balance?seed=7", "/check/algebra"):
        page = open_page(path, PHONE)
        assert page.evaluate("document.documentElement.scrollWidth") == 390, path
        box = page.locator(".site-nav").bounding_box()
        assert (box["x"], box["y"], box["width"]) == (0, 0, 390), path


# ── the class controls, on the teachers' page only ────────────────────────────

CLASS_CONTROLS = ['data-view="class"', 'id="bulk"', "/static/handout.js"]


@needs_deno
def test_the_class_controls_are_on_the_teachers_page_and_not_the_reader_s():
    reader, teacher = client.get("/").text, client.get("/teachers").text
    for control in CLASS_CONTROLS:
        assert control in teacher and control not in reader, control
    for page in (reader, teacher):
        # each has the papers, one heading, and none of the template's marks
        assert 'data-doc="paper/2025_mj_p1"' in page
        assert page.count("<h1>") == 1
        assert not re.search(r"<!--/?(students|teachers)-->", page)
    assert 'href="/teachers"' in reader.partition("<main")[0].partition("</nav>")[2]


@needs_deno
def test_an_old_class_set_link_opens_on_the_teachers_page():
    old = "/?doc=paper/2025_mj_p1&seed=7&view=class"
    r = client.get(old, follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"] == f"/teachers{old[1:]}"


@needs_deno
def test_handing_out_links_each_student_to_the_reader_s_page(open_page):
    page = open_page("/teachers?doc=paper/2025_mj_p1&seed=9998", LAPTOP)
    page.click("#bulk-open")
    page.fill("#bulk-count", "3")
    page.press("#bulk-count", "Tab")
    links = re.findall(r"http\S+", page.input_value("#bulk-list"))
    # down the class list, wrapping past the last ID
    assert links == [
        f"{ORIGIN}/?doc=paper/2025_mj_p1&seed={s}" for s in (9998, 9999, 1)
    ]


@needs_deno
def test_a_class_set_opens_in_the_teachers_viewer(open_page):
    page = open_page("/teachers?doc=paper/2025_mj_p1&seed=7&view=class", LAPTOP)
    assert page.locator('[data-view="class"]').get_attribute("aria-pressed") == "true"
    assert "/classset/paper/2025_mj_p1?seed=7" in page.locator("#frame").get_attribute(
        "src"
    )


# ── light or dark, set once for every page ────────────────────────────────────

_GROUND = "getComputedStyle(document.body).backgroundColor"
THEMED = ["/", "/teachers", "/home", "/news", "/help", "/me", "/settings", PAPER]
THEMED += [
    "/classset/sheet/linear_balance?seed=7",
    "/check/algebra",
    "/check/sequences",
]
THEMED += ["/srs/simulated?day=0"]


def _is_dark(page) -> bool:
    red, green, blue = map(int, re.findall(r"\d+", page.evaluate(_GROUND))[:3])
    return red + green + blue < 3 * 64


@needs_deno
def test_the_theme_set_in_settings_holds_on_every_page_until_it_is_unset(open_page):
    page = open_page("/settings", LAPTOP)
    assert page.locator('input[value=""]').is_checked()
    page.get_by_label("Dark", exact=True).check()
    assert _is_dark(page)
    for path in THEMED:
        page.goto(ORIGIN + path)
        assert _is_dark(page), path
    page.goto(ORIGIN + "/settings")
    assert page.get_by_label("Dark", exact=True).is_checked()
    page.get_by_label("The same as this device").check()
    page.goto(ORIGIN + PAPER)
    assert not _is_dark(page)
    assert page.evaluate("localStorage.getItem('pit-theme')") is None


@needs_deno
def test_light_set_in_settings_wins_over_a_dark_device(open_page):
    page = open_page("/settings", {**LAPTOP, "color_scheme": "dark"})
    assert _is_dark(page)
    page.get_by_label("Light", exact=True).check()
    for path in THEMED:
        page.goto(ORIGIN + path)
        assert not _is_dark(page), path


@needs_deno
def test_a_dark_page_prints_light(open_page):
    page = open_page("/help", {**LAPTOP, "color_scheme": "dark"})
    page.emulate_media(media="print", color_scheme="dark")
    assert not _is_dark(page)


# ── the checks, listed on /me once the user says so ───────────────────────────


def test_visitors_see_the_open_checks_and_nothing_unlisted(monkeypatch):
    monkeypatch.setattr(app.state, "drafts", False)
    page = client.get("/me").text
    assert 'href="/check/algebra"' in page
    assert 'href="/check/sequences"' in page
    for entry in checks.CHECKS + checks.DRAFT_PAGES:
        assert (f'href="{entry.path}"' in page) == entry.listed, entry.path


def test_an_unlisted_check_is_linked_only_where_drafts_are_on(monkeypatch):
    entry = checks.Entry("/check/x", "A check", "Short.")
    assert checks.checks_html(drafts=False, checks=(entry,)) == ""
    assert 'href="/check/x"' in checks.checks_html(drafts=True, checks=(entry,))
    monkeypatch.setattr(app.state, "drafts", True)
    with_drafts = client.get("/me").text
    for entry in checks.CHECKS + checks.DRAFT_PAGES:
        assert f'href="{entry.path}"' in with_drafts


def test_a_listed_check_is_linked_for_everyone():
    entry = checks.Entry("/check/x", "A <check>", "Short.", listed=True)
    shown = checks.checks_html(drafts=False, checks=(entry,))
    assert '<a href="/check/x">A &lt;check&gt;</a>' in shown
    assert "Drafts" not in shown


@needs_deno
def test_every_check_and_draft_page_listed_opens(monkeypatch):
    monkeypatch.setattr("demo.app.DRAFTS", True)
    for entry in checks.CHECKS + checks.DRAFT_PAGES:
        assert client.get(entry.path).status_code == 200, entry.path
