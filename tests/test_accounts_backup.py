"""Backups of the accounts database: unreadable where they are made, and they come back.
Uses the real ``age`` program."""

from __future__ import annotations

import shutil
import sqlite3
import stat
import subprocess
from datetime import UTC, date, datetime, timedelta

import pytest

from accounts import backup
from accounts.backup import KEEP, BackupError, make, restore
from accounts.records import record
from accounts.store import SchemaVersionError, Store
from accounts.wording import CONSENT_NOW

pytestmark = pytest.mark.skipif(
    not shutil.which("age"), reason="the age program isn't installed"
)
NOW = datetime(2026, 12, 29, 8, tzinfo=UTC)
RAW = {
    "skill": "node:solve.zero_product",
    "result": "passed",
    "date": "2026-12-29",
    "how": "checked",
    "from": "check/sequences/417",
}


def _keys(folder, name):
    private, public = folder / f"{name}.txt", folder / f"{name}.pub"
    subprocess.run(["age-keygen", "-o", private], check=True, capture_output=True)
    made = subprocess.run(
        ["age-keygen", "-y", private], check=True, capture_output=True
    )
    public.write_bytes(made.stdout)
    return private, public


@pytest.fixture
def keys(tmp_path):
    return _keys(tmp_path, "key")


@pytest.fixture
def store(tmp_path):
    return Store(tmp_path / "live" / "accounts.db", NOW.timestamp)


@pytest.fixture
def family(store):
    """(parent's account, profile id, parent's session), with one result saved."""
    session, _ = store.confirm(
        store.ask_parent("parent@x.org", "c"),
        wording=CONSENT_NOW,
        nickname="Sam",
        student_email="student@x.org",
        allow_tutor=False,
    )
    account = store.session(session).account_id
    [profile] = store.profiles(account)
    store.save(account, profile.id, [record(RAW, date(2026, 12, 29))], [])
    return account, profile.id, session


def _rows(path, table):
    with sqlite3.connect(path) as db:
        return db.execute(f"SELECT * FROM {table}").fetchall()


def test_a_restored_backup_has_the_profile_and_its_results(
    store, family, keys, tmp_path
):
    account, profile, _ = family
    before = store.download(account, profile)
    made = make(store.path, tmp_path / "b", keys[1], NOW)
    restore(made, keys[0], tmp_path / "new" / "accounts.db")
    back = Store(tmp_path / "new" / "accounts.db", NOW.timestamp)
    assert back.download(account, profile) == before
    assert before["results"]
    assert stat.S_IMODE(back.path.stat().st_mode) == 0o600


def test_a_restore_logs_nobody_in_and_keeps_every_never_again(
    store, family, keys, tmp_path
):
    store.ask_login("parent@x.org", "c")
    store.ask_parent("other@x.org", "c", student="waiting@x.org")
    store.decline(store.ask_parent("never@x.org", "c"), never_again=True)
    made = make(store.path, tmp_path / "b", keys[1], NOW)
    new = tmp_path / "accounts.db"
    restore(made, keys[0], new)
    for table in ("sessions", "links", "requests", "sends"):
        assert _rows(store.path, table) and _rows(new, table) == []
    for gone in (b"other@x.org", b"waiting@x.org"):
        assert gone in store.path.read_bytes()
        assert gone not in new.read_bytes()
    assert Store(new, NOW.timestamp).session(family[2]) is None
    assert _rows(new, "blocked") == _rows(store.path, "blocked") != []


def test_a_backup_shows_nothing_and_leaves_nothing_else_behind(
    store, family, keys, tmp_path
):
    live = store.path.read_bytes()
    made = make(store.path, tmp_path / "b", keys[1], NOW)
    assert made.name == "accounts-20261229T080000Z.db.age"
    assert list(made.parent.iterdir()) == [made]
    assert stat.S_IMODE(made.stat().st_mode) == 0o600
    sealed = made.read_bytes()
    assert sealed.startswith(b"age-encryption.org/v1")
    assert b"x.org" not in sealed and b"SQLite" not in sealed
    assert store.path.read_bytes() == live


def test_only_the_right_key_opens_it(store, keys, tmp_path):
    made = make(store.path, tmp_path / "b", keys[1], NOW)
    other, _ = _keys(tmp_path, "other")
    for key in (other, keys[1]):
        with pytest.raises(BackupError):
            restore(made, key, tmp_path / "new.db")
    assert not (tmp_path / "new.db").exists()


def test_a_changed_or_cut_backup_is_refused(store, keys, tmp_path):
    made = make(store.path, tmp_path / "b", keys[1], NOW)
    sealed = made.read_bytes()
    for bad in (sealed[:-1] + bytes([sealed[-1] ^ 1]), sealed[: len(sealed) // 2]):
        made.write_bytes(bad)
        with pytest.raises(BackupError):
            restore(made, keys[0], tmp_path / "new.db")
    assert not (tmp_path / "new.db").exists()


@pytest.mark.parametrize("plain", [b"", b"hello" * 200])
def test_something_else_that_was_encrypted_is_refused(keys, tmp_path, plain):
    sealed = tmp_path / "x.age"
    sealed.write_bytes(backup._age("-R", keys[1], data=plain))
    with pytest.raises((BackupError, SchemaVersionError)):
        restore(sealed, keys[0], tmp_path / "new.db")
    assert not (tmp_path / "new.db").exists()


@pytest.mark.parametrize("end", ["", "-journal", "-wal"])
def test_a_restore_never_goes_over_what_is_there(store, keys, tmp_path, end):
    made = make(store.path, tmp_path / "b", keys[1], NOW)
    there = tmp_path / f"new.db{end}"
    there.write_bytes(b"mine")
    with pytest.raises(BackupError):
        restore(made, keys[0], tmp_path / "new.db")
    assert there.read_bytes() == b"mine"


def test_backups_go_after_30_days_and_other_files_stay(store, keys, tmp_path):
    folder = tmp_path / "b"
    first = make(store.path, folder, keys[1], NOW)
    (folder / "notes.txt").write_text("mine")
    second = make(store.path, folder, keys[1], NOW + KEEP)
    assert first.exists()  # 30 days old to the second
    third = make(store.path, folder, keys[1], NOW + KEEP + timedelta(seconds=1))
    assert set(folder.iterdir()) == {second, third, folder / "notes.txt"}


def test_a_failed_backup_drops_no_old_one(store, keys, tmp_path):
    first = make(store.path, tmp_path / "b", keys[1], NOW)
    bad = tmp_path / "bad.pub"
    bad.write_text("not a key\n")
    with pytest.raises(BackupError):
        make(store.path, tmp_path / "b", bad, NOW + 2 * KEEP)
    assert list(first.parent.iterdir()) == [first]


def test_a_missing_database_is_an_error_and_is_not_made(keys, tmp_path):
    with pytest.raises(BackupError):
        make(tmp_path / "none.db", tmp_path / "b", keys[1], NOW)
    assert not (tmp_path / "none.db").exists()


def test_a_machine_without_age_is_told_so(store, keys, tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(BackupError, match="isn't installed"):
        make(store.path, tmp_path / "b", keys[1], NOW)


def test_the_commands(store, family, keys, tmp_path, capsys):
    private, public = map(str, keys)
    make_ = ["make", "--db", str(store.path), "--to", str(tmp_path / "b")]
    assert backup.main([*make_, "--recipients", public]) == 0
    made = capsys.readouterr().out.strip()
    back = ["restore", made, "--identity", private, "--db", str(tmp_path / "new.db")]
    assert backup.main(back) == 0
    assert backup.main(back) == 1
    assert "already there" in capsys.readouterr().err
