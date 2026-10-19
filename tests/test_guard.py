"""
The generation time limit (``demo.guard``): off, a page generates in-process as
before; on, it generates in a process of its own, and one that runs past the limit
is stopped — the visitor gets a 503, the process is replaced, and the next page
builds. Each guarded test starts real processes, so they keep to a handful.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import demo.app as app_module
from demo.guard import BadTimeoutSetting, GenerationTimedOut, Guard, timeout_from
from worksheets import sweep_seeds

_UNIT = Path(__file__).parent.parent / "deploy" / "pit-demo.service"


def _forever(spec, *, seed):
    """A paper build that never finishes (run in the guard's process)."""
    time.sleep(60)


@pytest.fixture
def guard():
    g = Guard(1.0)
    yield g
    g.stop()


def test_the_setting_is_seconds_or_unset():
    assert timeout_from("") is None
    assert timeout_from("10") == 10.0
    for bad in ("ten", "0", "-3"):
        with pytest.raises(BadTimeoutSetting):
            timeout_from(bad)


def test_off_it_runs_in_this_process():
    assert Guard(None).run(os.getpid) == os.getpid()


def test_on_it_runs_elsewhere_and_a_page_past_the_limit_is_stopped(guard):
    first = guard.run(os.getpid)
    assert first != os.getpid()
    t = time.perf_counter()
    with pytest.raises(GenerationTimedOut, match="ran past 1s"):
        guard.run(time.sleep, 60)
    assert time.perf_counter() - t < 10
    # the stuck process was replaced, and the next page builds
    assert guard.run(os.getpid) not in (first, os.getpid())


def test_a_stuck_paper_is_a_503_and_the_next_one_builds(guard, monkeypatch):
    monkeypatch.setattr(app_module, "GUARD", guard)
    client = TestClient(app_module.app)
    monkeypatch.setattr(app_module, "build_paper", _forever)
    r = client.get("/paper/2025_mj_p1?seed=7")
    assert r.status_code == 503
    assert "took too long" in r.text
    monkeypatch.undo()
    monkeypatch.setattr(app_module, "GUARD", guard)
    assert client.get("/paper/2025_mj_p1?seed=7").status_code == 200
    assert client.get("/sheet/linear_balance?seed=7").status_code == 200


def test_the_sweep_refuses_to_run_guarded(guard, monkeypatch):
    monkeypatch.setattr(app_module, "GUARD", guard)
    with pytest.raises(SystemExit):
        sweep_seeds.main(["sheet", "--last", "1"])


def test_the_box_runs_guarded():
    assert "Environment=PIT_GENERATION_TIMEOUT=10" in _UNIT.read_text()
