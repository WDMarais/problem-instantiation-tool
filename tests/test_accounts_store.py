"""What the accounts store keeps, for how long, and who may touch it (accounts/)."""

from __future__ import annotations

import sqlite3
import stat
import threading
from datetime import date

import pytest

from accounts import limits, mail
from accounts.errors import (
    BadAddressError,
    BadLabelError,
    BadRecordError,
    BadSettingError,
    LinkSpentError,
    NoTermsError,
    NotYoursError,
    TooManyMailsError,
    TooManyRecordsError,
)
from accounts.records import MAX_PER_PROFILE, key, record
from accounts.setup import accounts
from accounts.store import (
    CONFIRM_LINK,
    DAY,
    HOUR,
    LOGIN_LINK,
    SESSION_IDLE,
    SESSION_MAX,
    Store,
)
from accounts.wording import CONSENT_NOW, TUTOR_TERMS_NOW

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
