"""
``api_version`` — ``demo.api.API_VERSION``, and the changelog in docs/api-brief.md.

What these pin:

- every JSON reply under ``/api`` carries ``api_version``, errors included (the auth
  refusals, a 404, a 405, a validation 422, the 413, a crash's 500), so a finding can
  name the API it was made against;
- every route on the router is exercised here, so a new one cannot leave it out;
- a reply outside ``/api`` is untouched: the site's errors keep their old body;
- the brief's changelog names the current version as its newest entry.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import demo.api
from demo.api import API_VERSION, MAX_BODY_BYTES
from demo.api import router as api_router
from demo.app import app

FLAT = "quadratic_inequality"
BRIEF = Path(__file__).resolve().parents[1] / "docs" / "api-brief.md"
JSON = {"content-type": "application/json"}

client = TestClient(app)


@pytest.fixture
def token(monkeypatch):
    monkeypatch.setenv("PIT_API_TOKENS", "sam:s3cret")
    return {"Authorization": "Bearer s3cret"}


def _grade_body() -> dict:
    steps = client.get(
        f"/api/answer_format/{FLAT}", headers={"Authorization": "Bearer s3cret"}
    ).json()["steps"]
    return {"problem_id": FLAT, "seed": 1, "answers": [{"value": "0"}] * len(steps)}


# one good request per route: (method, path template, url, json body or None)
GOOD = {
    ("GET", "/api/problems"): ("/api/problems", None),
    ("GET", "/api/ops"): ("/api/ops", None),
    ("GET", "/api/models"): ("/api/models", None),
    ("GET", "/api/models/{problem_id}"): (
        "/api/models/hyperbola_properties?seed=1",
        None,
    ),
    ("GET", "/api/variants/{problem_id}"): (f"/api/variants/{FLAT}?seeds=1-2", None),
    ("GET", "/api/answer_format/{problem_id}"): (f"/api/answer_format/{FLAT}", None),
    ("POST", "/api/grade"): ("/api/grade", _grade_body),
    ("POST", "/api/check/{problem_id}"): (
        "/api/check/hyperbola_properties?seed=1",
        lambda: {"values": {}},
    ),
}


# routes that answer with a page, not JSON: the version is in a header and the text
PAGES = {("GET", "/api/guide"): "/api/guide"}


def _routes() -> set[tuple[str, str]]:
    return {(m, r.path) for r in api_router.routes for m in r.methods}


def test_every_route_on_the_router_has_a_case_here():
    # a route added later (TASK-4 to TASK-6) fails here until it is given one
    assert _routes() == set(GOOD) | set(PAGES)


@pytest.mark.parametrize("route", sorted(PAGES), ids=lambda r: f"{r[0]} {r[1]}")
def test_every_page_carries_the_version(token, route):
    r = client.request(route[0], PAGES[route], headers=token)
    assert r.status_code == 200, r.text
    assert r.headers["x-api-version"] == API_VERSION
    assert f"api_version {API_VERSION}" in r.text


@pytest.mark.parametrize("route", sorted(GOOD), ids=lambda r: f"{r[0]} {r[1]}")
def test_every_route_answers_with_the_version(token, route):
    url, body = GOOD[route]
    r = client.request(route[0], url, headers=token, json=body() if body else None)
    assert r.status_code == 200, r.text
    assert r.json()["api_version"] == API_VERSION


def _refusals(token) -> dict[str, tuple[int, object]]:
    bad_token = {"Authorization": "Bearer nope"}
    return {
        "no token": (401, client.get("/api/problems")),
        "wrong token": (403, client.get("/api/problems", headers=bad_token)),
        "unknown type": (404, client.get("/api/answer_format/nope", headers=token)),
        "unknown route": (404, client.get("/api/nope", headers=token)),
        "wrong method": (405, client.delete("/api/problems", headers=token)),
        "unreadable seeds": (
            422,
            client.get(f"/api/variants/{FLAT}?seeds=x", headers=token),
        ),
        "missing query": (422, client.get(f"/api/variants/{FLAT}", headers=token)),
        "malformed body": (
            422,
            client.post("/api/grade", headers=token | JSON, content=b"{"),
        ),
        "body too big": (
            413,
            client.post(
                "/api/grade", headers=token | JSON, content=b" " * (MAX_BODY_BYTES + 1)
            ),
        ),
    }


def test_every_refusal_carries_the_version_and_keeps_its_detail(token):
    for name, (status, r) in _refusals(token).items():
        assert r.status_code == status, (name, r.text)
        body = r.json()
        assert body["api_version"] == API_VERSION, name
        assert body["detail"], name


def test_a_refusal_keeps_its_headers(token):
    r = client.get("/api/problems")
    assert r.status_code == 401
    assert r.headers["x-content-type-options"] == "nosniff"


def test_an_api_that_is_off_says_so_with_the_version(monkeypatch):
    monkeypatch.delenv("PIT_API_TOKENS", raising=False)
    r = client.get("/api/problems")
    assert r.status_code == 503
    assert r.json()["api_version"] == API_VERSION


def test_a_crash_is_a_json_500_with_the_version(monkeypatch, token):
    def boom(*a, **k):
        raise RuntimeError("internals at /srv/pit")

    monkeypatch.setattr(demo.api, "grade", boom)
    crashing = TestClient(app, raise_server_exceptions=False)
    r = crashing.post("/api/grade", headers=token, json=_grade_body())
    assert r.status_code == 500
    body = r.json()
    assert body["api_version"] == API_VERSION
    assert "internals" not in r.text  # the log has it; the reply does not


@pytest.mark.parametrize(
    "path, detail",
    [
        ("/classset/paper/nope", "no paper 'nope'"),
        ("/nope", "Not Found"),
        ("/apiary", "Not Found"),  # starts with "/api" but is not under it
    ],
)
def test_a_site_error_is_untouched(path, detail):
    # outside /api the defaults stand: no version, the old body (pinned before)
    r = client.get(path)
    assert r.status_code == 404
    assert r.json() == {"detail": detail}


def test_a_site_crash_is_the_old_plain_500():
    from starlette.requests import Request

    site = Request({"type": "http", "method": "GET", "path": "/sheet/x", "headers": []})
    reply = demo.api.crashed(site, RuntimeError("a bug of ours"))
    assert reply.status_code == 500
    assert reply.media_type == "text/plain"
    assert reply.body == b"Internal Server Error"


def test_the_changelog_names_the_current_version_first():
    text = BRIEF.read_text()
    log = text.split("\n## Changelog\n", 1)[1]
    versions = re.findall(r"^### (\d+\.\d+)\b", log, flags=re.M)
    assert versions, "the changelog lists no versions"
    assert versions[0] == API_VERSION
    as_tuples = [tuple(map(int, v.split("."))) for v in versions]
    assert as_tuples == sorted(as_tuples, reverse=True), "newest first"
