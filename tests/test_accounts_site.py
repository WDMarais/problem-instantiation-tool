"""The account pages on the site itself: missing unless switched on, under the site's
headers, and working in a browser that enforces them (tests/test_accounts_pages.py has
the rest)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import demo.me as me
from accounts.mail import FolderMailer
from accounts.setup import Accounts
from accounts.store import Store
from demo.app import app
from worksheets.generate import _chrome_slot

ORIGIN = "https://pit.test"


def _routes():
    out = []
    for route in me.router.routes:
        path = route.path.replace("{pid}", "x")
        out += [(m, path) for m in sorted(route.methods)]
    return out


@pytest.mark.parametrize(("method", "path"), _routes())
def test_every_page_is_missing_while_accounts_are_off(method, path, monkeypatch):
    monkeypatch.delenv("PIT_ACCOUNTS", raising=False)
    client = TestClient(app, base_url="https://testserver", follow_redirects=False)
    r = client.request(method, path)
    assert r.status_code == 404
    assert "set-cookie" not in r.headers


@pytest.fixture
def store(tmp_path, monkeypatch):
    on = Accounts(Store(tmp_path / "a.db"), FolderMailer(tmp_path / "mail"))
    monkeypatch.setattr(me, "accounts", lambda: on)
    return on.store


def test_an_emailed_link_works_in_a_browser_and_leaves_no_token_behind(store):
    playwright = pytest.importorskip("playwright.sync_api")
    token = store.ask_parent("parent@x.org", "c")
    asked, errors = [], []

    def serve(route):
        request = route.request
        asked.append(request.url)
        # the browser holds the cookies, so each request starts from none
        got = TestClient(app, base_url=ORIGIN, follow_redirects=False).request(
            request.method,
            request.url.removeprefix(ORIGIN),
            content=request.post_data_buffer,
            headers={
                k: v for k, v in request.all_headers().items() if not k.startswith(":")
            },
        )
        headers = {k: v for k, v in got.headers.items() if k != "content-length"}
        route.fulfill(status=got.status_code, body=got.content, headers=headers)

    with _chrome_slot(), playwright.sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.route(f"{ORIGIN}/**", serve)
        page.on(
            "console", lambda m: errors.append(m.text) if m.type == "error" else None
        )
        page.goto(f"{ORIGIN}/me/link#{token}")
        page.wait_for_selector("text=Yes, set it up")
        assert page.url == f"{ORIGIN}/me/link"
        browser.close()
    assert asked and not any(token in url for url in asked)
    assert errors == []
