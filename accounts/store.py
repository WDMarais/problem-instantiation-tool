"""The database: accounts, one-use links, sessions, profiles, agreements and results.

SQLite through the standard library, one file. Every method is one transaction and
opens its own connection, so the site's two workers and their threads share only the
file. A write takes the write lock at its start (``BEGIN IMMEDIATE``), so a check and
the write that rests on it can't be split by another request.

What is kept in the clear: email addresses, nicknames, results. Kept only as a hash,
so that a copy of the file logs nobody in: link tokens and session ids. Kept only
under a keyed hash: the clients and addresses counted by the sending limits, and the
addresses that asked never to be written to. (The key is in the same file, so that
hides them from a glance, not from someone who has the file and patience.)

Who may do what to a profile is decided here, in ``_role`` and nowhere else.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
import time
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from accounts import limits
from accounts.errors import (
    BadLabelError,
    LinkSpentError,
    NoTermsError,
    NotYoursError,
    SameAddressError,
    TooManyMailsError,
    TooManyRecordsError,
    WrongCodeError,
)
from accounts.records import MAX_PER_PROFILE, Record
from accounts.wording import ADULT_CONSENT_NOW, CONSENT_NOW, TUTOR_TERMS_NOW

MINUTE = 60
HOUR = 60 * MINUTE
DAY = 24 * HOUR

LOGIN_LINK = 15 * MINUTE
CONFIRM_LINK = 7 * DAY
SESSION_IDLE = 30 * DAY
SESSION_MAX = 180 * DAY
UNUSED = 365 * DAY  # a profile nobody in the family has opened for this long goes
WARNING = 30 * DAY  # and they are told this long before
WARN_AT_ONCE = 10  # profiles warned about in one go, so a backlog trickles out
FRESH = HOUR  # how recent a login must be to download or delete
MAX_LABEL = 30

# a login code is short enough to type, so it could be guessed where a link can't: it
# works only in the browser that asked, and for so many tries. No vowels, so it spells
# nothing, and nothing that looks like something else.
CODE_LETTERS = "BCDFGHJKMNPQRSTVWXYZ23456789"
CODE_LENGTH = 6
CODE_TRIES = 5

SCHEMA_VERSION = 4
_SCHEMA = """
CREATE TABLE settings (name TEXT PRIMARY KEY, value BLOB NOT NULL) STRICT;

CREATE TABLE accounts (
    id INTEGER PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    created_at INTEGER NOT NULL
) STRICT;

-- a login link holds the address too, so it goes with the account
CREATE TRIGGER links_go_with_the_account AFTER DELETE ON accounts BEGIN
    DELETE FROM links WHERE email = old.email AND purpose != 'confirm'; END;

-- a parent has been asked and has not answered. student_email is what the student gave
-- as their own: held only for the parent's answer, and never written to before a yes
CREATE TABLE requests (
    id INTEGER PRIMARY KEY,
    parent_email TEXT NOT NULL,
    student_email TEXT,
    tutor_id INTEGER REFERENCES accounts(id) ON DELETE CASCADE,
    asked_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL
) STRICT;

CREATE TABLE links (
    token_hash BLOB PRIMARY KEY,
    purpose TEXT NOT NULL CHECK (purpose IN
        ('login', 'tutor', 'adult', 'confirm')),
    email TEXT NOT NULL,
    request_id INTEGER REFERENCES requests(id) ON DELETE CASCADE,
    expires_at INTEGER NOT NULL,
    browser BLOB,  -- the browser that asked, and the code that works in it
    code_hash BLOB,
    tries INTEGER NOT NULL DEFAULT 0,
    CHECK ((purpose = 'confirm') = (request_id IS NOT NULL))
) STRICT;

-- no parent: the student said they are 18 or over, and agreed for themselves
-- used_at: when the parent or student last had an account page open, to the day
CREATE TABLE profiles (
    id TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    parent_id INTEGER REFERENCES accounts(id) ON DELETE CASCADE,
    student_id INTEGER REFERENCES accounts(id) ON DELETE SET NULL,
    created_at INTEGER NOT NULL,
    used_at INTEGER NOT NULL,
    warned_at INTEGER,
    CHECK (parent_id IS NOT NULL OR student_id IS NOT NULL)
) STRICT;
CREATE INDEX profiles_parent ON profiles(parent_id);
CREATE INDEX profiles_student ON profiles(student_id);

-- who agreed, when, to which wording
CREATE TABLE consents (
    id INTEGER PRIMARY KEY,
    profile_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    agreed_by TEXT NOT NULL,
    wording TEXT NOT NULL,
    agreed_at INTEGER NOT NULL
) STRICT;
CREATE INDEX consents_profile ON consents(profile_id);

CREATE TABLE tutor_terms (
    account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    wording TEXT NOT NULL,
    agreed_at INTEGER NOT NULL,
    PRIMARY KEY (account_id, wording)
) STRICT;

