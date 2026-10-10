"""The static KaTeX pass's own failure modes: what it raises when Deno misbehaves."""

import subprocess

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
