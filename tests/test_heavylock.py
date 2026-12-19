"""The heavy lock (tools/dev/heavylock.py): a second run waits for the first and
says so; the lock is free again afterwards."""

from __future__ import annotations

import fcntl
import io
import sys
import threading
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "dev"))
import heavylock  # noqa: E402


def test_free_lock_is_taken_without_waiting(tmp_path):
    out = io.StringIO()
    with heavylock.held(tmp_path / "heavy.lock", out=out):
        pass
    assert out.getvalue() == ""


def test_taken_lock_waits_and_says_so(tmp_path):
    lock = tmp_path / "heavy.lock"
    out = io.StringIO()
    got = threading.Event()
    with open(lock, "w") as other:
        fcntl.flock(other, fcntl.LOCK_EX)

        def second():
            with heavylock.held(lock, out=out):
                got.set()

        t = threading.Thread(target=second)
        t.start()
        time.sleep(0.3)
        assert not got.is_set()
        assert "waiting for another session's heavy run" in out.getvalue()
    t.join(5)
    assert got.is_set()


def test_run_needs_a_command():
    with pytest.raises(heavylock.UsageError):
        heavylock.main(["run", "--"])
