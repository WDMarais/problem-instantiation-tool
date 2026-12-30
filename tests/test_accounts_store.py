"""What the accounts store keeps, for how long, and who may touch it (accounts/)."""

from __future__ import annotations

import sqlite3
import stat
import threading
import traceback
from datetime import date

import pytest
from botocore.stub import Stubber

from accounts import limits, mail
from accounts.errors import (
    BadAddressError,
    BadLabelError,
    BadRecordError,
    BadSettingError,
    LinkSpentError,
    MailNotSentError,
    NoTermsError,
    NotYoursError,
    SameAddressError,
    TooManyMailsError,
    TooManyRecordsError,
    WrongCodeError,
)
from accounts.records import MAX_PER_PROFILE, key, record
from accounts.setup import Accounts, accounts
from accounts.store import (
    CODE_TRIES,
    CONFIRM_LINK,
    DAY,
    HOUR,
    LOGIN_LINK,
    SESSION_IDLE,
    SESSION_MAX,
    UNUSED,
    WARNING,
    Store,
)
from accounts.wording import ADULT_CONSENT_NOW, CONSENT_NOW, TUTOR_TERMS_NOW

TODAY = date(2026, 12, 29)
RAW = {
    "skill": "node:solve.zero_product",
    "result": "passed",
    "date": "2026-12-29",
    "how": "checked",
    "from": "check/sequences/417",
}


class Clock:
    def __init__(self) -> None:
        self.at = 1_798_531_200  # 2026-12-29 08:00 UTC

    def __call__(self) -> float:
        return self.at


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def store(tmp_path, clock):
    return Store(tmp_path / "a" / "accounts.db", clock)


def _who(store, session):
    return store.session(session).account_id


def _family(store, parent="parent@x.org", student="student@x.org", client="c", **more):
    """A confirmed profile: (parent account, profile id, parent session)."""
    token = store.ask_parent(parent, client, more.pop("tutor", None))
    session, _ = store.confirm(
        token,
        wording=CONSENT_NOW,
        nickname="Sam",
        student_email=student,
        allow_tutor=more.pop("allow", False),
    )
    account = _who(store, session)
    return account, store.profiles(account)[-1].id, session


def _tutor(store, email="tutor@x.org"):
    account = _who(store, store.log_in(store.ask_tutor(email, "c")))
    store.accept_terms(account, TUTOR_TERMS_NOW)
    return account


def _student(store, email="student@x.org"):
    return _who(store, store.log_in(store.ask_login(email, "c")))


def _rows(store, table):
    with sqlite3.connect(store.path) as db:
        return db.execute(f"SELECT * FROM {table}").fetchall()


# ── nothing before a yes ──────────────────────────────────────────────────────


def test_asking_a_parent_stores_only_their_address_and_forgets_it(store, clock):
    store.ask_parent("parent@x.org", "c")
    for table in ("accounts", "profiles", "consents", "results"):
        assert _rows(store, table) == []
    assert len(_rows(store, "requests")) == 1
    clock.at += CONFIRM_LINK
    store.purge()
    assert _rows(store, "requests") == _rows(store, "links") == []
    assert _rows(store, "sends") == []


def test_a_yes_keeps_who_when_and_which_wording(store, clock):
    account, profile, _ = _family(store)
    [agreed] = store.download(account, profile)["agreements"]
    assert agreed == {
        "by": "parent@x.org",
        "at": "2026-12-29T08:00:00+00:00",
        "wording": CONSENT_NOW,
    }


def test_a_yes_to_other_wording_than_the_current_is_refused(store):
    token = store.ask_parent("parent@x.org", "c")
    with pytest.raises(LinkSpentError):
        store.confirm(
            token, wording="old", nickname="S", student_email=None, allow_tutor=False
        )
    assert _rows(store, "profiles") == []


def test_a_no_forgets_the_request_and_can_stop_later_mail(store):
    store.decline(store.ask_parent("parent@x.org", "c"), never_again=False)
    assert _rows(store, "requests") == _rows(store, "links") == []
    store.decline(store.ask_parent("parent@x.org", "c"), never_again=True)
    assert b"parent@x.org" not in store.path.read_bytes()


