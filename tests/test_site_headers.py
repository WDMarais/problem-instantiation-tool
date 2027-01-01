"""The headers every reply carries (demo/headers.py): what they allow, that a crash
has them too, and that the pages still work with the policy enforced, checked in a
browser that is sent the real headers. (The other browser tests serve pages without
them, so only these would notice a script the policy stops.)
"""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

import demo.app as app_module
from content.renderers.katex_static import _deno_bin
from demo.app import SITE_HOST, app
from demo.headers import NoInlineScriptError, script_hashes
from worksheets.generate import _chrome_slot

client = TestClient(app)
site = TestClient(app, base_url=f"https://{SITE_HOST}", follow_redirects=False)

PAPER = "/paper/2025_mj_p1?seed=7"
CLASS_PRINT = "/print/paper/2025_mj_p1?seed=7&count=1"
PAGES = (
    "/",
    "/home",
    "/help",
    "/news",
    "/teachers",
    "/me",
    "/settings",
    "/sheet/linear_balance?seed=7",
    PAPER,
    "/classset/sheet/linear_balance?seed=7",
    CLASS_PRINT,
    "/srs/simulated?day=0",
    "/check/algebra",
    "/check/algebra/result?r=1-1101010",
    "/api/guide",
)


def _have_deno() -> bool:
    try:
        _deno_bin()
    except RuntimeError:
        return False
    return True


needs_deno = pytest.mark.skipif(not _have_deno(), reason="needs Deno (KaTeX)")


def _directives(response) -> dict[str, list[str]]:
    parts = (d.split() for d in response.headers["content-security-policy"].split(";"))
    return {name: sources for name, *sources in parts}


# ── what is sent ──────────────────────────────────────────────────────────────


@pytest.mark.parametrize("path", ["/healthz", "/nope", "/static/demo.css", "/api/nope"])
def test_the_policy_lets_in_no_script_but_ours(path):
    policy = _directives(client.get(path))
    assert policy["default-src"] == ["'self'"]
    script = policy["script-src"]
    assert script[0] == "'self'"
    assert all(re.fullmatch(r"'sha256-[\w+/]{43}='", s) for s in script[1:]), script
    assert policy["object-src"] == policy["base-uri"] == ["'none'"]
    assert policy["frame-ancestors"] == policy["form-action"] == ["'self'"]


def test_a_crash_carries_the_headers_and_says_nothing_of_itself(monkeypatch):
    def boom():
        raise RuntimeError("internals at /srv/pit")

    monkeypatch.setattr(app_module, "_menu_html", boom)
    r = TestClient(app, raise_server_exceptions=False).get("/")
    assert r.status_code == 500
    assert r.text == "Internal Server Error"
    fine = client.get("/healthz").headers
    for name in (
        "content-security-policy",
        "x-content-type-options",
        "x-frame-options",
        "referrer-policy",
        "x-robots-tag",
    ):
        assert r.headers[name] == fine[name], name


@pytest.mark.parametrize(
    "path", ["/healthz", "/robots.txt", "/static/home.css", "/help"]
)
def test_only_the_landing_page_may_be_indexed_on_the_bare_domain(path):
    assert site.get(path).headers["x-robots-tag"] == "noindex, nofollow"


def test_a_source_whose_script_has_moved_is_an_error():
    with pytest.raises(NoInlineScriptError):
        script_hashes('<script src="/static/x.js"></script>')


@needs_deno
@pytest.mark.parametrize("path", PAGES)
def test_every_inline_script_on_a_page_is_one_the_policy_names(path):
    page = client.get(path)
    assert page.status_code == 200
    allowed = _directives(page)["script-src"]
    if "<script>" in page.text:
        assert set(script_hashes(page.text)) <= set(allowed)
    # an on...= attribute is an inline script too, and no hash here covers one
    assert not re.search(r"<[a-z][^<>]*\son[a-z]+=", page.text)


# ── in a browser ──────────────────────────────────────────────────────────────

ORIGIN = "http://pit.test"


def _serve(route):
    asked = route.request
    got = client.request(
        asked.method, asked.url.removeprefix(ORIGIN), content=asked.post_data_buffer
    )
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
def page(browser):
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    context.route(f"{ORIGIN}/**", _serve)
    context.add_init_script(
        "window.stopped = []; window.printed = 0;"
        "window.print = () => { window.printed += 1; };"
        "document.addEventListener('securitypolicyviolation', e =>"
        "  window.stopped.push(e.violatedDirective + ' ' + e.blockedURI));"
    )
    yield context.new_page()
    context.close()


@needs_deno
def test_the_policy_is_enforced_in_this_browser(page):
    # so that "nothing was stopped" below means something
    page.goto(f"{ORIGIN}/help")
    page.evaluate(
        "new Promise(stopped => {"
        "  document.addEventListener('securitypolicyviolation', stopped);"
        "  document.body.insertAdjacentHTML('beforeend',"
        "    '<img src=/static/nope.png onerror=\"window.injected = 1\">');"
        "  setTimeout(stopped, 5000);"
        "}).then(() => null)"
    )
    assert page.evaluate("window.stopped.length") == 1
    assert page.evaluate("window.injected") is None


@needs_deno
@pytest.mark.parametrize("path", PAGES)
def test_the_policy_stops_nothing_a_page_needs(page, path):
    page.goto(ORIGIN + path, wait_until="networkidle")
    for frame in page.frames:  # the viewer's paper is in a frame
        assert frame.evaluate("window.stopped") == [], frame.url


@needs_deno
def test_a_papers_tabs_and_theme_work_under_the_policy(page):
    page.goto(ORIGIN + PAPER, wait_until="networkidle")
    assert page.evaluate("document.body.classList.contains('tabbed')")
    page.click(".pit-theme")
    picked = page.evaluate("document.documentElement.dataset.theme")
    page.reload()
    assert page.evaluate("document.documentElement.dataset.theme") == picked


@needs_deno
def test_a_class_prints_button_prints(page):
    page.goto(ORIGIN + CLASS_PRINT, wait_until="networkidle")
    page.click(".print-bar button")
    assert page.evaluate("window.printed") == 1