CREATE TABLE tutor_access (
    profile_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    tutor_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    allowed_at INTEGER NOT NULL,
    PRIMARY KEY (profile_id, tutor_id)
) STRICT;
CREATE INDEX tutor_access_tutor ON tutor_access(tutor_id);

-- device_profile: the profile this browser saves its results to, once someone chose it
CREATE TABLE sessions (
    id_hash BLOB PRIMARY KEY,
    account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    device_profile TEXT REFERENCES profiles(id) ON DELETE SET NULL,
    created_at INTEGER NOT NULL,
    seen_at INTEGER NOT NULL
) STRICT;
CREATE INDEX sessions_account ON sessions(account_id);

CREATE TABLE results (
    profile_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
    source TEXT NOT NULL,
    skill TEXT NOT NULL,
    result TEXT NOT NULL CHECK (result IN ('passed', 'missed')),
    day TEXT NOT NULL,
    how TEXT NOT NULL CHECK (how IN ('self', 'checked')),
    got INTEGER,
    out_of INTEGER,
    scaffolded INTEGER NOT NULL,
    seq INTEGER NOT NULL,  -- the order they were done in, as the device's list has it
    PRIMARY KEY (profile_id, source, skill)
) STRICT, WITHOUT ROWID;

CREATE TABLE sends (
    kind TEXT NOT NULL,
    who BLOB NOT NULL,
    at INTEGER NOT NULL
) STRICT;
CREATE INDEX sends_who ON sends(kind, who, at);

