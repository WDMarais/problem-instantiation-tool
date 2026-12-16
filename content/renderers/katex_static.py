"""
Static KaTeX rendering — turn ``$…$`` / ``$$…$$`` math into pre-rendered HTML
so a sheet is fully self-contained (no CDN, no client-side JS, no external
fonts). This is what makes the printable / emailable artifact robust offline.

All KaTeX work is delegated to ``tools/katex/prerender.ts`` (run under Deno),
which is the single place that touches KaTeX — pinned in ``tools/katex/deno.json``
as ``npm:katex@0.16.11``. Nothing is vendored or committed; Deno resolves the
pinned package into a gitignored ``node_modules`` on first run.

Entry points:

- :func:`inline_style` — the KaTeX stylesheet with every font embedded as a
  base64 ``woff2`` data URI, wrapped in ``<style>``. Drop into ``<head>`` in
  place of the CDN ``<link>``/``<script>`` block.
- :func:`stylesheet` / :func:`font` — the same stylesheet and fonts as files, for
  a site that links them once rather than sending them with every page.
- :func:`prerender_body` — replace each math span in a body HTML string with
  static KaTeX markup, rendered in one call to a Deno this process keeps running
  (``prerender.ts serve``): starting Deno took ~0.1 s of every page.

A tex string that fails to parse raises :class:`KatexRenderError` — the build
is loud rather than silently shipping a broken glyph (project house rule).
"""

from __future__ import annotations

import json
import os
import re
import selectors
import shutil
import subprocess
import tempfile
import threading
import time
from functools import lru_cache
from html import unescape as _unescape
from pathlib import Path

_TOOL = Path(__file__).resolve().parents[2] / "tools" / "katex"
_CONFIG = _TOOL / "deno.json"
_SCRIPT = _TOOL / "prerender.ts"

# One combined pass: ``$$…$$`` (display, group 1) or ``$…$`` (inline, group 2,
# with any punctuation straight after it, group 3). Display is tried first so a
# display span is never mis-split as two inline ones.
_MATH = re.compile(r"\$\$(.+?)\$\$|\$(.+?)\$([,.;:!?)]*)", re.DOTALL)

# KaTeX's inline span ends in an inline-block, and Chrome will break the line
# between it and a "," that follows, leaving the comma alone at the start of the
# next line (a word joiner, U+2060, does not stop it). So inline math and the
# punctuation after it go in one unbreakable span.
_JOINED = '<span style="white-space:nowrap">{}{}</span>'


class KatexRenderError(RuntimeError):
    """A math span failed to render under the pinned KaTeX."""


class KatexTimeout(RuntimeError):
    """Deno didn't finish a KaTeX call in time, and was stopped."""


# A page's render takes well under a second, and the biggest (a class print) a few
# seconds. Past this the call is stuck, not slow: it is killed so it can't hold one of
# the site's workers for good. Long enough for the first run's fetch of the package.
DENO_TIMEOUT_S = 120


@lru_cache(maxsize=1)
def _deno_bin() -> str:
    exe = shutil.which("deno") or str(Path.home() / ".deno" / "bin" / "deno")
    if not Path(exe).exists():
        raise RuntimeError(
            "deno not found — install it (https://deno.land) to render sheets; "
            "the static KaTeX pipeline runs under Deno (see tools/katex/)."
        )
    return exe


def _deno(mode: str, stdin: str | None = None) -> str:
    try:
        proc = subprocess.run(
            [_deno_bin(), "run", "-A", "--config", str(_CONFIG), str(_SCRIPT), mode],
            input=stdin,
            capture_output=True,
            text=True,
            check=True,
            timeout=DENO_TIMEOUT_S,
        )
    except subprocess.TimeoutExpired as stuck:
        raise KatexTimeout(
            f"deno's KaTeX {mode!r} call ran past {DENO_TIMEOUT_S}s and was stopped"
        ) from stuck
    return proc.stdout


class KatexServerError(RuntimeError):
    """The kept-running Deno exited or broke its one-line-per-reply protocol."""


