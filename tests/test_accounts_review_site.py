"""The part of the run 12 security review of accounts that needs a real browser
(tests/test_accounts_review.py has the rest, and says how these work)."""

from __future__ import annotations

from accounts.records import record
from tests.test_accounts_review import finding
from tests.test_accounts_site import (  # noqa: F401
    _held,
    _profile,
    _raw,
    browser,
    chromium,
    origin,
    store,
)


def _joined(store, browser):  # noqa: F811
    """A device joined to a profile that already holds a result from elsewhere."""
    account, profile = _profile(store, "parent@x.org")
    store.save(account, profile, [record(_raw("phone"), store.today())], [])
    browser.log_in("parent@x.org")
    browser.join(profile)
    assert browser.on_device() == ["phone"]
    return account, profile


@finding(6)
def test_clearing_the_report_does_not_empty_the_saved_profile(store, browser):  # noqa: F811
    account, profile = _joined(store, browser)
    page = browser.page
    page.on("dialog", lambda d: d.accept())
    browser.go("/me/report")
    page.click("text=Clear these results")
    page.wait_for_selector("text=Nothing to report yet")
    browser.go(f"/me/profile/{profile}")
    browser.saved()
    assert _held(store, account, profile) == [("phone", "passed")]


@finding(6)
def test_a_list_the_device_cannot_read_does_not_empty_the_profile(store, browser):  # noqa: F811
    account, profile = _joined(store, browser)
    browser.page.evaluate("localStorage.setItem('pit.results', '{\"v\": 1, \"resu')")
    browser.go(f"/me/profile/{profile}")
    browser.saved()
    assert _held(store, account, profile) == [("phone", "passed")]


@finding(12)
def test_clearing_the_device_at_logout_clears_the_marks_on_papers(store, browser):  # noqa: F811
    _joined(store, browser)
    page = browser.page
    page.evaluate("localStorage.setItem('selfmark:2024_nov_p1:26', '{\"1.1\": 2}')")
    browser.go("/me/account")
    page.check("[name=clear]")
    page.click("text=Log out")
    page.wait_for_selector("text=cleared too")
    left = page.evaluate("Object.keys(localStorage)")
    assert [k for k in left if k.startswith("selfmark:")] == []
