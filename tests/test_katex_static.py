"""The static KaTeX pass's own failure modes: what it raises when Deno misbehaves."""

import os
import signal
import subprocess
import sys

import pytest

from content.renderers import katex_static


def test_a_stuck_deno_call_is_stopped_and_named(monkeypatch):
    """A render that never returns would hold one of the site's workers for good; it
    is cut off at the timeout and raised as KatexTimeout, not a subprocess error."""
    seen = {}

    def stuck(*args, **kwargs):
        seen["timeout"] = kwargs.get("timeout")
        raise subprocess.TimeoutExpired(args[0], kwargs["timeout"])

    monkeypatch.setattr(katex_static, "_deno_bin", lambda: "deno")
    monkeypatch.setattr(katex_static.subprocess, "run", stuck)
    with pytest.raises(katex_static.KatexTimeout, match="render"):
        katex_static._deno("render", stdin="[]")
    assert seen["timeout"] == katex_static.DENO_TIMEOUT_S


def test_punctuation_after_inline_math_stays_on_its_line(monkeypatch):
    """A comma straight after inline math shares an unbreakable span with it, so it
    can't wrap to the start of the next line; display math and spaced text are left
    be."""

    def fake(jobs):
        return [f"<M{i}>" for i, _ in enumerate(jobs)]

    monkeypatch.setattr(katex_static._SERVER, "render", fake)
    out = katex_static.prerender_body("at $(3; -17)$, and $x$ then $$y$$, and $z$.")
    joined = '<span style="white-space:nowrap">{}</span>'.format
    assert out == f"at {joined('<M0>,')} and <M1> then <M2>, and {joined('<M3>.')}"


# ── the kept-running Deno ─────────────────────────────────────────────────────

# a stand-in server: answers each line with one "<n>" per job, after a delay
_ECHO = """
import json, sys, time
for line in sys.stdin:
    jobs = json.loads(line)
    time.sleep(jobs[0].get("wait", 0) if jobs else 0)
    print(json.dumps([f"<{i}>" for i, _ in enumerate(jobs)]), flush=True)
"""


class _Fake(katex_static._Server):
    def __init__(self, script: str = _ECHO) -> None:
        super().__init__()
        self.script = script

    def command(self) -> list[str]:
        return [sys.executable, "-c", self.script]


def test_the_server_answers_each_call_and_keeps_running():
    server = _Fake()
    assert server.render([{"tex": "x"}, {"tex": "y"}]) == ["<0>", "<1>"]
    pid = server._proc.pid
    assert server.render([{"tex": "z"}]) == ["<0>"]
    assert server._proc.pid == pid
    server._stop()


def test_a_stuck_server_is_stopped_and_the_next_call_starts_afresh(monkeypatch):
    """A render that never answers is cut off as KatexTimeout, and its process is
    killed, so a late reply can't be read as the next call's."""
    monkeypatch.setattr(katex_static, "DENO_TIMEOUT_S", 0.3)
    server = _Fake()
    with pytest.raises(katex_static.KatexTimeout, match="render"):
        server.render([{"tex": "x", "wait": 5}])
    assert server._proc is None
    assert server.render([{"tex": "x"}]) == ["<0>"]
    server._stop()


def test_an_alarm_raised_into_the_wait_leaves_no_stale_reply():
    """The seed sweep's alarm interrupts a page mid-render; the reply that comes
    later must not answer the next page's call."""

    class Alarm(Exception):
        pass

    def ring(*_):
        raise Alarm

    server = _Fake()
    previous = signal.signal(signal.SIGALRM, ring)
    try:
        signal.setitimer(signal.ITIMER_REAL, 0.2)
        with pytest.raises(Alarm):
            server.render([{"tex": "x", "wait": 0.6}, {"tex": "late"}])
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
    assert server.render([{"tex": "x"}]) == ["<0>"]
    server._stop()


def test_a_server_that_exits_is_named_with_its_stderr():
    server = _Fake("import sys; sys.stderr.write('no katex here'); sys.exit(3)")
    with pytest.raises(katex_static.KatexServerError, match="no katex here"):
        server.render([{"tex": "x"}])
    assert server._proc is None


def test_a_forked_child_starts_its_own_server():
    """A worker forked from a process with a running server (the sweep's pool, a
    uvicorn worker) must not share its pipes: it starts its own."""
    server = _Fake()
    server.render([{"tex": "x"}])
    parent = server._proc.pid
    pid = os.fork()
    if pid == 0:  # the child: exit 0 only if it got its own, working server
        ok = False
        try:
            ok = server.render([{"tex": "x"}]) == ["<0>"] and server._proc.pid != parent
        finally:
            os._exit(0 if ok else 1)
    _, status = os.waitpid(pid, 0)
    assert os.waitstatus_to_exitcode(status) == 0
    assert server.render([{"tex": "y"}]) == ["<0>"]
    assert server._proc.pid == parent
    server._stop()


def test_the_real_server_renders_and_fails_loudly():
    assert "katex" in katex_static.prerender_body("$x^2$ and $$\\frac12$$")
    with pytest.raises(katex_static.KatexRenderError, match="bad"):
        katex_static.prerender_body("$\\bad{$")
    assert "katex" in katex_static.prerender_body("$y$")  # still serving
