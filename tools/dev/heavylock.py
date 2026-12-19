"""
The machine-wide heavy lock: heavy.lock in git's common directory, so every
worktree queues on it. finish.py takes it in-process with `held()`; heavy.sh
runs a command under it with

    uv run python tools/dev/heavylock.py run -- CMD ...

A second heavy run waits rather than running alongside (7.8 GB of RAM).
"""

from __future__ import annotations

import fcntl
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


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


@contextmanager
def held(lock: Path | None = None, out=sys.stdout) -> Iterator[None]:
    """Hold the heavy lock for the body, waiting (and saying so) if it's taken."""
    lock = lock or common_dir() / "heavy.lock"
    lock.parent.mkdir(exist_ok=True)
    with open(lock, "w") as fh:
        try:
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("  waiting for another session's heavy run ...", file=out, flush=True)
            fcntl.flock(fh, fcntl.LOCK_EX)
        yield


def main(argv: list[str]) -> int:
    if argv[:1] != ["run"] or argv[1:2] != ["--"] or len(argv) < 3:
        raise UsageError("usage: heavylock.py run -- CMD ...")
    cmd = argv[2:]
    with held():
        return subprocess.run(cmd).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
