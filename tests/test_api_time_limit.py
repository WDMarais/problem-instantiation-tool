"""
The API's time limits (``demo.api``): on the box each draw and each grading runs
in the guard's process (``demo.guard``) and is stopped past its limit, and a whole
``/variants`` request is stopped past ``MAX_REQUEST_SECONDS``. Either ends as a 503
that says what was stopped, and the next request is served. Each guarded test
starts real processes, so they keep to a handful.
"""

from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient

import demo.api as api
from demo.app import app
from demo.guard import Guard

FLAT = "quadratic_inequality"
client = TestClient(app)


def _hangs(*args, **kwargs):
    """A draw or a grading that never finishes (run in the guard's process)."""
    time.sleep(60)


@pytest.fixture
def token(monkeypatch):
    monkeypatch.setenv("PIT_API_TOKENS", "sam:s3cret")
    return {"Authorization": "Bearer s3cret"}


@pytest.fixture
def guarded(monkeypatch):
    # long enough for a draw's first imports in the new process, short enough that
    # a stuck test is over in seconds
    g = Guard(5.0)
    g.run(int)  # start the process now, so a test times only what it runs
    monkeypatch.setattr(app.state, "guard", g)
    yield g
    g.stop()


def test_a_guarded_sweep_sends_what_an_unguarded_one_does(token, guarded):
    url = f"/api/variants/{FLAT}?seeds=1-3&memo=1"
    on = client.get(url, headers=token).json()
    assert [v["seed"] for v in on["variants"]] == [1, 2, 3]
    guarded.timeout = None  # the same Guard, run in this process
    assert client.get(url, headers=token).json() == on


def test_a_draw_that_hangs_is_a_503_naming_the_seed(token, guarded, monkeypatch):
    real = api._one_seed
    monkeypatch.setattr(api, "_one_seed", _hangs)
    t = time.perf_counter()
    reply = client.get(f"/api/variants/{FLAT}?seeds=4", headers=token)
    assert time.perf_counter() - t < 20
    assert reply.status_code == 503
    assert f"{FLAT} seed 4 ran past 5 s" in reply.json()["detail"]
    monkeypatch.setattr(api, "_one_seed", real)  # the process was replaced
    again = client.get(f"/api/variants/{FLAT}?seeds=4", headers=token)
    assert again.status_code == 200, again.text


def test_a_grading_that_hangs_is_a_503(token, guarded, monkeypatch):
    monkeypatch.setattr(api, "grade", _hangs)
    body = {"problem_id": FLAT, "seed": 1, "answers": []}
    reply = client.post("/api/grade", json=body, headers=token)
    assert reply.status_code == 503
    assert f"grading {FLAT} seed 1 ran past 5 s" in reply.json()["detail"]


def test_a_sweep_past_the_request_limit_stops_by_name(token, monkeypatch):
    monkeypatch.setattr(api, "MAX_REQUEST_SECONDS", -1)
    reply = client.get(f"/api/variants/{FLAT}?seeds=1-3", headers=token)
    assert reply.status_code == 503
    assert "stopped after 0 of 3 seeds" in reply.json()["detail"]
