"""
Local dev server ports. pit's servers use 8790–8799 by convention; a checkout's
server takes the first one it can bind, and records it in ``var/server.port`` so
the other tools in that checkout (a worktree has its own ``var/``) find it.

    uv run python tools/dev/devport.py free      # first bindable port in range
    uv run python tools/dev/devport.py current   # this checkout's server port

A bind test, not a listing: it sees every listener, whoever owns it.
"""

from __future__ import annotations

import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PORT_FILE = ROOT / "var" / "server.port"
RANGE = range(8790, 8800)


class NoFreePortError(RuntimeError):
    """Every port in pit's range is taken."""


class NoServerError(RuntimeError):
    """This checkout has no server recorded; start one with tools/dev/server.sh."""


def free() -> int:
    for port in RANGE:
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise NoFreePortError(f"ports {RANGE.start}–{RANGE.stop - 1} are all taken")


def current() -> int:
    if not PORT_FILE.exists():
        raise NoServerError(
            f"no {PORT_FILE.relative_to(ROOT)}; run tools/dev/server.sh"
        )
    return int(PORT_FILE.read_text())


def base_url() -> str:
    return f"http://localhost:{current()}"


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd not in ("free", "current"):
        sys.exit("usage: devport.py free|current")
    print(free() if cmd == "free" else current())
