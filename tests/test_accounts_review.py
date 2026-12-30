"""Findings of the run 12 security review (board: accounts-security-review.md).

Each test states the safe behaviour and fails today. When a finding is fixed its test
passes, which a strict xfail reports as a failure: then drop its mark, or move the test
beside the others for that page.
"""

from __future__ import annotations

import pytest

from accounts import limits
from accounts.errors import LinkSpentError, TooManyMailsError
from accounts.store import HOUR
from accounts.wording import ADULT_CONSENT_NOW, CONSENT_NOW
from tests.test_accounts_pages import Browser, _family, _tutor, site  # noqa: F401


def finding(number: int):
    return pytest.mark.xfail(
        strict=True, raises=AssertionError, reason=f"accounts-security-review S{number}"
    )


def _sent_to(site, address: str) -> int:  # noqa: F811
    return sum(m["To"] == address for m in site.mails())


@finding(1)
def test_the_consent_page_names_the_address_it_will_log_in(site):  # noqa: F811
    """Someone can ask with their own address and pass the link on to a real parent,
    whose yes then makes the profile under the sender's account."""
    asker = Browser(site)
    asker.get("/me/save")
    asker.post("/me/save", email="attacker@x.org")
    victim = Browser(site)
    page = victim.open_link(site.last_link("attacker@x.org")).text
    victim.post("/me/confirm", nickname="Sam", student="child@x.org", agree="yes")
    assert "attacker@x.org" in victim.page.text  # whose account it now is
    assert "attacker@x.org" in page


@finding(2)
def test_a_stale_login_cannot_mint_a_fresh_one_by_changing_the_student(site):  # noqa: F811
    parent, path = _family(site)
    site.clock.at += 2 * HOUR  # the parent's phone, left logged in
    parent.get(path)
    parent.http.post(
        f"{path}/student",
        data={**parent.fields(f"{path}/student"), "email": "thief@x.org"},
    )
    if not _sent_to(site, "thief@x.org"):
        return
    thief = Browser(site)
    thief.open_link(site.last_link("thief@x.org"))
    thief.post("/me/enter")
    got = thief.http.get(f"{path}/download")
    assert "parent@x.org" not in got.text
    thief.get(path)
    thief.post(f"{path}/delete", sure="delete")
    assert "is deleted" not in thief.page.text


@finding(3)
def test_one_client_cannot_use_up_everyones_mail(site):  # noqa: F811
    store, asked = site.store, 0
    for hour in range(24):
        for i in range(60):
            try:
                store.ask_login(f"nobody{hour}.{i}@x.org", "one client")
                asked += 1
            except TooManyMailsError as e:
                if str(e) == "all":
                    assert asked < limits.ALL_PER_DAY
                break
        site.clock.at += HOUR


@finding(8)
def test_a_parent_cannot_see_whether_a_strangers_address_is_logged_in(site):  # noqa: F811
    _tutor(site)  # tutor@x.org has an account and a session; nobody@x.org has neither
    parent, path = _family(site)
    seen = []
    for address in ("tutor@x.org", "nobody@x.org"):
        parent.get(path)
        parent.post(f"{path}/student", email=address)
        seen.append(parent.page.text.partition(f"logs in as {address}")[2][:40])
    assert seen[0] == seen[1]


def _never_again(site, address: str) -> None:  # noqa: F811
    asker = Browser(site)
    asker.get("/me/save")
    asker.post("/me/save", email=address)
    b = Browser(site)
    b.open_link(site.last_link(address))
    b.post("/me/decline", never="yes")


@finding(4)
def test_never_again_holds_for_the_tutor_form(site):  # noqa: F811
    _never_again(site, "quiet@x.org")
    before = _sent_to(site, "quiet@x.org")
    anyone = Browser(site)
    anyone.get("/me/tutor")
    anyone.post("/me/tutor", email="quiet@x.org")
    assert _sent_to(site, "quiet@x.org") == before


@finding(4)
def test_never_again_holds_for_a_students_welcome(site):  # noqa: F811
    _never_again(site, "quiet@x.org")
    before = _sent_to(site, "quiet@x.org")
    parent, path = _family(site)
    parent.get(path)
    parent.post(f"{path}/student", email="quiet@x.org")
    assert _sent_to(site, "quiet@x.org") == before


@finding(5)
def test_never_again_holds_for_the_same_mailbox_with_a_tag(site):  # noqa: F811
    _never_again(site, "quiet@gmail.com")
    assert site.store.ask_parent("quiet+1@gmail.com", "c") is None


@finding(5)
def test_one_mailbox_is_counted_once_whatever_its_tag(site):  # noqa: F811
    asked = 0
    with pytest.raises(TooManyMailsError) as refused:
        for i in range(30):
            site.store.ask_parent(f"one+{i}@gmail.com", "c")
            asked += 1
    assert str(refused.value) == "confirm.address", f"{asked} mails to one mailbox"


@finding(10)
def test_a_tutor_cannot_tell_who_said_never_again(site):  # noqa: F811
    _never_again(site, "quiet@x.org")
    tutor = _tutor(site)
    shown = []
    for address in ("quiet@x.org", "new@x.org"):
        tutor.get("/me/tutor")
        tutor.post("/me/tutor/invite", email=address)
        shown.append(address in tutor.get("/me/tutor").text)
    assert shown[0] == shown[1]


@finding(7)
def test_a_student_whose_parent_agreed_cannot_also_say_they_are_18(site):  # noqa: F811
    _family(site)  # student@x.org is on a parent's profile
    token = site.store.ask_adult("student@x.org", "c")
    if token is None:
        return
    try:
        site.store.agree_for_self(token, wording=ADULT_CONSENT_NOW, nickname="Sam")
    except LinkSpentError:
        return
    raise AssertionError("one address is both a parent's student and an adult")


@finding(9)
def test_a_mistyped_student_address_does_not_show_the_parents(site):  # noqa: F811
    _, path = _family(site)
    stranger = Browser(site)
    stranger.log_in("student@x.org")
    assert "parent@x.org" not in stranger.http.get(f"{path}/download").text


@finding(3)
def test_a_parents_yes_is_kept_when_the_students_mail_is_over_the_limit(site):  # noqa: F811
    store = site.store
    token = store.ask_parent("parent@x.org", "c")
    for i in range(limits.ALL_PER_DAY - 1):
        store.ask_login(f"n{i}@x.org", f"c{i}")
    try:
        store.confirm(
            token,
            wording=CONSENT_NOW,
            nickname="Sam",
            student_email="student@x.org",
            allow_tutor=False,
        )
    except TooManyMailsError as e:
        raise AssertionError(f"the yes was refused: {e}") from None