def _asked(store, student="student@x.org", client="c"):
    """A student of under 18 asks, giving their own address too."""
    return store.ask_parent("parent@x.org", client, student=student)


def _yes(store, token, student="student@x.org"):
    return store.confirm(
        token,
        wording=CONSENT_NOW,
        nickname="Sam",
        student_email=student,
        allow_tutor=False,
    )


def test_a_students_own_address_waits_for_the_answer_and_no_longer(store, clock):
    token = _asked(store)
    assert store.look_at_link(token).student == "student@x.org"
    assert store.ask_login("student@x.org", "c") is None  # no account before a yes
    clock.at += CONFIRM_LINK
    store.purge()
    assert b"student@x.org" not in store.path.read_bytes()


@pytest.mark.parametrize("never", [False, True])
def test_a_no_forgets_the_students_address_however_often_they_asked(store, never):
    first, _ = _asked(store), _asked(store)
    store.decline(first, never_again=never)
    assert _rows(store, "requests") == _rows(store, "links") == []
    assert b"student@x.org" not in store.path.read_bytes()


def test_a_no_about_one_student_leaves_the_question_about_another(store):
    first, other = _asked(store), _asked(store, "sister@x.org")
    store.decline(first, never_again=False)
    assert store.look_at_link(other).student == "sister@x.org"


def test_a_yes_lets_the_student_in_and_drops_the_question(store):
    first, second = _asked(store), _asked(store)
    _, welcome = _yes(store, first)
    assert _rows(store, "requests") == []
    with pytest.raises(LinkSpentError):
        store.look_at_link(second)
    [profile] = store.profiles(_who(store, store.log_in(welcome)))
    assert profile.role == "student"


def test_the_address_the_parent_leaves_in_the_box_is_the_one_used(store):
    _, welcome = _yes(store, _asked(store, "wrong@x.org"), "right@x.org")
    assert store.look_at_link(welcome).email == "right@x.org"
    assert b"wrong@x.org" not in store.path.read_bytes()
    _, welcome = _yes(store, _asked(store, client="d"), None)
    assert welcome is None


def test_a_student_cannot_give_one_address_for_both(store):
    with pytest.raises(SameAddressError):
        _asked(store, "parent@x.org")
    assert _rows(store, "requests") == _rows(store, "sends") == []


def test_deleting_an_account_drops_a_request_that_names_it(store):
    _family(store)
    store.ask_parent("other@x.org", "c", student="student@x.org")
    store.delete_account(_student(store))
    assert _rows(store, "requests") == []


def test_a_blocked_address_gets_no_more_requests(store, clock):
    store.decline(store.ask_parent("parent@x.org", "c"), never_again=True)
    assert store.ask_parent("parent@x.org", "c") is None
    assert _rows(store, "requests") == []


# ── links ─────────────────────────────────────────────────────────────────────


def test_a_login_link_works_once_and_not_after_its_time(store, clock):
    _family(store)
    token = store.ask_login("parent@x.org", "c")
    store.look_at_link(token)  # looking uses nothing up
    store.log_in(token)
    with pytest.raises(LinkSpentError):
        store.log_in(token)
    late = store.ask_login("parent@x.org", "c")
    clock.at += LOGIN_LINK
    with pytest.raises(LinkSpentError):
        store.log_in(late)


def _code(store, browser="b", email="parent@x.org"):
    token = store.ask_login(email, "c")
    return token, store.add_code(token, browser)


def _wrong(code):
    return ("C" if code[0] == "B" else "B") + code[1:]


def _fails(store, browser, code):
    with pytest.raises(WrongCodeError):
        store.log_in_by_code(browser, code)
    return True


def test_a_code_logs_in_the_browser_that_asked_and_no_other(store):
    account, _, _ = _family(store)
    token, code = _code(store)
    assert _fails(store, "another", code)
    session, purpose = store.log_in_by_code("b", f" {code[:3].lower()} {code[3:]}")
    assert (_who(store, session), purpose) == (account, "login")
    assert _fails(store, "b", code)  # once
    with pytest.raises(LinkSpentError):  # and the link went with it
        store.log_in(token)


def test_using_the_link_uses_up_the_code(store):
    _family(store)
    token, code = _code(store)
    store.log_in(token)
    assert _fails(store, "b", code)


