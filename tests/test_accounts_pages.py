"""The account pages (demo/me.py): off by default, the whole path from a student's
request to a parent's yes and a saved result, and what a hostile request gets.

These run on an app with only the account pages, which starts in a second; importing
the whole site takes twenty. tests/test_accounts_site.py checks the pages on the site.
"""

from __future__ import annotations

import email
import html
import logging
import re
import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import demo.me as me
from accounts.mail import FolderMailer
from accounts.setup import Accounts
from accounts.store import CODE_LETTERS, DAY, HOUR, UNUSED, WARNING, Store
from demo import shell

app = FastAPI()
app.include_router(me.router)

BASE = "https://testserver"
RECORD = {
    "skill": "node:solve.zero_product",
    "result": "passed",
    "date": "2026-12-29",
    "how": "checked",
    "from": "check/sequences/417",
}


class Clock:
    at = 1_798_531_200  # 2026-12-29 08:00 UTC

    def __call__(self) -> float:
        return self.at


class Site:
    """The app with accounts on, and the mail it "sent"."""

    def __init__(self, folder) -> None:
        self.clock = Clock()
        self.store = Store(folder / "accounts.db", self.clock)
        self.folder = folder / "mail"
        self.accounts = Accounts(self.store, FolderMailer(self.folder))

    def mails(self):
        found = sorted(self.folder.glob("*.eml")) if self.folder.exists() else []
        return [email.message_from_bytes(p.read_bytes()) for p in found]

    def last_link(self, to: str) -> str:
        """The token in the last mail, which must be to *to*."""
        last = self.mails()[-1]
        assert last["To"] == to
        text = last.get_payload(decode=True).decode()
        return re.search(rf"{BASE}/me/link#(\S+)", text)[1]


class Browser:
    """One person's browser: it follows a page's own form, hidden fields and all."""

    def __init__(self, site) -> None:
        self.site = site
        self.http = TestClient(app, base_url=BASE)
        self.page = None

    def get(self, path, status=200):
        self.page = self.http.get(path)
        assert self.page.status_code == status, self.page.text
        return self.page

    def fields(self, action):
        form = re.search(
            rf'<form method="post" action="{re.escape(action)}".*?</form>',
            self.page.text,
            re.DOTALL,
        )
        assert form, f"no form to {action}"
        hidden = re.findall(r'type="hidden" name="(\w+)" value="([^"]*)"', form[0])
        return {n: html.unescape(v) for n, v in hidden}

    def post(self, action, status=200, **typed):
        self.page = self.http.post(action, data={**self.fields(action), **typed})
        assert self.page.status_code == status, self.page.text
        return self.page

    def open_link(self, token):
        self.get("/me/link")
        return self.post("/me/link", token=token)

    def log_in(self, address):
        self.get("/me/login")
        self.post("/me/login", email=address)
        self.open_link(self.site.last_link(address))
        return self.post("/me/enter")


@pytest.fixture
def site(tmp_path, monkeypatch):
    s = Site(tmp_path)
    monkeypatch.setattr(me, "accounts", lambda: s.accounts)
    return s


def _family(site, tutor=None):
    """A parent's browser on their account page, and the profile's path."""
    if tutor is None:
        child = Browser(site)
        child.get("/me/save")
        child.post("/me/save", email="parent@x.org")
    else:
        tutor.get("/me/tutor")
        tutor.post("/me/tutor/invite", email="parent@x.org")
    parent = Browser(site)
    parent.open_link(site.last_link("parent@x.org"))
    ticks = {"tutor": "yes"} if tutor else {}
    parent.post(
        "/me/confirm", nickname="Sam", student="student@x.org", agree="yes", **ticks
    )
    path = re.search(r'href="(/me/profile/[^"]+)"', parent.page.text)[1]
    return parent, path


def _tutor(site):
    tutor = Browser(site)
    tutor.get("/me/tutor")
    tutor.post("/me/tutor", email="tutor@x.org")
    tutor.open_link(site.last_link("tutor@x.org"))
    tutor.post("/me/enter")
    tutor.post("/me/tutor/terms", agree="yes")
    return tutor


