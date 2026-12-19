"""
The machine-wide heavy lock: heavy.lock in git's common directory, so every
worktree queues on it. finish.py takes it in-process with `held()`; heavy.sh
runs a command under it with

    uv run python tools/dev/heavylock.py run -- CMD ...
    uv run python tools/dev/heavylock.py status      # who holds it, until when

A second heavy run waits rather than running alongside (7.8 GB of RAM).

The lock is a lease with a holder: whoever takes it writes heavy.holder.json
beside it (worktree, branch, command, pid, start, expected finish), and a run
that has to wait prints that, again whenever the holder changes. The expected
finish is the last successful run of the same command, from heavy.history.jsonl
(also in the common directory, one line per finished run). The file lock stays
the truth: a holder record whose process is gone, or found while the lock is
free, is stale and ignored.
"""

from __future__ import annotations

import fcntl
import json
import os
import shlex
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
POLL_SECONDS = 5.0
HISTORY_KEEP = 500  # lines of heavy.history.jsonl kept


def common_dir() -> Path:
    """git's common directory: the same for every worktree of the repo."""
    return Path(
        subprocess.run(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    )


class UsageError(ValueError):
    """heavylock.py was called with arguments it doesn't take."""


@dataclass
class Holder:
    worktree: str
    branch: str
    command: str
    pid: int
    started: float  # epoch seconds
    expected: float | None  # expected run length in seconds, None if never run
    basis: str  # where `expected` came from


@dataclass
class Lease:
    """What `held()` yields: set `ok = False` if the run failed, so its time
    isn't used to estimate the next one."""

    holder: Holder
    ok: bool = True


def _branch() -> str:
    proc = subprocess.run(
        ["git", "rev-parse", "--abbrev-ref", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    return proc.stdout.strip() or "?"


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _span(seconds: float) -> str:
    m = round(seconds / 60)
    if m < 1:
        return f"{seconds:.0f} s"
    if m < 60:
        return f"{m} min"
    return f"{m // 60} h {m % 60:02d} min"


def _clock(t: float) -> str:
    return time.strftime("%H:%M", time.localtime(t))


def estimate(command: str, history: Path) -> tuple[float | None, str]:
    """The last successful run of `command`: (seconds, how we know)."""
    if not history.exists():
        return None, "no earlier run recorded"
    for line in reversed(history.read_text().splitlines()):
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue  # a line cut short by a crash; the rest still counts
        if rec.get("command") == command and rec.get("ok"):
            when = time.strftime("%Y-%m-%d %H:%M", time.localtime(rec["started"]))
            return rec["seconds"], f"its last run took {_span(rec['seconds'])}, {when}"
    return None, "no earlier successful run recorded"


def read_holder(holder_file: Path) -> Holder | None:
    """The recorded holder, or None if there is none or its process is gone."""
    try:
        h = Holder(**json.loads(holder_file.read_text()))
    except (FileNotFoundError, json.JSONDecodeError, TypeError):
        return None
    return h if _alive(h.pid) else None


def describe(h: Holder | None, now: float | None = None) -> str:
    if h is None:
        return (
            "held, but no holder recorded (a run from a checkout without "
            "tools/dev/heavylock.py's holder record?)"
        )
    now = now or time.time()
    head = (
        f"held by {h.worktree} ({h.branch}), pid {h.pid}: `{h.command}`, "
        f"since {_clock(h.started)} ({_span(now - h.started)} ago)"
    )
    if h.expected is None:
        return f"{head}; no estimate ({h.basis})"
    end = h.started + h.expected
    when = (
        f"expected done ~{_clock(end)} (in {_span(end - now)})"
        if end >= now
        else f"overdue: expected done ~{_clock(end)}, {_span(now - end)} ago"
    )
    return f"{head}; {when}, as {h.basis}"


def _write_atomic(path: Path, text: str) -> None:
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text)
    tmp.replace(path)


def _append_history(history: Path, rec: dict) -> None:
    lines = history.read_text().splitlines() if history.exists() else []
    lines = [*lines, json.dumps(rec)][-HISTORY_KEEP:]
    _write_atomic(history, "\n".join(lines) + "\n")


@contextmanager
def held(
    command: str,
    lock: Path | None = None,
    out=sys.stdout,
    poll: float = POLL_SECONDS,
) -> Iterator[Lease]:
    """Hold the heavy lock for the body, waiting (and saying who for) if it's
    taken. `command` names the run, for waiters and for the next estimate."""
    lock = lock or common_dir() / "heavy.lock"
    holder_file = lock.with_name("heavy.holder.json")
    history = lock.with_name("heavy.history.jsonl")
    lock.parent.mkdir(exist_ok=True)
    with open(lock, "w") as fh:
        waited, said = False, None
        while True:
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                h = read_holder(holder_file)
                # say it again only when the holder changes, not every poll
                if not waited or (h and h.pid) != said:
                    print(
                        f"  waiting for the heavy lock: {describe(h)}",
                        file=out,
                        flush=True,
                    )
                    waited, said = True, h and h.pid
                time.sleep(poll)
        expected, basis = estimate(command, history)
        lease = Lease(
            Holder(
                worktree=str(ROOT),
                branch=_branch(),
                command=command,
                pid=os.getpid(),
                started=time.time(),
                expected=expected,
                basis=basis,
            )
        )
        _write_atomic(holder_file, json.dumps(asdict(lease.holder)))
        if waited:
            print("  got the heavy lock", file=out, flush=True)
        try:
            yield lease
        except BaseException:
            lease.ok = False
            raise
        finally:
            h = lease.holder
            _append_history(
                history,
                {
                    "command": h.command,
                    "started": h.started,
                    "seconds": round(time.time() - h.started, 1),
                    "ok": lease.ok,
                    "worktree": h.worktree,
                    "branch": h.branch,
                },
            )
            holder_file.unlink(missing_ok=True)


def status(lock: Path | None = None) -> str:
    lock = lock or common_dir() / "heavy.lock"
    if not lock.exists():
        return "free"
    with open(lock) as fh:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return describe(read_holder(lock.with_name("heavy.holder.json")))
        fcntl.flock(fh, fcntl.LOCK_UN)
    return "free"


def main(argv: list[str]) -> int:
    if argv == ["status"]:
        print(status())
        return 0
    if argv[:1] != ["run"] or argv[1:2] != ["--"] or len(argv) < 3:
        raise UsageError("usage: heavylock.py run -- CMD ... | heavylock.py status")
    cmd = argv[2:]
    with held(shlex.join(cmd)) as lease:
        code = subprocess.run(cmd).returncode
        lease.ok = code == 0
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
