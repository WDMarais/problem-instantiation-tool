"""The heavy lock (tools/dev/heavylock.py): a second run waits for the first and
says who holds it and until when; each finished run is recorded so the next run
of the same command has an estimate."""

from __future__ import annotations

import fcntl
import io
import json
import os
import sys
import threading
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "dev"))
import heavylock  # noqa: E402


def _history(lock: Path) -> list[dict]:
    path = lock.with_name("heavy.history.jsonl")
    return [json.loads(ln) for ln in path.read_text().splitlines()]


def test_free_lock_is_taken_without_waiting(tmp_path):
    out = io.StringIO()
    with heavylock.held("cmd a", tmp_path / "heavy.lock", out=out):
        pass
    assert out.getvalue() == ""


def test_holder_is_recorded_while_held_and_cleared_after(tmp_path):
    lock = tmp_path / "heavy.lock"
    holder = tmp_path / "heavy.holder.json"
    with heavylock.held("cmd a", lock) as lease:
        h = heavylock.read_holder(holder)
        assert h == lease.holder
        assert (h.command, h.pid) == ("cmd a", os.getpid())
        assert h.expected is None
        assert heavylock.status(lock).startswith(f"held by {h.worktree}")
    assert not holder.exists()
    assert heavylock.status(lock) == "free"


def test_finished_runs_estimate_the_next_run_of_the_same_command(tmp_path):
    lock = tmp_path / "heavy.lock"
    with heavylock.held("cmd a", lock):
        time.sleep(0.2)
    with heavylock.held("cmd b", lock):  # a different command doesn't count
        pass
    with heavylock.held("cmd a", lock) as lease:
        assert lease.holder.expected >= 0.2
        assert "its last run took" in lease.holder.basis
    assert [r["command"] for r in _history(lock)] == ["cmd a", "cmd b", "cmd a"]


def test_failed_runs_are_recorded_but_not_used_to_estimate(tmp_path):
    lock = tmp_path / "heavy.lock"
    with pytest.raises(RuntimeError), heavylock.held("cmd a", lock):
        raise RuntimeError
    with heavylock.held("cmd a", lock) as lease:
        lease.ok = False
    with heavylock.held("cmd a", lock) as lease:
        assert lease.holder.expected is None
        assert lease.holder.basis == "no earlier successful run recorded"
    assert [r["ok"] for r in _history(lock)] == [False, False, True]


def test_waiter_is_told_who_holds_it_and_until_when(tmp_path):
    lock = tmp_path / "heavy.lock"
    out = io.StringIO()
    first_in, release, second_in = (
        threading.Event(),
        threading.Event(),
        threading.Event(),
    )

    def first():
        with heavylock.held("cmd a", lock):
            first_in.set()
            release.wait(5)

    def second():
        with heavylock.held("cmd b", lock, out=out, poll=0.05):
            second_in.set()

    lock.with_name("heavy.history.jsonl").write_text(
        json.dumps({"command": "cmd a", "started": 0, "seconds": 600, "ok": True})
        + "\n"
    )
    t1 = threading.Thread(target=first)
    t1.start()
    first_in.wait(5)
    t2 = threading.Thread(target=second)
    t2.start()
    time.sleep(0.3)
    assert not second_in.is_set()
    release.set()
    t1.join(5)
    t2.join(5)
    assert second_in.is_set()
    lines = out.getvalue().splitlines()
    assert len(lines) == 2, lines  # said once while waiting, not every poll
    assert "`cmd a`" in lines[0]
    assert "expected done" in lines[0] and "its last run took 10 min" in lines[0]
    assert lines[1] == "  got the heavy lock"


def test_lock_held_without_a_record_still_waits(tmp_path):
    """An older heavy.sh (a bare flock) writes no holder: say so, still wait."""
    lock = tmp_path / "heavy.lock"
    out = io.StringIO()
    got = threading.Event()
    with open(lock, "w") as other:
        fcntl.flock(other, fcntl.LOCK_EX)

        def second():
            with heavylock.held("cmd b", lock, out=out, poll=0.05):
                got.set()

        t = threading.Thread(target=second)
        t.start()
        time.sleep(0.3)
        assert not got.is_set()
        assert "no holder recorded" in out.getvalue()
    t.join(5)
    assert got.is_set()


def test_a_dead_holders_record_is_ignored(tmp_path):
    holder = tmp_path / "heavy.holder.json"
    dead = heavylock.Holder("w", "b", "c", 2**22 + 12345, 0.0, None, "")
    holder.write_text(json.dumps(dead.__dict__))
    assert heavylock.read_holder(holder) is None


def test_describe_overdue():
    h = heavylock.Holder("w", "b", "c", 1, 1000.0, 60.0, "its last run took 1 min")
    assert "overdue" in heavylock.describe(h, now=1000.0 + 600)


def test_run_needs_a_command():
    with pytest.raises(heavylock.UsageError):
        heavylock.main(["run", "--"])