class _Server:
    """One ``prerender.ts serve`` per process, started on first use.

    A reply is one line. Any call that doesn't end with a whole reply (a timeout, an
    exit, or an exception raised into the wait, such as the seed sweep's alarm) kills
    the process, so the next call starts a fresh one rather than read a stale reply.
    A fork gets its own (the pid is checked); threads take turns (a lock). It is
    restarted every ``RECYCLE`` calls so nothing it holds grows for good.
    """

    RECYCLE = 5000

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._proc: subprocess.Popen[bytes] | None = None
        self._pid = 0
        self._calls = 0
        self._err = None

    def command(self) -> list[str]:
        return [
            _deno_bin(),
            "run",
            "-A",
            "--config",
            str(_CONFIG),
            str(_SCRIPT),
            "serve",
        ]

    def _start(self) -> subprocess.Popen[bytes]:
        self._err = tempfile.TemporaryFile()  # a pipe could fill and stall Deno
        proc = subprocess.Popen(
            self.command(),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=self._err,
        )
        self._proc, self._pid, self._calls = proc, os.getpid(), 0
        return proc

    def _stop(self) -> None:
        proc, self._proc = self._proc, None
        if proc is not None and self._pid == os.getpid():
            proc.kill()
            proc.wait()
            for pipe in (proc.stdin, proc.stdout):
                pipe.close()

    def _stderr(self) -> str:
        if self._err is None:
            return ""
        self._err.seek(0)
        return self._err.read().decode(errors="replace").strip()[-2000:]

    def render(self, jobs: list[dict]) -> list[str]:
        with self._lock:
            if self._pid != os.getpid():
                self._proc = None  # the parent's: not ours to kill or read
            if self._proc is None or self._calls >= self.RECYCLE:
                self._stop()
                self._start()
            proc = self._proc
            done = False
            try:
                proc.stdin.write(json.dumps(jobs).encode() + b"\n")
                proc.stdin.flush()
                line = self._read_line(proc)
                self._calls += 1
                done = True
            finally:
                if not done:
                    self._stop()
        return json.loads(line)

    def _read_line(self, proc: subprocess.Popen[bytes]) -> bytes:
        fd = proc.stdout.fileno()
        deadline = time.monotonic() + DENO_TIMEOUT_S
        chunks: list[bytes] = []
        with selectors.DefaultSelector() as sel:
            sel.register(fd, selectors.EVENT_READ)
            while True:
                left = deadline - time.monotonic()
                if left <= 0 or not sel.select(left):
                    raise KatexTimeout(
                        f"deno's KaTeX render ran past {DENO_TIMEOUT_S}s and was "
                        "stopped"
                    )
                chunk = os.read(fd, 1 << 16)
                if not chunk:
                    raise KatexServerError(
                        f"deno's KaTeX server exited: {self._stderr() or 'no stderr'}"
                    )
                chunks.append(chunk)
                if chunk.endswith(b"\n"):
                    return b"".join(chunks)


_SERVER = _Server()


@lru_cache(maxsize=1)
def inline_style() -> str:
    """The KaTeX CSS with fonts inlined as base64 woff2, as a ``<style>`` tag."""
    return _deno("style")


# ── the same stylesheet and fonts as files, for a site to link and cache ──────


class KatexFileNotFound(LookupError):
    """A KaTeX file was asked for that the pinned package doesn't ship."""


@lru_cache(maxsize=1)
def version() -> str:
    """The pinned KaTeX version, from ``tools/katex/deno.json``."""
    pin = json.loads(_CONFIG.read_text(encoding="utf-8"))["imports"]["katex"]
    return pin.rpartition("@")[2]


@lru_cache(maxsize=1)
def _dist() -> Path:
    return Path(_deno("dist"))


def stylesheet() -> bytes:
    """The KaTeX stylesheet, naming its fonts as ``fonts/<name>`` beside it."""
    return (_dist() / "katex.min.css").read_bytes()


@lru_cache(maxsize=1)
def _fonts() -> dict[str, Path]:
    return {p.name: p for p in (_dist() / "fonts").glob("*.woff2")}


def font(name: str) -> bytes:
    """One of the pinned package's woff2 fonts, looked up by name, never as a path."""
    try:
        return _fonts()[name].read_bytes()
    except KeyError:
        raise KatexFileNotFound(f"KaTeX {version()} has no font {name!r}") from None


def prerender_body(html: str) -> str:
    """Replace every ``$…$`` / ``$$…$$`` span in *html* with static KaTeX.

    Math is collected in document order, rendered in one Deno call, then
    substituted back. KaTeX output contains no ``$``, so the display pass never
    collides with the inline pass.
    """
    jobs: list[dict] = []

    def _collect(m: re.Match[str]) -> str:
        # Content is authored with HTML-escaped math bodies (``<``/``>``/``&`` →
        # entities, so a raw ``<`` isn't eaten by the HTML parser). KaTeX wants the
        # real characters (``<`` is a relation, ``&`` an array separator), so decode
        # the entities back before rendering. KaTeX's own output is proper HTML.
        if m.group(1) is not None:
            jobs.append({"tex": _unescape(m.group(1)), "display": True})
        else:
            jobs.append({"tex": _unescape(m.group(2)), "display": False})
        return m.group(0)

    _MATH.sub(_collect, html)
    if not jobs:
        return html

    rendered = _SERVER.render(jobs)
    for job, out in zip(jobs, rendered):
        if out.startswith("KaTeX FAIL:"):
            raise KatexRenderError(f"{out}  (tex: {job['tex']!r})")

    it = iter(rendered)

    def _place(m: re.Match[str]) -> str:
        out = next(it)
        return _JOINED.format(out, m.group(3)) if m.group(3) else out

    return _MATH.sub(_place, html)
