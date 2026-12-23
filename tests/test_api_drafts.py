"""
``GET /api/problems?drafts=1``: the draft papers (``DRAFT_PAPERS``), behind a flag
and labelled as unstable seeds. There are none today, so a served paper stands in
as a draft here; what the response shows is checked against that paper's slots.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from demo.api import UNSTABLE_SEEDS
from demo.app import app
from worksheets.paper import DRAFT_PAPERS, PAPERS

client = TestClient(app)
AUTH = {"Authorization": "Bearer s3cret"}
STAND_IN = sorted(PAPERS)[0]
DRAFT = "draft_of_" + STAND_IN


@pytest.fixture
def token(monkeypatch):
    monkeypatch.setenv("PIT_API_TOKENS", "sam:s3cret")


@pytest.fixture
def a_draft(monkeypatch):
    monkeypatch.setitem(DRAFT_PAPERS, DRAFT, PAPERS[STAND_IN])
    return PAPERS[STAND_IN]


def _problems(query: str = "") -> dict:
    r = client.get(f"/api/problems{query}", headers=AUTH)
    assert r.status_code == 200, r.text
    return r.json()


def test_without_the_flag_no_draft_shows(token, a_draft):
    body = _problems()
    assert "draft_papers" not in body
    assert not any(DRAFT in where for p in body["problems"] for where in p["used_in"])


def test_with_the_flag_each_draft_is_listed_as_unstable(token, a_draft):
    body = _problems("?drafts=1")
    (draft,) = [d for d in body["draft_papers"] if d["paper_id"] == DRAFT]
    assert draft == {
        "paper_id": DRAFT,
        "slots": len(a_draft.slots),
        "seeds": "unstable",
        "why": UNSTABLE_SEEDS,
    }


def test_with_the_flag_a_drafts_slots_join_used_in_marked(token, a_draft):
    body = _problems("?drafts=1")
    shown = {
        (p["problem_id"], where)
        for p in body["problems"]
        for where in p["used_in"]
        if where.startswith(DRAFT + " ")
    }
    want = {
        (s.problem_id, f"{DRAFT} Q{s.number} (draft)")
        for s in a_draft.slots
        if s.problem_id
    }
    assert shown == want and want


def test_the_flag_leaves_the_served_papers_as_they_are(token, a_draft):
    plain, flagged = _problems(), _problems("?drafts=1")
    for a, b in zip(plain["problems"], flagged["problems"], strict=True):
        assert a == {**b, "used_in": [w for w in b["used_in"] if "(draft)" not in w]}


def test_the_flag_lists_every_draft_and_only_drafts(token):
    listed = [d["paper_id"] for d in _problems("?drafts=1")["draft_papers"]]
    assert listed == sorted(DRAFT_PAPERS)
    assert not set(listed) & set(PAPERS)


def test_the_flag_is_a_boolean(token):
    r = client.get("/api/problems?drafts=maybe", headers=AUTH)
    assert r.status_code == 422