def _routes():
    out = []
    for route in me.router.routes:
        path = route.path.replace("{pid}", "x")
        out += [(m, path) for m in sorted(route.methods)]
    return out


# ── the whole path ────────────────────────────────────────────────────────────


def test_from_a_students_request_to_a_saved_result(site):
    parent, path = _family(site)
    assert "Sam" in parent.page.text

    student = Browser(site)
    student.open_link(site.last_link("student@x.org"))
    student.post("/me/enter")
    assert student.http.get("/me/sync").status_code == 409  # not chosen yet
    student.get(path)
    student.post(f"{path}/device")
    begun = student.http.get("/me/sync").json()
    assert begun["results"] == []
    saved = student.http.post(
        "/me/sync",
        json={"put": [RECORD], "removed": []},
        headers={"X-Pit-Csrf": begun["csrf"]},
    )
    assert saved.json() == {"results": [RECORD]}
    assert "node:solve.zero_product" in parent.get(path).text

    data = parent.http.get(f"{path}/download").json()
    assert data["results"] == [RECORD]
    [agreed] = data["agreements"]
    assert agreed["by"] == "parent@x.org"
    assert data["agreement_texts"][agreed["wording"]]

    parent.post(f"{path}/delete", status=422, sure="no")
    parent.get(path)
    parent.post(f"{path}/delete", sure="delete")
    student.get(path)  # sent to log in, like anyone else
    assert student.page.url.path == "/me/login"


def test_a_student_gives_both_addresses_and_the_parent_only_says_yes(site):
    child = Browser(site)
    child.get("/me/save")
    child.post("/me/save", email="parent@x.org", student="Student@x.org")
    [asked] = site.mails()  # the student hears nothing before the yes
    assert asked["To"] == "parent@x.org"
    assert "student@x.org" not in asked.get_payload(decode=True).decode()
    parent = Browser(site)
    page = parent.open_link(site.last_link("parent@x.org")).text
    assert 'name="student" value="student@x.org"' in page
    parent.post("/me/confirm", nickname="Sam", student="student@x.org", agree="yes")
    child.open_link(site.last_link("student@x.org"))
    assert "Sam" in child.post("/me/enter").text


def test_one_address_for_student_and_parent_is_refused(site):
    child = Browser(site)
    child.get("/me/save")
    child.post("/me/save", status=422, email="p@x.org", student="P@x.org ")
    assert site.mails() == []


def test_a_tutor_sees_a_student_once_the_parent_ticks_and_until_removed(site):
    tutor = _tutor(site)
    parent, path = _family(site, tutor)
    assert "tutor@x.org" in parent.get(path).text
    seen = tutor.get(path).text
    assert "Sam" in seen and "student@x.org" not in seen and "parent@x.org" not in seen
    assert "download" not in seen and "/delete" not in seen
    parent.post(f"{path}/tutor/remove")
    tutor.get(path, status=404)


def _adult(site):
    b = Browser(site)
    b.get("/me/save")
    b.post("/me/adult", email="adult@x.org", adult="yes")
    b.open_link(site.last_link("adult@x.org"))
    assert "adult@x.org" in b.page.text and "I am 18 or older" in b.page.text
    b.post("/me/adult/agree", nickname="Ann", agree="yes")
    return b, re.search(r'href="(/me/profile/[^"]+)"', b.page.text)[1]


def test_a_student_of_18_signs_up_without_a_parent(site):
    b, path = _adult(site)
    assert "This is yours" in b.get(path).text
    held = b.get(f"{path}/download").json()
    assert held["parent"] is None
    [wording] = held["agreement_texts"].values()
    assert wording[0].startswith("I am 18 or older")


def test_signing_up_alone_needs_the_tick_that_says_18(site):
    b = Browser(site)
    b.get("/me/save")
    b.post("/me/adult", 422, email="adult@x.org")
    assert site.mails() == []


