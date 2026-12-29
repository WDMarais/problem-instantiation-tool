"""The account pages on the site itself: missing unless switched on, under the site's
headers, and working in a browser that enforces them (tests/test_accounts_pages.py has
the rest)."""

from __future__ import annotations

import threading
import time

import pytest
import uvicorn
from fastapi.testclient import TestClient

import demo.me as me
from accounts.mail import FolderMailer
from accounts.records import record
from accounts.setup import Accounts
from accounts.store import Store
from accounts.wording import CONSENT_NOW
from demo.app import app
from worksheets.generate import _chrome_slot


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


@pytest.fixture(scope="module")
def origin():
    """The site on a real port: browsers count http://localhost as secure, and an
    intercepted request can't answer a form with a redirect."""
    server = uvicorn.Server(uvicorn.Config(app, port=0, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        assert thread.is_alive(), "the server stopped before it began"
        time.sleep(0.02)
    port = server.servers[0].sockets[0].getsockname()[1]
    yield f"http://localhost:{port}"
    server.should_exit = True
    thread.join(10)


class Browser:
    """Chromium on the site, with what it asked for and what went wrong."""

    def __init__(self, page, origin: str, store) -> None:
        self.page, self.origin, self.store = page, origin, store
        self.asked, self.errors = [], []
        page.on("request", lambda r: self.asked.append(r.url))
        page.on("console", self._heard)

    def _heard(self, message) -> None:
        if message.type == "error":
            self.errors.append(message.text)

    def go(self, path: str) -> None:
        self.page.goto(f"{self.origin}{path}")

    def log_in(self, address: str) -> None:
        self.go(f"/me/link#{self.store.ask_login(address, 'c')}")
        self.page.click("button:text-is('Log in')")
        self.page.wait_for_url("**/me/account")

    def join(self, profile: str) -> None:
        self.go(f"/me/profile/{profile}")
        self.page.click("text=Save this device's results here")
        self.saved()

    def saved(self) -> None:
        # not wait_for_function, whose eval the site's policy stops
        self.page.wait_for_selector("#sync-state:not(:text('whenever you open'))")
        state = self.page.text_content("#sync-state")
        assert state == "This device's results are saved to this profile.", self.errors

    def on_device(self) -> list[str]:
        return self.page.evaluate("pitResults.all().map(r => r.from)")


@pytest.fixture(scope="module")
def chromium():
    playwright = pytest.importorskip("playwright.sync_api")
    with _chrome_slot(), playwright.sync_playwright() as p:
        browser = p.chromium.launch()
        yield browser
        browser.close()


@pytest.fixture
def browser(chromium, origin, store):
    context = chromium.new_context()
    context.set_default_timeout(8000)
    yield Browser(context.new_page(), origin, store)
    context.close()


def _profile(store, parent: str) -> tuple[int, str]:
    """A confirmed profile: its parent's account, and its id."""
    session, _ = store.confirm(
        store.ask_parent(parent, parent),
        wording=CONSENT_NOW,
        nickname="Sam",
        student_email=None,
        allow_tutor=False,
    )
    account = store.session(session).account_id
    return account, store.profiles(account)[0].id


def _raw(source: str, result: str = "passed") -> dict:
    return {
        "skill": "node:solve.zero_product",
        "result": result,
        "date": "2026-12-29",
        "how": "checked",
        "from": source,
    }


def _held(store, account, profile) -> list[tuple[str, str]]:
    return [(r.source, r.result) for r in store.results(account, profile)]


def test_an_emailed_link_works_in_a_browser_and_leaves_no_token_behind(store, browser):
    token = store.ask_parent("parent@x.org", "c")
    browser.go(f"/me/link#{token}")
    browser.page.wait_for_selector("text=Yes, set it up")
    assert browser.page.url == f"{browser.origin}/me/link"
    assert browser.asked and not any(token in url for url in browser.asked)
    assert browser.errors == []


def test_a_device_and_its_profile_come_to_hold_the_same(store, browser):
    account, profile = _profile(store, "parent@x.org")
    browser.log_in("parent@x.org")
    page = browser.page
    browser.go(f"/me/profile/{profile}")
    page.add_script_tag(url="/static/results.js")
    page.evaluate("rs => pitResults.put(rs)", [_raw("a"), _raw("b")])
    assert _held(store, account, profile) == []  # nothing goes before it is joined
    browser.join(profile)
    assert _held(store, account, profile) == [("a", "passed"), ("b", "passed")]

    # another device removes one and adds one; this one marks one again
    store.save(
        account,
        profile,
        [record(_raw("c"), store.today())],
        [("a", "node:solve.zero_product")],
    )
    page.evaluate("r => pitResults.put([r])", _raw("b", "missed"))
    page.reload()
    browser.saved()
    assert _held(store, account, profile) == [("c", "passed"), ("b", "missed")]
    assert browser.on_device() == ["c", "b"]  # and "a" has not come back

    page.evaluate("pitResults.remove('c', 'node:solve.zero_product')")
    page.reload()
    browser.saved()
    assert _held(store, account, profile) == [("b", "missed")]
    assert browser.errors == []


def test_one_students_saved_results_never_go_to_anothers_profile(store, browser):
    account, profile = _profile(store, "one@x.org")
    other, theirs = _profile(store, "two@x.org")
    browser.log_in("one@x.org")
    page = browser.page
    browser.go(f"/me/profile/{profile}")
    page.add_script_tag(url="/static/results.js")
    page.evaluate("r => pitResults.put([r])", _raw("ones"))
    browser.join(profile)
    page.evaluate("r => pitResults.put([r])", _raw("after"))
    browser.log_in("two@x.org")
    browser.join(theirs)
    assert _held(store, other, theirs) == [("after", "passed")]
    assert browser.on_device() == ["after"]
    assert _held(store, account, profile) == [("ones", "passed")]


def test_logging_out_can_clear_the_device(store, browser):
    account, profile = _profile(store, "parent@x.org")
    browser.log_in("parent@x.org")
    page = browser.page
    browser.go(f"/me/profile/{profile}")
    page.add_script_tag(url="/static/results.js")
    page.evaluate("r => pitResults.put([r])", _raw("a"))
    browser.join(profile)
    browser.go("/me/account")
    page.check("[name=clear]")
    page.click("text=Log out")
    page.wait_for_selector("text=cleared too")
    assert browser.on_device() == []
    assert page.evaluate("localStorage.getItem('pit.synced')") is None
    assert _held(store, account, profile) == [("a", "passed")]  # the profile keeps them
