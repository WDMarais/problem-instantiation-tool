"""Encrypted copies of the accounts database, and getting one back.

    python -m accounts.backup make --db accounts.db --to FOLDER --recipients PUBLIC.txt
    python -m accounts.backup restore FILE --identity KEY.txt --db new.db

``make`` encrypts with the ``age`` program to public keys only, so the machine that
makes backups can't read them; the private key is kept elsewhere. Nothing readable is
written to disk on the way. Logins, links, unanswered requests and sending counts are
left out: a backup is for profiles, and a restored one logs nobody in.

A profile deleted since the backup was made comes back with a restore. Delete it again.
"""

from __future__ import annotations

import argparse
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from contextlib import closing, contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

from accounts.store import SCHEMA_VERSION, SchemaVersionError

KEEP = timedelta(days=30)  # the privacy text names this number
_STAMP = "%Y%m%dT%H%M%SZ"
_NAME = re.compile(r"accounts-(\d{8}T\d{6}Z)\.db\.age")
_LEFT_OUT = ("links", "requests", "sessions", "sends")


class BackupError(RuntimeError):
    """A backup couldn't be made or restored. What was there before is untouched."""


def _age(*args: str | Path, data: bytes) -> bytes:
    try:
        done = subprocess.run(["age", *args], input=data, capture_output=True)
    except FileNotFoundError:
        raise BackupError("the age program isn't installed") from None
    if done.returncode:
        raise BackupError(done.stderr.decode(errors="replace").strip())
    return done.stdout


@contextmanager
def _placed(path: Path, data: bytes) -> Iterator[Path]:
    """``data`` in a file beside ``path``, on disk and readable by its owner only, for
    the caller to move into place."""
    handle, name = tempfile.mkstemp(dir=path.parent, prefix=".accounts-")
    try:
        with os.fdopen(handle, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        yield Path(name)
    finally:
        Path(name).unlink(missing_ok=True)


def _checked(db: sqlite3.Connection) -> None:
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if version != SCHEMA_VERSION:
        raise SchemaVersionError(f"version {version}, not {SCHEMA_VERSION}")
    if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise BackupError("the database is damaged")
    if db.execute("PRAGMA foreign_key_check").fetchall():
        raise BackupError("the database has rows that point at nothing")


def _copy(path: Path) -> bytes:
    """The database as it stands at one moment, less what a backup leaves out."""
    if not path.is_file():
        raise BackupError(f"no database at {path}")
    with (
        closing(sqlite3.connect(path, timeout=30)) as live,
        closing(sqlite3.connect(":memory:", isolation_level=None)) as copy,
    ):
        live.backup(copy)
        for table in _LEFT_OUT:
            copy.execute(f"DELETE FROM {table}")
        copy.execute("VACUUM")  # or the deleted rows would still be in the pages
        _checked(copy)
        return copy.serialize()


def make(db: Path, folder: Path, recipients: Path, now: datetime) -> Path:
    """Write a new backup into ``folder``, then drop those older than ``KEEP``. If the
    new one fails, the old ones stay, whatever their age."""
    sealed = _age("--encrypt", "-R", recipients, data=_copy(db))
    folder.mkdir(parents=True, exist_ok=True, mode=0o700)
    out = folder / f"accounts-{now.astimezone(UTC):{_STAMP}}.db.age"
    with _placed(out, sealed) as ready:
        ready.replace(out)
    for old in folder.iterdir():
        name = _NAME.fullmatch(old.name)
        if name and _made(name[1]) < now - KEEP:
            old.unlink()
    return out


def _made(stamp: str) -> datetime:
    return datetime.strptime(stamp, _STAMP).replace(tzinfo=UTC)


def restore(backup: Path, identity: Path, db: Path) -> None:
    """Decrypt ``backup`` into a new database at ``db``, never over an old one."""
    # a journal left by another database would be played back into this one
    for there in (db, *(Path(f"{db}{end}") for end in ("-journal", "-wal", "-shm"))):
        if there.exists():
            raise BackupError(f"{there} is already there; move it away first")
    if not backup.is_file():
        raise BackupError(f"no backup at {backup}")
    plain = _age("--decrypt", "-i", identity, data=backup.read_bytes())
    if not plain:  # sqlite can't be handed nothing
        raise BackupError("the backup is empty")
    with closing(sqlite3.connect(":memory:")) as copy:
        try:
            copy.deserialize(plain)
            _checked(copy)
        except sqlite3.DatabaseError as e:
            raise BackupError(f"not a database: {e}") from None
    db.parent.mkdir(parents=True, exist_ok=True)
    with _placed(db, plain) as ready:
        try:
            os.link(ready, db)  # unlike a rename, refuses if db has appeared since
        except FileExistsError:
            raise BackupError(f"{db} is already there; move it away first") from None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m accounts.backup")
    todo = parser.add_subparsers(dest="todo", required=True)
    making = todo.add_parser("make", help="write an encrypted backup, drop old ones")
    making.add_argument("--db", type=Path, required=True)
    making.add_argument("--to", type=Path, required=True, metavar="FOLDER")
    making.add_argument("--recipients", type=Path, required=True, metavar="PUBLIC_KEYS")
    back = todo.add_parser("restore", help="decrypt a backup into a new database")
    back.add_argument("backup", type=Path)
    back.add_argument("--identity", type=Path, required=True, metavar="PRIVATE_KEY")
    back.add_argument("--db", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.todo == "make":
            print(make(args.db, args.to, args.recipients, datetime.now(UTC)))
        else:
            restore(args.backup, args.identity, args.db)
            print(args.db)
    except (BackupError, SchemaVersionError, OSError, sqlite3.Error) as e:
        print(f"backup: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