def test_a_student_of_18_lets_a_tutor_in_from_the_invitation(site):
    b, path = _adult(site)
    tutor = _tutor(site)
    tutor.get("/me/tutor")
    tutor.post("/me/tutor/invite", email="adult@x.org")
    tutor.get(path, 404)
    b.open_link(site.last_link("adult@x.org"))
    b.post("/me/adult/tutor")
    assert "Ann" in tutor.get(path).text


def test_the_family_is_warned_before_an_unused_profile_goes(site, monkeypatch):
    _family(site)
    before = len(site.mails())
    site.clock.at += UNUSED - WARNING
    send = site.accounts.mailer.send

    def fail(mail):
        raise OSError("no route")

    monkeypatch.setattr(site.accounts.mailer, "send", fail)
    me._warn_unused(site.accounts)
    monkeypatch.setattr(site.accounts.mailer, "send", send)
    me._warn_unused(site.accounts)  # the round that failed didn't count
    me._warn_unused(site.accounts)
    warned = site.mails()[before:]
    assert sorted(m["To"] for m in warned) == ["parent@x.org", "student@x.org"]
    assert "Sam" not in warned[0].get_payload(decode=True).decode()


def test_links_lead_to_the_sites_own_address_when_it_is_set(site):
    site.accounts = Accounts(site.store, site.accounts.mailer, "https://ours.example")
    b = Browser(site)
    b.get("/me/save")
    b.http.post(
        "/me/save",
        data={**b.fields("/me/save"), "email": "parent@x.org"},
        headers={"Host": "evil.example"},
    )
    text = site.mails()[-1].get_payload(decode=True).decode()
    assert "https://ours.example/me/link#" in text and "evil" not in text


def test_a_parent_says_no(site):
    child = Browser(site)
    child.get("/me/save")
    child.post("/me/save", email="parent@x.org")
    token = site.last_link("parent@x.org")
    parent = Browser(site)
    parent.open_link(token)
    parent.post("/me/decline", never="yes")
    child.get("/me/save")
    child.post("/me/save", email="parent@x.org")
    assert len(site.mails()) == 1
    parent.get("/me/link")
    parent.post("/me/link", status=410, token=token)


def test_the_agreement_needs_its_tick(site):
    child = Browser(site)
    child.get("/me/save")
    child.post("/me/save", email="parent@x.org")
    parent = Browser(site)
    parent.open_link(site.last_link("parent@x.org"))
    parent.post("/me/confirm", status=422, nickname="Sam")


def test_the_login_page_says_the_same_for_an_address_it_does_not_know(site):
    _family(site)
    b = Browser(site)
    replies = []
    for address in ("parent@x.org", "nobody@x.org"):
        b.get("/me/login")
        replies.append(b.post("/me/login", email=address).text)
    assert replies[0] == replies[1]
    assert [m["To"] for m in site.mails()].count("nobody@x.org") == 0


def _code_in_last_mail(site):
    text = site.mails()[-1].get_payload(decode=True).decode()
    return re.search(rf"^[{CODE_LETTERS}]{{6}}$", text, re.MULTILINE)[0]


def test_the_code_in_the_mail_logs_in_the_browser_that_asked(site):
    _family(site)
    school = Browser(site)
    school.get("/me/login")
    school.post("/me/login", email="student@x.org")
    code = _code_in_last_mail(site)
    other = Browser(site)
    other.get("/me/login")
    other.post("/me/login", email="nobody@x.org")
    refused = other.post("/me/code", status=422, code=code).text
    # the page can be tried again, and says the same whether or not a mail went out
    school.post("/me/code", status=422, code="wrong")
    unsigned = [re.sub(r'value="\w+"', "", t) for t in (refused, school.page.text)]
    assert unsigned[0] == unsigned[1]
    assert "Sam" in school.post("/me/code", code=code.lower()).text