CREATE TABLE blocked (address_hash BLOB PRIMARY KEY, at INTEGER NOT NULL) STRICT;
"""


class SchemaVersionError(RuntimeError):
    """The database was made by another version of this file, and nothing here knows
    how to bring it up to date."""


@dataclass(frozen=True)
class Session:
    account_id: int
    email: str
    device_profile: str | None
    created_at: int
    fresh: bool


@dataclass(frozen=True)
class Link:
    """What a link is for, seen without using it up. ``profiles`` is what a parent who
    already has some could add the tutor to: (id, nickname). ``own`` is the profile the
    address's holder agreed to for themselves, as someone of 18 or over. ``student`` is
    the address the student who asked gave as their own."""

    purpose: str
    email: str
    tutor: str | None = None
    profiles: tuple[tuple[str, str], ...] = ()
    own: tuple[str, str] | None = None
    student: str | None = None


@dataclass(frozen=True)
class Profile:
    id: str
    label: str
    role: str  # "parent" | "student" | "tutor"
    student: str | None  # the student's address, for the parent and student only
    student_seen: bool  # whether the student has ever logged in
    tutors: tuple[tuple[int, str], ...]  # (account id, address)
    results: int


def _hash(token: str) -> bytes:
    # a plain hash will do: the token is 256 random bits, so there is nothing to guess
    return hashlib.sha256(token.encode()).digest()


def label(typed: str) -> str:
    out = " ".join(typed.split())
    if not out or len(out) > MAX_LABEL or not out.isprintable():
        raise BadLabelError(f"Give a nickname of 1 to {MAX_LABEL} characters.")
    return out


class Store:
    def __init__(self, path: Path, now: Callable[[], float] = time.time) -> None:
        self.path = path
        self._now = now
        path.parent.mkdir(parents=True, exist_ok=True)
        # made here rather than by sqlite, so it is never readable by others
        os.close(os.open(path, os.O_RDWR | os.O_CREAT, 0o600))
        with self._write() as db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            if version == 0:
                for statement in _SCHEMA.split(";\n"):
                    if statement.strip():
                        db.execute(statement)
                db.execute(
                    "INSERT INTO settings VALUES ('key', ?)", (secrets.token_bytes(32),)
                )
                db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
            elif version != SCHEMA_VERSION:
                raise SchemaVersionError(f"{path}: version {version}")
            self._key = db.execute(
                "SELECT value FROM settings WHERE name = 'key'"
            ).fetchone()[0]

    # ── plumbing ──────────────────────────────────────────────────────────────

    def now(self) -> int:
        return int(self._now())

    def today(self) -> date:
        return datetime.fromtimestamp(self.now(), UTC).date()

    @contextmanager
    def _connection(self, begin: str) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path, timeout=5, isolation_level=None)
        try:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys = ON")
            # overwrite what is deleted, so a deleted profile isn't left in the file
            db.execute("PRAGMA secure_delete = ON")
            db.execute(begin)
            try:
                yield db
            except BaseException:
                db.execute("ROLLBACK")
                raise
            db.execute("COMMIT")
        finally:
            db.close()

    def _write(self):
        return self._connection("BEGIN IMMEDIATE")

    def _read(self):
        return self._connection("BEGIN")

    def _who(self, kind: str, value: object) -> bytes:
        return hmac.digest(self._key, f"{kind}:{value}".encode(), "sha256")

    def _count_mail(self, db, purpose: str, **who: object) -> None:
        """Count one request for a mail, or refuse it."""
        now = self.now()
        checks = [
            (f"{purpose}.{by}", self._who(by, who[by]), most, window)
            for by, most, window in limits.LIMITS[purpose]
            if by in who
        ]
        checks.append(("all", b"", limits.ALL_PER_DAY, limits.DAY))
        for kind, whom, most, window in checks:
            sent = db.execute(
                "SELECT count(*) FROM sends WHERE kind = ? AND who = ? AND at > ?",
                (kind, whom, now - window),
            ).fetchone()[0]
            if sent >= most:
                raise TooManyMailsError(kind)
        # one row per kind, though a kind may have two windows
        rows = {(kind, whom) for kind, whom, _, _ in checks}
        db.executemany(
            "INSERT INTO sends VALUES (?, ?, ?)", [(k, w, now) for k, w in rows]
        )

    def _new_link(
        self, db, purpose: str, email: str, life: int, request: int | None = None
    ) -> str:
        token = secrets.token_urlsafe(32)
        db.execute(
            "INSERT INTO links (token_hash, purpose, email, request_id, expires_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (_hash(token), purpose, email, request, self.now() + life),
        )
        return token

    def _account(self, db, email: str) -> int:
        """The account for *email*, made if there is none."""
        db.execute(
            "INSERT INTO accounts (email, created_at) VALUES (?, ?) "
            "ON CONFLICT (email) DO NOTHING",
            (email, self.now()),
        )
        return db.execute(
            "SELECT id FROM accounts WHERE email = ?", (email,)
        ).fetchone()[0]

    def _new_session(self, db, account: int) -> str:
        token, now = secrets.token_urlsafe(32), self.now()
        db.execute(
            "INSERT INTO sessions VALUES (?, ?, NULL, ?, ?)",
            (_hash(token), account, now, now),
        )
        self._used(db, account)
        return token

    def _used(self, db, account: int) -> None:
        """A tutor looking doesn't count: the family's own use is what keeps it."""
        db.execute(
            "UPDATE profiles SET used_at = ?, warned_at = NULL "
            "WHERE parent_id = ? OR student_id = ?",
            (self.now(), account, account),
        )

    def _own(self, db, email: str) -> tuple[str, str] | None:
        """The profile (id, nickname) *email* agreed to for themselves, if any."""
        row = db.execute(
            "SELECT profiles.id, label FROM profiles JOIN accounts "
            "ON accounts.id = student_id WHERE parent_id IS NULL AND email = ?",
            (email,),
        ).fetchone()
        return None if row is None else (row["id"], row["label"])

    def _blocked(self, db, email: str) -> bool:
        return (
            db.execute(
                "SELECT 1 FROM blocked WHERE address_hash = ?",
                (self._who("blocked", email),),
            ).fetchone()
            is not None
        )

    def _role(self, db, account: int, profile: str) -> str:
        """What *account* is to *profile*; NotYoursError if nothing. Someone who is
        both parent and student (one address for the family) is the parent."""
        row = db.execute(
            "SELECT parent_id, student_id FROM profiles WHERE id = ?", (profile,)
        ).fetchone()
        if row is not None:
            if row["parent_id"] == account:
                return "parent"
            if row["student_id"] == account:
                return "student"
            if db.execute(
                "SELECT 1 FROM tutor_access JOIN tutor_terms "
                "ON account_id = tutor_id AND wording = ? "
                "WHERE profile_id = ? AND tutor_id = ?",
                (TUTOR_TERMS_NOW, profile, account),
            ).fetchone():
                return "tutor"
        raise NotYoursError("no such profile")

    def _require(self, db, account: int, profile: str, *roles: str) -> None:
        if self._role(db, account, profile) not in roles:
            raise NotYoursError("no such profile")

    def _drop_if_unused(self, db, accounts: Iterable[int | None]) -> None:
        """Delete each account that is no longer a parent, student or tutor."""
        db.executemany(
            "DELETE FROM accounts WHERE id = :id "
            "AND NOT EXISTS (SELECT 1 FROM profiles WHERE parent_id = :id "
            "                OR student_id = :id) "
            "AND NOT EXISTS (SELECT 1 FROM tutor_terms WHERE account_id = :id)",
            [{"id": a} for a in accounts if a is not None],
        )

    def purge(self) -> None:
        """Drop everything past its time. Called whenever a mail is asked for, and
        every hour by the site (``demo.me.purging``), so a quiet week keeps no more."""
        now = self.now()
        with self._write() as db:
            db.execute("DELETE FROM links WHERE expires_at <= ?", (now,))
            db.execute("DELETE FROM requests WHERE expires_at <= ?", (now,))
            db.execute(
                "DELETE FROM sessions WHERE seen_at <= ? OR created_at <= ?",
                (now - SESSION_IDLE, now - SESSION_MAX),
            )
            db.execute("DELETE FROM sends WHERE at <= ?", (now - limits.DAY,))
            # a tutor who logged in and never took the terms
            idle = db.execute(
                "SELECT id FROM accounts WHERE created_at <= ? "
                "AND id NOT IN (SELECT account_id FROM sessions)",
                (now - 7 * DAY,),
            ).fetchall()
            self._drop_if_unused(db, [r["id"] for r in idle])
            # a profile nobody opened, though they were told in good time
            unused = db.execute(
                "SELECT id, parent_id, student_id FROM profiles "
                "WHERE used_at <= ? AND warned_at <= ?",
                (now - UNUSED, now - WARNING),
            ).fetchall()
            for p in unused:
                db.execute("DELETE FROM profiles WHERE id = ?", (p["id"],))
                self._drop_if_unused(db, (p["parent_id"], p["student_id"]))

    def to_warn(self) -> list[tuple[str, tuple[str, ...]]]:
        """Profiles soon to go for want of use: (id, the family's addresses). Each is
        marked as warned here, so the site's two workers don't both write; say
        ``not_warned`` if no mail went out."""
        now = self.now()
        with self._write() as db:
            rows = db.execute(
                "SELECT p.id, a.email AS parent, s.email AS student FROM profiles p "
                "LEFT JOIN accounts a ON a.id = p.parent_id "
                "LEFT JOIN accounts s ON s.id = p.student_id "
                "WHERE used_at <= ? AND warned_at IS NULL ORDER BY used_at LIMIT ?",
                (now - (UNUSED - WARNING), WARN_AT_ONCE),
            ).fetchall()
            db.executemany(
                "UPDATE profiles SET warned_at = ? WHERE id = ?",
                [(now, r["id"]) for r in rows],
            )
        # one address may be both
        return [
            (r["id"], tuple(sorted({e for e in (r["parent"], r["student"]) if e})))
            for r in rows
        ]

    def not_warned(self, profile: str) -> None:
        with self._write() as db:
            db.execute("UPDATE profiles SET warned_at = NULL WHERE id = ?", (profile,))

    # ── asking for a link ─────────────────────────────────────────────────────

    def ask_login(self, email: str, client: str) -> str | None:
        """A login token to mail to *email*, or None if it has no account (which the
        page must not let on)."""
        self.purge()
        with self._write() as db:
            self._count_mail(db, "login", address=email, client=client)
            if not db.execute(
                "SELECT 1 FROM accounts WHERE email = ?", (email,)
            ).fetchone():
                return None
            return self._new_link(db, "login", email, LOGIN_LINK)

    def ask_tutor(self, email: str, client: str) -> str:
        """A token that logs in a tutor, making the account when it is used."""
        self.purge()
        with self._write() as db:
            self._count_mail(db, "tutor", address=email, client=client)
            return self._new_link(db, "tutor", email, LOGIN_LINK)

    def ask_adult(self, email: str, client: str) -> str | None:
        """A token for a student who says they are 18 or over, to agree for themselves;
        one that logs them in if they already did. None if the address asked never to
        be written to."""
        self.purge()
        with self._write() as db:
            self._count_mail(db, "adult", address=email, client=client)
            if self._blocked(db, email):
                return None
            purpose = "adult" if self._own(db, email) is None else "login"
            return self._new_link(db, purpose, email, LOGIN_LINK)

    def ask_parent(
        self,
        parent_email: str,
        client: str,
        tutor: int | None = None,
        student: str | None = None,
    ) -> str | None:
        """A token to mail to a parent, or None if they asked never to be written to.
        *student*, the student's own address, is kept with the request until the parent
        answers or it runs out."""
        if student == parent_email:
            raise SameAddressError(
                "Your own address and your parent's must be different. If you share "
                "one, leave yours empty."
            )
        self.purge()
        with self._write() as db:
            who: dict[str, object] = {"address": parent_email, "client": client}
            if tutor is not None:
                self._need_terms(db, tutor)
                who["account"] = tutor
            self._count_mail(db, "confirm", **who)
            if self._blocked(db, parent_email):
                return None
            now = self.now()
            request = db.execute(
                "INSERT INTO requests "
                "(parent_email, student_email, tutor_id, asked_at, expires_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (parent_email, student, tutor, now, now + CONFIRM_LINK),
            ).lastrowid
            return self._new_link(db, "confirm", parent_email, CONFIRM_LINK, request)

    # ── using one ─────────────────────────────────────────────────────────────

    def _link(self, db, token: str) -> sqlite3.Row:
        row = db.execute(
            "SELECT links.*, student_email, accounts.id AS tutor_id, "
            "accounts.email AS tutor FROM links "
            "LEFT JOIN requests ON requests.id = request_id "
            "LEFT JOIN accounts ON accounts.id = requests.tutor_id "
            "WHERE token_hash = ? AND links.expires_at > ?",
            (_hash(token), self.now()),
        ).fetchone()
        if row is None:
            raise LinkSpentError("used or out of date")
        return row

    def look_at_link(self, token: str) -> Link:
        with self._read() as db:
            row = self._link(db, token)
            profiles, own = (), None
            if row["tutor_id"] is not None:
                profiles = tuple(
                    (p["id"], p["label"])
                    for p in db.execute(
                        "SELECT profiles.id, label FROM profiles JOIN accounts "
                        "ON accounts.id = parent_id WHERE email = ? "
                        "ORDER BY profiles.created_at",
                        (row["email"],),
                    )
                )
                own = self._own(db, row["email"])
            return Link(
                row["purpose"],
                row["email"],
                row["tutor"],
                profiles,
                own,
                row["student_email"],
            )

    def log_in(self, token: str, old_session: str | None = None) -> str:
        """Use up a login link, and its code with it; the new session's id.
        *old_session*, the one this browser held, ends."""
        with self._write() as db:
            row = self._link(db, token)
            if row["purpose"] not in ("login", "tutor"):
                raise LinkSpentError("not a login link")
            return self._enter(db, row, old_session)

    def _enter(self, db, link: sqlite3.Row, old_session: str | None) -> str:
        db.execute("DELETE FROM links WHERE token_hash = ?", (link["token_hash"],))
        if link["purpose"] == "tutor":
            account = self._account(db, link["email"])
        else:
            found = db.execute(
                "SELECT id FROM accounts WHERE email = ?", (link["email"],)
            ).fetchone()
            if found is None:  # deleted since the link was sent
                raise LinkSpentError("no such account")
            account = found["id"]
        self._end_session(db, old_session)
        return self._new_session(db, account)

    def add_code(self, token: str, browser: str) -> str:
        """A code that does what the login link *token* does, but only in *browser* (a
        secret that browser holds). A code it was given before stops working."""
        code = "".join(secrets.choice(CODE_LETTERS) for _ in range(CODE_LENGTH))
        whose = self._who("browser", browser)
        with self._write() as db:
            if self._link(db, token)["purpose"] not in ("login", "tutor"):
                raise LinkSpentError("not a login link")
            db.execute("UPDATE links SET code_hash = NULL WHERE browser = ?", (whose,))
            db.execute(
                "UPDATE links SET browser = ?, code_hash = ? WHERE token_hash = ?",
                (whose, self._code_hash(browser, code), _hash(token)),
            )
        return code

    def _code_hash(self, browser: str, code: str) -> bytes:
        # with the browser's secret, which isn't in the file, so that the file alone
        # can't be used to test every code
        return self._who("code", f"{browser}:{code}")

    def log_in_by_code(
        self, browser: str, typed: str, old_session: str | None = None
    ) -> tuple[str, str]:
        """Use up the login that *browser* asked for, by its code: the new session's id
        and the link's purpose."""
        code = "".join(typed.split()).upper()
        with self._write() as db:
            row = db.execute(
                "SELECT * FROM links WHERE browser = ? AND code_hash IS NOT NULL "
                "AND tries < ? AND expires_at > ?",
                (self._who("browser", browser), CODE_TRIES, self.now()),
            ).fetchone()
            if row is not None:
                if hmac.compare_digest(
                    row["code_hash"], self._code_hash(browser, code)
                ):
                    return self._enter(db, row, old_session), row["purpose"]
                db.execute(
                    "UPDATE links SET tries = tries + 1 WHERE token_hash = ?",
                    (row["token_hash"],),
                )
        # raised out here, as an error inside would take the counted try back
        raise WrongCodeError("wrong, used or out of date")

    def _add_profile(
        self, db, nickname: str, parent: int | None, student: int | None
    ) -> str:
        profile, now = secrets.token_urlsafe(12), self.now()
        db.execute(
            "INSERT INTO profiles VALUES (?, ?, ?, ?, ?, ?, NULL)",
            (profile, label(nickname), parent, student, now, now),
        )
        return profile

    def _agree(self, db, profile: str, email: str, wording: str) -> None:
        db.execute(
            "INSERT INTO consents (profile_id, agreed_by, wording, agreed_at) "
            "VALUES (?, ?, ?, ?)",
            (profile, email, wording, self.now()),
        )

    def _end_session(self, db, token: str | None) -> None:
        if token:
            db.execute("DELETE FROM sessions WHERE id_hash = ?", (_hash(token),))

    def agree_for_self(
        self,
        token: str,
        *,
        wording: str,
        nickname: str,
        old_session: str | None = None,
    ) -> str:
        """The yes of a student of 18 or over: use up the link and make their profile,
        which has no parent. Returns their new session id."""
        if wording != ADULT_CONSENT_NOW:
            raise LinkSpentError("the wording has changed since the page was opened")
        with self._write() as db:
            row = self._link(db, token)
            if row["purpose"] != "adult" or self._own(db, row["email"]) is not None:
                raise LinkSpentError("not a link to agree with, or already agreed")
            db.execute("DELETE FROM links WHERE token_hash = ?", (_hash(token),))
            student = self._account(db, row["email"])
            profile = self._add_profile(db, nickname, None, student)
            self._agree(db, profile, row["email"], wording)
            self._end_session(db, old_session)
            return self._new_session(db, student)

    def allow_tutor(self, token: str, old_session: str | None = None) -> str:
        """A tutor's invitation reached a student of 18 or over who has a profile of
        their own: let the tutor see it. Returns the student's new session id."""
        with self._write() as db:
            row = self._link(db, token)
            own = self._own(db, row["email"])
            if row["purpose"] != "confirm" or row["tutor_id"] is None or own is None:
                raise LinkSpentError("not a tutor's invitation to such a student")
            self._let_in(db, own[0], row["tutor_id"])
            db.execute("DELETE FROM requests WHERE id = ?", (row["request_id"],))
            self._end_session(db, old_session)
            return self._new_session(db, self._account(db, row["email"]))

    def _let_in(self, db, profile: str, tutor: int) -> None:
        db.execute(
            "INSERT OR IGNORE INTO tutor_access VALUES (?, ?, ?)",
            (profile, tutor, self.now()),
        )

    def confirm(
        self,
        token: str,
        *,
        wording: str,
        nickname: str,
        student_email: str | None,
        allow_tutor: bool,
        profile: str | None = None,
        old_session: str | None = None,
    ) -> tuple[str, str | None]:
        """A parent's yes: use up the link, make the profile (or take one they have,
        *profile*), and keep who agreed, when and to which wording. Returns the
        parent's new session id and a login token to mail to the student, if any."""
        if wording != CONSENT_NOW:
            raise LinkSpentError("the wording has changed since the page was opened")
        with self._write() as db:
            row = self._link(db, token)
            if row["purpose"] != "confirm":
                raise LinkSpentError("not a confirmation link")
            parent = self._account(db, row["email"])
            welcome = None
            if profile is None:
                profile = self._add_profile(db, nickname, parent, None)
                if student_email is not None:
                    welcome = self._set_student(db, parent, profile, student_email)
            else:
                self._require(db, parent, profile, "parent")
            self._agree(db, profile, row["email"], wording)
            if allow_tutor and row["tutor_id"] is not None:
                self._let_in(db, profile, row["tutor_id"])
            self._forget_request(db, row)
            self._end_session(db, old_session)
            return self._new_session(db, parent), welcome

    def _forget_request(self, db, link: sqlite3.Row) -> None:
        """The parent answered: drop the request, which takes its link with it, and any
        other they got about the same student, so that address isn't held on."""
        db.execute(
            "DELETE FROM requests WHERE id = ? "
            "OR (parent_email = ? AND student_email = ?)",
            (link["request_id"], link["email"], link["student_email"]),
        )

    def decline(self, token: str, *, never_again: bool) -> None:
        """A parent's no: forget the request, and the address too unless it asks to be
        kept off the list, which needs a hash of it."""
        with self._write() as db:
            row = self._link(db, token)
            if row["purpose"] != "confirm":
                raise LinkSpentError("not a confirmation link")
            self._forget_request(db, row)
            if never_again:
                db.execute(
                    "DELETE FROM requests WHERE parent_email = ?", (row["email"],)
                )
                db.execute(
                    "INSERT OR IGNORE INTO blocked VALUES (?, ?)",
                    (self._who("blocked", row["email"]), self.now()),
                )

    # ── sessions ──────────────────────────────────────────────────────────────

    def session(self, token: str) -> Session | None:
        """Whose session *token* is, or None if it has ended or never was."""
        now = self.now()
        with self._read() as db:
            row = db.execute(
                "SELECT account_id, email, device_profile, sessions.created_at, "
                "seen_at FROM sessions JOIN accounts ON accounts.id = account_id "
                "WHERE id_hash = ? AND seen_at > ? AND sessions.created_at > ?",
                (_hash(token), now - SESSION_IDLE, now - SESSION_MAX),
            ).fetchone()
        if row is None:
            return None
        if row["seen_at"] <= now - DAY:  # once a day is enough, and saves a write
            with self._write() as db:
                db.execute(
                    "UPDATE sessions SET seen_at = ? WHERE id_hash = ?",
                    (now, _hash(token)),
                )
                self._used(db, row["account_id"])
        return Session(
            row["account_id"],
            row["email"],
            row["device_profile"],
            row["created_at"],
            fresh=row["created_at"] > now - FRESH,
        )

    def log_out(self, token: str, *, everywhere: bool = False) -> None:
        with self._write() as db:
            if everywhere:
                db.execute(
                    "DELETE FROM sessions WHERE account_id = "
                    "(SELECT account_id FROM sessions WHERE id_hash = ?)",
                    (_hash(token),),
                )
            else:
                db.execute("DELETE FROM sessions WHERE id_hash = ?", (_hash(token),))

    def use_device_for(self, token: str, account: int, profile: str) -> None:
        """Save this browser's results to *profile* from now on."""
        with self._write() as db:
            self._require(db, account, profile, "parent", "student")
            db.execute(
                "UPDATE sessions SET device_profile = ? "
                "WHERE id_hash = ? AND account_id = ?",
                (profile, _hash(token), account),
            )

    # ── profiles ──────────────────────────────────────────────────────────────

    def profiles(self, account: int) -> list[Profile]:
        """Every profile *account* may see, with what it may see of each."""
        with self._read() as db:
            rows = db.execute(
                "SELECT p.id, p.label, s.email AS student, "
                "EXISTS (SELECT 1 FROM sessions WHERE account_id = p.student_id) "
                "AS seen, "
                "(SELECT count(*) FROM results WHERE profile_id = p.id) AS results "
                "FROM profiles p LEFT JOIN accounts s ON s.id = p.student_id "
                "WHERE p.parent_id = :a OR p.student_id = :a OR EXISTS "
                "(SELECT 1 FROM tutor_access WHERE profile_id = p.id "
                " AND tutor_id = :a) ORDER BY p.created_at, p.id",
                {"a": account},
            ).fetchall()
            out = []
            for row in rows:
                try:
                    role = self._role(db, account, row["id"])
                except NotYoursError:  # a tutor who hasn't taken the current terms
                    continue
                family = role != "tutor"
                tutors = db.execute(
                    "SELECT accounts.id, email FROM tutor_access "
                    "JOIN accounts ON accounts.id = tutor_id "
                    "WHERE profile_id = ? ORDER BY allowed_at",
                    (row["id"],),
                ).fetchall()
                out.append(
                    Profile(
                        id=row["id"],
                        label=row["label"],
                        role=role,
                        student=row["student"] if family else None,
                        student_seen=bool(row["seen"]) if family else False,
                        tutors=tuple(tuple(t) for t in tutors) if family else (),
                        results=row["results"],
                    )
                )
            return out

    def _set_student(self, db, parent: int, profile: str, email: str) -> str:
        """Give *profile* to the student at *email*; a login token to mail them."""
        self._count_mail(db, "welcome", address=email, account=parent)
        old = db.execute(
            "SELECT student_id FROM profiles WHERE id = ?", (profile,)
        ).fetchone()[0]
        student = self._account(db, email)
        db.execute(
            "UPDATE profiles SET student_id = ? WHERE id = ?", (student, profile)
        )
        if old != student:
            self._forget_devices(db, old, profile)
            self._drop_if_unused(db, [old])
        return self._new_link(db, "login", email, LOGIN_LINK)

    def rename(self, account: int, profile: str, nickname: str) -> None:
        with self._write() as db:
            self._require(db, account, profile, "parent", "student")
            db.execute(
                "UPDATE profiles SET label = ? WHERE id = ?", (label(nickname), profile)
            )

    def _forget_devices(self, db, account: int | None, profile: str) -> None:
        db.execute(
            "UPDATE sessions SET device_profile = NULL "
            "WHERE account_id = ? AND device_profile = ?",
            (account, profile),
        )

    def set_student(self, account: int, profile: str, email: str) -> str:
        with self._write() as db:
            self._require(db, account, profile, "parent")
            return self._set_student(db, account, profile, email)

    def remove_tutor(self, account: int, profile: str, tutor: int) -> None:
        """The parent or the student ends a tutor's access, or the tutor does."""
        with self._write() as db:
            role = self._role(db, account, profile)
            if role == "tutor" and tutor != account:
                raise NotYoursError("no such profile")
            db.execute(
                "DELETE FROM tutor_access WHERE profile_id = ? AND tutor_id = ?",
                (profile, tutor),
            )

    def delete_profile(self, account: int, profile: str) -> None:
        """Delete a profile and all that hangs on it, the agreement included."""
        with self._write() as db:
            self._require(db, account, profile, "parent", "student")
            people = db.execute(
                "SELECT parent_id, student_id FROM profiles WHERE id = ?", (profile,)
            ).fetchone()
            db.execute("DELETE FROM profiles WHERE id = ?", (profile,))
            self._drop_if_unused(db, people)

    def delete_account(self, account: int) -> None:
        """Delete an account, every profile it is the parent of, and one it agreed to
        for itself. A profile a parent agreed to stays with the parent, without the
        student's address."""
        with self._write() as db:
            students = db.execute(
                "SELECT student_id FROM profiles WHERE parent_id = ?", (account,)
            ).fetchall()
            email = db.execute(
                "SELECT email FROM accounts WHERE id = ?", (account,)
            ).fetchone()
            db.execute(
                "DELETE FROM profiles WHERE parent_id IS NULL AND student_id = ?",
                (account,),
            )
            db.execute("DELETE FROM accounts WHERE id = ?", (account,))
            if email is not None:
                db.execute(
                    "DELETE FROM requests WHERE :e IN (parent_email, student_email)",
                    {"e": email["email"]},
                )
            self._drop_if_unused(db, [s["student_id"] for s in students])

    # ── tutors ────────────────────────────────────────────────────────────────

    def _need_terms(self, db, account: int) -> None:
        if not db.execute(
            "SELECT 1 FROM tutor_terms WHERE account_id = ? AND wording = ?",
            (account, TUTOR_TERMS_NOW),
        ).fetchone():
            raise NoTermsError("the tutor terms come first")

    def has_terms(self, account: int) -> bool:
        with self._read() as db:
            try:
                self._need_terms(db, account)
            except NoTermsError:
                return False
            return True

    def accept_terms(self, account: int, wording: str) -> None:
        if wording != TUTOR_TERMS_NOW:
            raise NoTermsError("the terms have changed since the page was opened")
        with self._write() as db:
            db.execute(
                "INSERT OR IGNORE INTO tutor_terms VALUES (?, ?, ?)",
                (account, wording, self.now()),
            )

    def waiting(self, tutor: int) -> list[str]:
        """The parents' addresses this tutor typed that haven't answered yet."""
        with self._read() as db:
            return [
                r[0]
                for r in db.execute(
                    "SELECT DISTINCT parent_email FROM requests "
                    "WHERE tutor_id = ? AND expires_at > ? ORDER BY parent_email",
                    (tutor, self.now()),
                )
            ]

    # ── results ───────────────────────────────────────────────────────────────

    def results(self, account: int, profile: str) -> list[Record]:
        with self._read() as db:
            self._role(db, account, profile)
            return self._results(db, profile)

    def _results(self, db, profile: str) -> list[Record]:
        return [
            Record(
                skill=r["skill"],
                result=r["result"],
                day=r["day"],
                how=r["how"],
                source=r["source"],
                marks=None if r["got"] is None else (r["got"], r["out_of"]),
                scaffolded=bool(r["scaffolded"]),
            )
            for r in db.execute(
                "SELECT * FROM results WHERE profile_id = ? ORDER BY seq",
                (profile,),
            )
        ]

    def save(
        self,
        account: int,
        profile: str,
        put: Iterable[Record],
        removed: Iterable[tuple[str, str]],
    ) -> list[Record]:
        """Apply a device's changes, removals first; everything the profile then
        holds, which the device takes in place of its own."""
        with self._write() as db:
            self._require(db, account, profile, "parent", "student")
            db.executemany(
                "DELETE FROM results WHERE profile_id = ? AND source = ? AND skill = ?",
                [(profile, *key) for key in removed],
            )
            last = db.execute(
                "SELECT coalesce(max(seq), 0) FROM results WHERE profile_id = ?",
                (profile,),
            ).fetchone()[0]
            db.executemany(
                "INSERT OR REPLACE INTO results VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                [
                    (
                        profile,
                        r.source,
                        r.skill,
                        r.result,
                        r.day,
                        r.how,
                        *(r.marks or (None, None)),
                        int(r.scaffolded),
                        seq,
                    )
                    for seq, r in enumerate(put, last + 1)
                ],
            )
            out = self._results(db, profile)
            if len(out) > MAX_PER_PROFILE:
                raise TooManyRecordsError(f"more than {MAX_PER_PROFILE} results")
            return out

    def download(self, account: int, profile: str) -> dict[str, Any]:
        """Everything held about *profile*, for its parent or student."""
        with self._read() as db:
            self._require(db, account, profile, "parent", "student")
            row = db.execute(
                "SELECT label, p.created_at, a.email AS parent, s.email AS student "
                "FROM profiles p LEFT JOIN accounts a ON a.id = p.parent_id "
                "LEFT JOIN accounts s ON s.id = p.student_id WHERE p.id = ?",
                (profile,),
            ).fetchone()
            return {
                "nickname": row["label"],
                "created": _iso(row["created_at"]),
                "parent": row["parent"],
                "student": row["student"],
                "agreements": [
                    {
                        "by": c["agreed_by"],
                        "at": _iso(c["agreed_at"]),
                        "wording": c["wording"],
                    }
                    for c in db.execute(
                        "SELECT * FROM consents WHERE profile_id = ? ORDER BY id",
                        (profile,),
                    )
                ],
                "tutors": [
                    {"email": t["email"], "since": _iso(t["allowed_at"])}
                    for t in db.execute(
                        "SELECT email, allowed_at FROM tutor_access JOIN accounts "
                        "ON accounts.id = tutor_id WHERE profile_id = ?",
                        (profile,),
                    )
                ],
                "results": [r.as_json() for r in self._results(db, profile)],
            }


def _iso(at: int) -> str:
    return datetime.fromtimestamp(at, UTC).isoformat()