def test_a_code_ends_with_its_time(store, clock):
    _family(store)
    _, code = _code(store)
    clock.at += LOGIN_LINK
    assert _fails(store, "b", code)


def test_a_code_stops_after_so_many_wrong_tries_and_its_link_does_not(store):
    _family(store)
    token, code = _code(store)
    for _ in range(CODE_TRIES - 1):
        assert _fails(store, "b", _wrong(code))
    assert store.log_in_by_code("b", code)
    token, code = _code(store)
    for _ in range(CODE_TRIES):
        assert _fails(store, "b", _wrong(code))
    assert _fails(store, "b", code)
    store.log_in(token)


def test_only_a_browsers_newest_code_works(store):
    _family(store)
    _, old = _code(store)
    _, new = _code(store)
    assert _fails(store, "b", old)
    assert store.log_in_by_code("b", new)


def test_a_code_and_its_browser_are_not_in_the_file(store):
    _family(store)
    _, code = _code(store, "browser-secret")
    held = store.path.read_bytes()
    assert code.encode() not in held and b"browser-secret" not in held


def test_only_a_login_link_gets_a_code(store):
    for token in (store.ask_parent("p@x.org", "c"), store.ask_adult("a@x.org", "c")):
        with pytest.raises(LinkSpentError):
            store.add_code(token, "b")