def test_a_tutor_and_someone_logged_in_can_use_a_code(site):
    tutor = Browser(site)
    tutor.get("/me/tutor")
    tutor.post("/me/tutor", email="tutor@x.org")
    tutor.post("/me/code", code=_code_in_last_mail(site))
    assert "Terms for tutors" in tutor.page.text
    # logging in afresh, to download or delete
    before = tutor.http.cookies[me.SESSION_COOKIE]
    tutor.get("/me/login")
    tutor.post("/me/login", email="tutor@x.org")
    tutor.post("/me/code", code=_code_in_last_mail(site))
    assert tutor.page.url.path == "/me/account"
    assert tutor.http.cookies[me.SESSION_COOKIE] != before
    assert site.store.session(before) is None


def test_no_mail_repeats_what_someone_typed(site):
    tutor = _tutor(site)
    _family(site, tutor)
    for m in site.mails():
        text = m.get_payload(decode=True).decode()
        assert "Sam" not in text and "tutor@x.org" not in text


# ── cookies, tokens and other sites ───────────────────────────────────────────


def test_the_session_cookie_is_shut_to_scripts_and_other_sites(site):
    parent = Browser(site)
    _family(site)
    parent.get("/me/login")
    parent.post("/me/login", email="parent@x.org")
    parent.open_link(site.last_link("parent@x.org"))
    r = parent.http.post(
        "/me/enter", data=parent.fields("/me/enter"), follow_redirects=False
    )
    cookie = next(
        c for c in r.headers.get_list("set-cookie") if c.startswith(me.SESSION_COOKIE)
    )
    assert me.SESSION_COOKIE.startswith("__Host-")
    for part in ("HttpOnly", "Secure", "SameSite=lax", "Path=/"):
        assert part in cookie
    assert "Domain" not in cookie


def _posts():
    return [p for m, p in _routes() if m == "POST"]


@pytest.mark.parametrize("path", _posts())
def test_every_post_needs_this_pages_token(site, path):
    parent, profile = _family(site)
    path = path.replace("/me/profile/x", profile)
    if path == "/me/sync":
        parent.get(profile)
        parent.post(f"{profile}/device")
    csrf = parent.get("/me/account").text
    csrf = re.search(r'name="csrf" value="(\w+)"', csrf)[1]
    everything = {
        "email": "x@x.org",
        "token": "t",
        "sure": "delete",
        "agree": "yes",
        "tutor": "1",
    }
    before = site.store.path.read_bytes()
    for sent, headers in (
        ({}, {}),
        ({"csrf": "0" * 64}, {"X-Pit-Csrf": "0" * 64}),
        ({"csrf": "\u00e9"}, {}),
        (
            {"csrf": csrf},
            {"X-Pit-Csrf": csrf, "Origin": "https://evil.example"},
        ),
        ({"csrf": csrf}, {"X-Pit-Csrf": csrf, "Origin": "null"}),
    ):
        r = parent.http.post(path, data={**everything, **sent}, headers=headers)
        assert r.status_code == 403, (sent, headers)
    assert site.store.path.read_bytes() == before


def test_one_browsers_token_is_no_use_in_another(site):
    a, b = Browser(site), Browser(site)
    a.get("/me/login")
    b.get("/me/login")
    r = b.http.post(
        "/me/login", data={**a.fields("/me/login"), "email": "parent@x.org"}
    )
    assert r.status_code == 403


def test_opening_a_link_shows_whose_it_is_before_logging_in(site):
    _family(site)
    b = Browser(site)
    b.get("/me/login")
    b.post("/me/login", email="parent@x.org")
    assert "parent@x.org" in b.open_link(site.last_link("parent@x.org")).text
    assert me.SESSION_COOKIE not in b.http.cookies


# ── what a stale login may not do ─────────────────────────────────────────────


def test_downloading_and_deleting_need_a_recent_login(site):
    parent, path = _family(site)
    parent.get(path)
    site.clock.at += HOUR
    for r in (
        parent.http.get(f"{path}/download"),
        parent.http.post(
            f"{path}/delete", data={**parent.fields(f"{path}/delete"), "sure": "delete"}
        ),
    ):
        assert r.url.path == "/me/login" and "last hour" in r.text
    parent.get(path)
    parent.log_in("parent@x.org")
    parent.get(path)
    parent.post(f"{path}/delete", sure="delete")