def test_two_people_with_one_link_get_one_session(store):
    _family(store)
    token = store.ask_login("parent@x.org", "c")
    before, won = len(_rows(store, "sessions")), []

    def use():
        try:
            won.append(store.log_in(token))
        except LinkSpentError:
            pass

    threads = [threading.Thread(target=use) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(won) == 1
    assert len(_rows(store, "sessions")) == before + 1


def test_links_of_one_kind_do_not_do_the_others_work(store):
    _family(store)
    login = store.ask_login("parent@x.org", "c")
    with pytest.raises(LinkSpentError):
        store.confirm(
            login,
            wording=CONSENT_NOW,
            nickname="S",
            student_email=None,
            allow_tutor=False,
        )
    with pytest.raises(LinkSpentError):
        store.decline(login, never_again=True)
    with pytest.raises(LinkSpentError):
        store.log_in(store.ask_parent("other@x.org", "c"))


def test_an_address_with_no_account_gets_no_token(store):
    assert store.ask_login("nobody@x.org", "c") is None


def test_the_file_logs_nobody_in(store):
    _, _, session = _family(store)
    token = store.ask_login("parent@x.org", "c")
    held = store.path.read_bytes()
    assert session.encode() not in held and token.encode() not in held
    assert stat.S_IMODE(store.path.stat().st_mode) == 0o600


# ── sessions ──────────────────────────────────────────────────────────────────


def test_a_session_ends_when_idle_and_at_its_longest(store, clock):
    _, _, session = _family(store)
    clock.at += SESSION_IDLE - 1
    assert store.session(session) is not None  # and this visit counts as use
    clock.at += SESSION_IDLE - 1
    assert store.session(session) is not None
    clock.at += SESSION_IDLE
    assert store.session(session) is None
    _, _, session = _family(store, parent="p2@x.org")
    for _ in range(SESSION_MAX // (20 * DAY)):
        assert store.session(session) is not None
        clock.at += 20 * DAY
    assert store.session(session) is None


def test_logging_out_everywhere(store):
    _, _, first = _family(store)
    second = store.log_in(store.ask_login("parent@x.org", "c"))
    store.log_out(first)
    assert store.session(first) is None and store.session(second) is not None
    third = store.log_in(store.ask_login("parent@x.org", "c"))
    store.log_out(third, everywhere=True)
    assert store.session(second) is None and store.session(third) is None


def test_logging_in_ends_the_session_the_browser_held(store):
    _, _, first = _family(store)
    store.log_in(store.ask_login("parent@x.org", "c"), first)
    assert store.session(first) is None


# ── who may do what ───────────────────────────────────────────────────────────


def test_a_stranger_can_do_nothing_to_a_profile(store):
    _, profile, _ = _family(store)
    stranger, _, session = _family(store, "p2@x.org", "s2@x.org")
    for attempt in (
        lambda: store.results(stranger, profile),
        lambda: store.save(stranger, profile, [], []),
        lambda: store.download(stranger, profile),
        lambda: store.delete_profile(stranger, profile),
        lambda: store.set_student(stranger, profile, "evil@x.org"),
        lambda: store.rename(stranger, profile, "Evil"),
        lambda: store.remove_tutor(stranger, profile, stranger),
        lambda: store.use_device_for(session, stranger, profile),
    ):
        with pytest.raises(NotYoursError):
            attempt()


def test_a_tutor_sees_results_and_nothing_else(store):
    tutor = _tutor(store)
    parent, profile, _ = _family(store, tutor=tutor, allow=True)
    [seen] = store.profiles(tutor)
    assert (seen.role, seen.student, seen.tutors) == ("tutor", None, ())
    assert store.results(tutor, profile) == []
    for attempt in (
        lambda: store.save(tutor, profile, [], []),
        lambda: store.download(tutor, profile),
        lambda: store.delete_profile(tutor, profile),
        lambda: store.set_student(tutor, profile, "t2@x.org"),
        lambda: store.rename(tutor, profile, "Evil"),
        lambda: store.remove_tutor(tutor, profile, parent),
    ):
        with pytest.raises(NotYoursError):
            attempt()


def test_a_tutor_gets_in_only_by_the_parents_tick(store):
    tutor = _tutor(store)
    _, profile, _ = _family(store, tutor=tutor, allow=False)
    assert store.profiles(tutor) == []
    with pytest.raises(NotYoursError):
        store.results(tutor, profile)


@pytest.mark.parametrize("who", ["parent", "student", "tutor"])
def test_parent_student_or_the_tutor_ends_a_tutors_access(store, who):
    tutor = _tutor(store)
    parent, profile, _ = _family(store, tutor=tutor, allow=True)
    by = {"parent": parent, "student": _student(store), "tutor": tutor}[who]
    store.remove_tutor(by, profile, tutor)
    with pytest.raises(NotYoursError):
        store.results(tutor, profile)


def test_a_tutor_invites_only_after_the_terms_and_loses_sight_when_they_change(
    store, monkeypatch
):
    account = _who(store, store.log_in(store.ask_tutor("t@x.org", "c")))
    with pytest.raises(NoTermsError):
        store.ask_parent("parent@x.org", "c", account)
    store.accept_terms(account, TUTOR_TERMS_NOW)
    _, profile, _ = _family(store, tutor=account, allow=True)
    monkeypatch.setattr("accounts.store.TUTOR_TERMS_NOW", "next")
    assert store.profiles(account) == []
    with pytest.raises(NotYoursError):
        store.results(account, profile)


def test_a_parent_adds_a_tutor_to_a_profile_they_have(store):
    parent, profile, _ = _family(store)
    tutor = _tutor(store)
    token = store.ask_parent("parent@x.org", "c", tutor)
    assert store.look_at_link(token).profiles == ((profile, "Sam"),)
    store.confirm(
        token,
        wording=CONSENT_NOW,
        nickname="",
        student_email=None,
        allow_tutor=True,
        profile=profile,
    )
    assert len(store.profiles(parent)) == 1
    assert store.results(tutor, profile) == []


def test_a_parent_cannot_give_away_someone_elses_profile(store):
    _, profile, _ = _family(store)
    tutor = _tutor(store)
    token = store.ask_parent("evil@x.org", "c", tutor)
    with pytest.raises(NotYoursError):
        store.confirm(
            token,
            wording=CONSENT_NOW,
            nickname="",
            student_email=None,
            allow_tutor=True,
            profile=profile,
        )
    with pytest.raises(NotYoursError):
        store.results(tutor, profile)


def test_changing_the_student_shuts_the_old_one_out(store):
    parent, profile, _ = _family(store)
    session = store.log_in(store.ask_login("student@x.org", "c"))
    old = _who(store, session)
    store.use_device_for(session, old, profile)
    store.set_student(parent, profile, "new@x.org")
    assert store.session(session) is None  # nothing else was theirs, so it's gone
    with pytest.raises(NotYoursError):
        store.results(old, profile)


# ── deleting ──────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("who", ["parent", "student"])
def test_a_deleted_profile_leaves_nothing_in_the_file(store, who):
    parent, profile, _ = _family(store)
    student = _student(store)
    store.save(parent, profile, [record(RAW, TODAY)], [])
    store.delete_profile(parent if who == "parent" else student, profile)
    for table in ("profiles", "consents", "results", "accounts", "sessions"):
        assert _rows(store, table) == [], table
    held = store.path.read_bytes()
    for trace in (b"parent@x.org", b"student@x.org", b"Sam", b"check/sequences/417"):
        assert trace not in held, trace


def test_deleting_a_parents_account_takes_the_profiles_and_the_student(store):
    parent, _, _ = _family(store)
    store.delete_account(parent)
    assert _rows(store, "accounts") == _rows(store, "profiles") == []


def test_a_student_deleting_their_account_leaves_the_parents_profile(store):
    parent, profile, _ = _family(store)
    store.delete_account(_student(store))
    [left] = store.profiles(parent)
    assert (left.id, left.student) == (profile, None)


def test_a_tutor_who_also_has_a_child_keeps_the_account(store):
    account = _tutor(store, "both@x.org")
    parent, profile, _ = _family(store, "both@x.org")
    assert parent == account
    store.delete_profile(account, profile)
    assert store.has_terms(account)


# ── students of 18 and over ───────────────────────────────────────────────────


def _adult(store, email="adult@x.org"):
    """(account, profile id) of a student who agreed for themselves."""
    session = store.agree_for_self(
        store.ask_adult(email, "c"), wording=ADULT_CONSENT_NOW, nickname="Ann"
    )
    account = _who(store, session)
    return account, store.profiles(account)[0].id


def test_an_adult_agrees_for_themselves_and_nothing_is_kept_before(store, clock):
    store.ask_adult("adult@x.org", "c")
    for table in ("accounts", "profiles", "consents", "requests"):
        assert _rows(store, table) == []
    clock.at += LOGIN_LINK
    store.purge()
    assert _rows(store, "links") == []

    account, profile = _adult(store)
    held = store.download(account, profile)
    assert (held["parent"], held["student"]) == (None, "adult@x.org")
    [agreed] = held["agreements"]
    assert (agreed["by"], agreed["wording"]) == ("adult@x.org", ADULT_CONSENT_NOW)


def test_an_adult_can_use_and_delete_their_profile(store):
    account, profile = _adult(store)
    store.save(account, profile, [record(RAW, TODAY)], [])
    store.rename(account, profile, "Bo")
    store.delete_profile(account, profile)
    assert _rows(store, "profiles") == _rows(store, "accounts") == []


def test_an_adult_deleting_their_account_takes_their_profile(store):
    account, profile = _adult(store)
    store.save(account, profile, [record(RAW, TODAY)], [])
    store.delete_account(account)
    for table in ("accounts", "profiles", "consents", "results"):
        assert _rows(store, table) == [], table


def test_an_adults_link_agrees_once_and_does_no_other_links_work(store):
    token, second = store.ask_adult("a@x.org", "c"), store.ask_adult("a@x.org", "c")
    with pytest.raises(LinkSpentError):
        store.log_in(token)
    with pytest.raises(LinkSpentError):
        store.confirm(
            token,
            wording=CONSENT_NOW,
            nickname="S",
            student_email=None,
            allow_tutor=False,
        )
    with pytest.raises(LinkSpentError):
        store.agree_for_self(token, wording="old", nickname="S")
    store.agree_for_self(token, wording=ADULT_CONSENT_NOW, nickname="S")
    for spent in (token, second):
        with pytest.raises(LinkSpentError):
            store.agree_for_self(spent, wording=ADULT_CONSENT_NOW, nickname="S")
    # asking again logs them in, rather than making a second profile
    assert store.look_at_link(store.ask_adult("a@x.org", "c")).purpose == "login"
    assert len(_rows(store, "profiles")) == 1


def test_a_parents_link_cannot_be_used_to_agree_as_an_adult(store):
    for token in (store.ask_parent("p@x.org", "c"), store.ask_tutor("t@x.org", "c")):
        with pytest.raises(LinkSpentError):
            store.agree_for_self(token, wording=ADULT_CONSENT_NOW, nickname="S")


def test_an_address_that_said_never_again_gets_no_adult_mail(store):
    store.decline(store.ask_parent("p@x.org", "c"), never_again=True)
    assert store.ask_adult("p@x.org", "c") is None


def test_an_adult_lets_a_tutor_in_and_ends_it(store):
    account, profile = _adult(store)
    tutor = _tutor(store)
    token = store.ask_parent("adult@x.org", "c", tutor)
    assert store.look_at_link(token).own == (profile, "Ann")
    with pytest.raises(NotYoursError):
        store.results(tutor, profile)
    store.allow_tutor(token)
    assert store.results(tutor, profile) == []
    with pytest.raises(LinkSpentError):
        store.allow_tutor(token)
    store.remove_tutor(account, profile, tutor)
    with pytest.raises(NotYoursError):
        store.results(tutor, profile)


def test_a_student_with_a_parent_cannot_let_a_tutor_in(store):
    parent, profile, _ = _family(store)
    tutor = _tutor(store)
    token = store.ask_parent("student@x.org", "c", tutor)
    assert store.look_at_link(token).own is None
    with pytest.raises(LinkSpentError):
        store.allow_tutor(token)
    with pytest.raises(NotYoursError):
        store.results(tutor, profile)


# ── unused profiles ───────────────────────────────────────────────────────────


def test_an_unused_profile_goes_after_a_warning_and_not_without_one(store, clock):
    _, profile, _ = _family(store)
    clock.at += UNUSED - WARNING - 1
    assert store.to_warn() == []
    clock.at += 1
    assert store.to_warn() == [(profile, ("parent@x.org", "student@x.org"))]
    assert store.to_warn() == []  # once
    clock.at += WARNING - 1
    store.purge()
    assert len(_rows(store, "profiles")) == 1
    clock.at += 1
    store.purge()
    for table in ("profiles", "consents", "accounts"):
        assert _rows(store, table) == [], table


def test_a_warning_that_failed_keeps_the_profile_and_is_tried_again(store, clock):
    _, profile, _ = _family(store)
    clock.at += UNUSED * 2
    [(warned, _)] = store.to_warn()
    store.not_warned(warned)
    store.purge()
    assert [p for p, _ in store.to_warn()] == [profile]
    clock.at += WARNING - 1  # the full month counts from the warning that went out
    store.purge()
    assert len(_rows(store, "profiles")) == 1


@pytest.mark.parametrize("who", ["parent@x.org", "student@x.org"])
def test_logging_in_after_the_warning_keeps_the_profile(store, clock, who):
    _family(store)
    clock.at += UNUSED - WARNING
    assert store.to_warn()
    store.log_in(store.ask_login(who, "c"))
    clock.at += WARNING
    store.purge()
    assert len(_rows(store, "profiles")) == 1 and store.to_warn() == []


def test_a_session_in_use_keeps_the_profile_but_a_tutors_does_not(store, clock):
    tutor = _tutor(store)
    _, _, session = _family(store, tutor=tutor, allow=True)
    watching = store.log_in(store.ask_login("tutor@x.org", "c"))
    start = clock.at
    clock.at += 20 * DAY
    store.session(session)
    [row] = _rows(store, "profiles")
    assert clock.at in row
    clock.at += 20 * DAY
    store.session(watching)
    [row] = _rows(store, "profiles")
    assert start + 20 * DAY in row and clock.at not in row


# ── results ───────────────────────────────────────────────────────────────────


def test_results_are_saved_replaced_and_removed(store):
    account, profile, _ = _family(store)
    first = record(RAW, TODAY)
    again = record({**RAW, "result": "missed"}, TODAY)
    marked = record(
        {
            **RAW,
            "from": "paper/2024_nov_p1/26/1.1.3",
            "skill": "part:surd_equation/b",
            "how": "self",
            "marks": [4, 4],
            "scaffolded": True,
        },
        TODAY,
    )
    assert store.save(account, profile, [first, marked], []) == [first, marked]
    assert store.save(account, profile, [again], []) == [marked, again]
    assert store.save(account, profile, [], [(again.source, again.skill)]) == [marked]
    assert store.results(account, profile) == [marked]


def test_results_keep_the_order_they_were_done_in(store):
    account, profile, _ = _family(store)
    a, b, c = (record({**RAW, "from": f"check/{n}"}, TODAY) for n in "zya")
    store.save(account, profile, [a, b], [])
    assert store.save(account, profile, [c, a], []) == [b, c, a]


def test_a_profile_holds_only_so_many(store):
    account, profile, _ = _family(store)
    many = [
        record({**RAW, "from": f"check/sequences/{n}"}, TODAY)
        for n in range(MAX_PER_PROFILE + 1)
    ]
    store.save(account, profile, many[:-1], [])
    with pytest.raises(TooManyRecordsError):
        store.save(account, profile, many[-1:], [])
    assert len(store.results(account, profile)) == MAX_PER_PROFILE


@pytest.mark.parametrize(
    "change",
    [
        {"name": "Sam"},
        {"skill": "solve.zero_product"},
        {"skill": "node:<script>"},
        {"skill": "node:" + "x" * 120},
        {"skill": 3},
        {"from": ""},
        {"from": "a b"},
        {"result": "credited"},
        {"how": "guessed"},
        {"date": "2026-12-31"},
        {"date": "2026-02-30"},
        {"date": "20261229"},
        {"date": None},
        {"scaffolded": 1},
        {"marks": [1, 1]},  # on a checked answer
        {"how": "self", "marks": [1, 2]},  # passed, but not full marks
        {"how": "self", "marks": [2, 2], "result": "missed"},
        {"how": "self", "marks": [True, True]},
        {"how": "self", "marks": [0, 0]},
        {"how": "self", "marks": [9**9, 9**9]},
        {"how": "self", "marks": [1.0, 1.0]},
        {"how": "self", "marks": "11"},
    ],
)
def test_a_record_outside_the_agreed_shape_is_refused(change):
    record(RAW, TODAY)
    with pytest.raises(BadRecordError):
        record({**RAW, **change}, TODAY)


@pytest.mark.parametrize("raw", [None, [], "x", {}, {"from": "a"}, {**RAW}])
def test_a_removal_is_two_ids_and_no_more(raw):
    with pytest.raises(BadRecordError):
        key(raw)


def test_a_record_reads_back_as_it_was_sent():
    assert record(RAW, TODAY).as_json() == RAW
    assert record({**RAW, "date": "2026-12-30"}, TODAY)  # ahead of UTC


# ── how much mail ─────────────────────────────────────────────────────────────


def _until_refused(ask, most=1000):
    for n in range(most):
        try:
            ask(n)
        except TooManyMailsError:
            return n
    raise AssertionError("never refused")


def test_one_address_gets_only_so_many_whoever_asks(store):
    assert _until_refused(lambda n: store.ask_parent("p@x.org", f"c{n}")) == 2
    assert _until_refused(lambda n: store.ask_login("p@x.org", f"c{n}")) == 6
    assert _until_refused(lambda n: store.ask_tutor("p@x.org", f"c{n}")) == 3


def test_one_client_asks_for_only_so_many_addresses(store, clock):
    assert _until_refused(lambda n: store.ask_parent(f"p{n}@x.org", "c")) == 20
    clock.at += HOUR
    assert store.ask_parent("later@x.org", "c")


def test_a_tutor_can_ask_only_so_many_parents(store):
    tutor = _tutor(store)
    ask = lambda n: store.ask_parent(f"p{n}@x.org", f"c{n}", tutor)  # noqa: E731
    assert _until_refused(ask) == 40


def test_everything_together_stops_at_the_daily_most(store, monkeypatch):
    monkeypatch.setattr(limits, "ALL_PER_DAY", 5)
    assert _until_refused(lambda n: store.ask_parent(f"p{n}@x.org", f"c{n}")) == 5


def test_an_unknown_address_runs_out_like_a_known_one(store):
    _family(store)
    known = _until_refused(lambda n: store.ask_login("parent@x.org", f"a{n}"))
    assert known == _until_refused(lambda n: store.ask_login("no@x.org", f"b{n}"))


def test_a_home_on_ipv6_counts_as_one():
    one, two = "2001:db8:1:2::1", "2001:db8:1:2:ffff::9"
    assert limits.client_of(one) == limits.client_of(two)
    assert limits.client_of("::ffff:10.0.0.1") == "10.0.0.1"
    assert limits.client_of("testclient") == "testclient"


# ── addresses, names, settings ────────────────────────────────────────────────


@pytest.mark.parametrize(
    "typed",
    [
        "",
        "a",
        "a@b",
        "a@b.c",
        "a b@x.org",
        "a@x.org,b@x.org",
        "a@x.org\nBcc: b@x.org",
        "A <a@x.org>",
        "a@x..org",
        ".a@x.org",
        "a@-x.org",
        "\u0430@x.org",
        "a" * 65 + "@x.org",
        "a@" + "x" * 250 + ".org",
    ],
)
def test_what_is_not_one_plain_address_is_refused(typed):
    with pytest.raises(BadAddressError):
        mail.address(typed)


def test_an_address_is_kept_in_one_form():
    assert mail.address("  Sam.B+maths@X.Org ") == "sam.b+maths@x.org"


@pytest.mark.parametrize("name", ["", "   ", "x" * 31, "a\x00b", "a\u202eb"])
def test_a_nickname_is_short_and_printable(store, name):
    token = store.ask_parent("p@x.org", "c")
    with pytest.raises(BadLabelError):
        store.confirm(
            token,
            wording=CONSENT_NOW,
            nickname=name,
            student_email=None,
            allow_tutor=False,
        )
    store.look_at_link(token)  # and the link is still good


def test_accounts_are_off_unless_asked_for_and_never_local_on_a_server():
    assert accounts({}) is None
    with pytest.raises(BadSettingError):
        accounts({"PIT_ACCOUNTS": "1"})
    with pytest.raises(BadSettingError):
        accounts({"PIT_ACCOUNTS": "local", "STATE_DIRECTORY": "/var/lib/pit-demo"})


# ── Amazon SES ────────────────────────────────────────────────────────────────


class FakeSes:
    def __init__(self, error=None):
        self.sent, self.error = [], error

    def send_email(self, **request):
        if self.error:
            raise self.error
        self.sent.append(request)


def test_ses_is_asked_to_send_one_plain_mail_to_one_address():
    ses = FakeSes()
    mail.SesMailer(ses).send(mail.login("a@x.org", "https://x.org/me/link#t", "BCD234"))
    [sent] = ses.sent
    assert sent["FromEmailAddress"] == mail.SENDER
    assert sent["Destination"] == {"ToAddresses": ["a@x.org"]}
    simple = sent["Content"]["Simple"]
    assert simple["Subject"]["Data"] == "Your login link"
    assert list(simple["Body"]) == ["Text"]
    assert "https://x.org/me/link#t" in simple["Body"]["Text"]["Data"]


def test_amazons_own_library_takes_the_request_and_its_refusal(monkeypatch):
    """botocore checks the request against its description of SES; nothing is sent."""
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "none")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "none")
    client = mail.ses_client()
    assert client.meta.region_name == "af-south-1"
    letter = mail.unused("a@x.org")
    with Stubber(client) as ses:
        ses.add_response("send_email", {"MessageId": "1"})
        mail.SesMailer(client).send(letter)
        ses.add_client_error("send_email", "MessageRejected", "a@x.org")
        with pytest.raises(MailNotSentError, match="^MessageRejected$"):
            mail.SesMailer(client).send(letter)
        ses.assert_no_pending_responses()


def test_a_refusal_by_ses_names_its_code_and_not_the_address():
    letter = mail.unused("a@x.org")  # apart, as a traceback quotes the line it is on
    refused = RuntimeError("Email address is not verified: a@x.org")
    refused.response = {"Error": {"Code": "MessageRejected", "Message": "a@x.org"}}
    for error, code in ((refused, "MessageRejected"), (OSError("a@x.org"), "OSError")):
        with pytest.raises(MailNotSentError) as caught:
            mail.SesMailer(FakeSes(error)).send(letter)
        shown = "".join(traceback.format_exception(caught.value))
        assert str(caught.value) == code and "a@x.org" not in shown


def test_a_mailer_that_delivers_needs_the_sites_own_address(store):
    with pytest.raises(BadSettingError):
        Accounts(store, mail.SesMailer(FakeSes()))
    Accounts(store, mail.SesMailer(FakeSes()), mail.SITE)