def test_a_nickname_can_be_corrected(site):
    parent, path = _family(site)
    parent.get(path)
    parent.post(f"{path}/rename", nickname="Alex")
    assert "<h1>Alex</h1>" in parent.page.text


def test_what_is_past_its_time_goes_without_anyone_asking(site):
    site.store.ask_parent("parent@x.org", "c")
    site.clock.at += 8 * DAY
    site_app = FastAPI(lifespan=lambda _app: me.purging())
    with TestClient(site_app):
        end = time.monotonic() + 10
        while b"parent@x.org" in site.store.path.read_bytes():
            assert time.monotonic() < end, "still there"
            time.sleep(0.02)


def test_someone_elses_profile_reads_like_one_that_is_not_there(site):
    _, path = _family(site)
    other = _tutor(site)
    theirs = other.get(path, status=404).text
    assert theirs == other.get("/me/profile/nope", status=404).text


# ── what is sent ──────────────────────────────────────────────────────────────


def test_no_page_is_kept_or_runs_an_inline_script(site):
    parent, path = _family(site)
    for at in (
        "/me/login",
        "/me/link",
        "/me/save",
        "/me/tutor",
        "/me/account",
        path,
        f"{path}/download",
        "/me/sync",
        "/me/profile/nope",
    ):
        r = parent.http.get(at)
        assert r.headers["cache-control"] == "no-store", at
        inline = re.findall(r"<script>.*?</script>", r.text)
        assert set(inline) <= {shell.THEME_PICKED, shell.FRAMED}
        assert not re.search(r"<[a-z][^<>]*\son[a-z]+=", r.text)


def test_a_nickname_is_shown_as_text(site):
    child = Browser(site)
    child.get("/me/save")
    child.post("/me/save", email="parent@x.org")
    parent = Browser(site)
    parent.open_link(site.last_link("parent@x.org"))
    parent.post("/me/confirm", nickname="<img src=x>", agree="yes")
    assert "<img" not in parent.page.text and "&lt;img" in parent.page.text


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"[" * 100_000,
        b"\xff",
        b"[]",
        b'{"put": []}',
        b'{"put": {}, "removed": []}',
        b'{"put": [NaN], "removed": []}',
        b'{"put": [], "removed": [], "profile": "x"}',
        b'{"put": [' + b"1," * 1000 + b'1], "removed": []}',
        b'{"put": [' + b"9" * 5000 + b'], "removed": []}',
    ],
)
def test_a_sync_that_is_not_in_shape_is_refused(site, raw):
    parent, path = _family(site)
    parent.get(path)
    parent.post(f"{path}/device")
    csrf = parent.http.get("/me/sync").json()["csrf"]
    r = parent.http.post("/me/sync", content=raw, headers={"X-Pit-Csrf": csrf})
    assert r.status_code == 422


def test_a_body_past_the_limit_is_refused(site):
    b = Browser(site)
    b.get("/me/login")
    r = b.http.post("/me/login", content=b"x" * (me.FORM_LIMIT + 1))
    assert r.status_code == 413


def test_a_mail_that_fails_is_logged_without_the_address(site, monkeypatch, caplog):
    def fail(mail):
        raise OSError("no route")

    monkeypatch.setattr(site.accounts.mailer, "send", fail)
    b = Browser(site)
    b.get("/me/save")
    with caplog.at_level(logging.ERROR):
        b.post("/me/save", email="parent@x.org")
    assert "was not sent" in caplog.text and "parent@x.org" not in caplog.text


def test_a_login_lasts_and_then_ends(site):
    parent, _ = _family(site)
    site.clock.at += 29 * DAY
    assert parent.get("/me/account").url.path == "/me/account"
    site.clock.at += 31 * DAY
    assert parent.get("/me/account").url.path == "/me/login"
