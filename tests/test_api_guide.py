"""GET /api/guide: docs/api-brief.md as a page, open without the token (a browser
can't send a bearer header from a typed link). The page is checked against the
brief's own text, not against the renderer."""

import html
import re

import pytest
from fastapi.testclient import TestClient

import demo.api as api
from demo.app import app

client = TestClient(app)


@pytest.fixture
def token(monkeypatch):
    monkeypatch.setenv("PIT_API_TOKENS", "sam:s3cret")
    return {"Authorization": "Bearer s3cret"}


@pytest.fixture
def fresh_page():
    api._guide_html.cache_clear()
    yield
    api._guide_html.cache_clear()


def _text(page: str) -> str:
    """The page's words: tags dropped, entities read."""
    return html.unescape(re.sub(r"<[^>]+>", "", page))


def test_the_guide_opens_without_a_token(token):
    assert client.get("/api/guide").status_code == 200
    bad = {"Authorization": "Bearer nope"}
    assert client.get("/api/guide", headers=bad).status_code == 200


def test_the_guide_opens_where_the_api_is_off(monkeypatch):
    monkeypatch.delenv("PIT_API_TOKENS", raising=False)
    assert client.get("/api/guide").status_code == 200


def test_the_routes_it_describes_still_need_the_token(token):
    assert client.get("/api/problems").status_code == 401


def test_the_guide_is_a_page(token):
    r = client.get("/api/guide", headers=token)
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    assert r.text.startswith("<!DOCTYPE html>")


def test_every_heading_of_the_brief_is_a_heading_of_the_page(token):
    brief = api.BRIEF.read_text(encoding="utf-8")
    page = client.get("/api/guide", headers=token).text
    headings = re.findall(r"^(#{1,3}) (.+)$", brief, flags=re.M)
    assert len(headings) >= 10
    shown = {
        (int(level), _text(inner).strip())
        for level, inner in re.findall(r"<h([1-3])>(.*?)</h\1>", page)
    }
    for hashes, title in headings:
        words = title.replace("`", "")
        assert (len(hashes), words) in shown, title


def test_the_brief_tables_are_tables(token):
    page = client.get("/api/guide", headers=token).text
    brief = api.BRIEF.read_text(encoding="utf-8")
    tables = len(re.findall(r"^\|[ :|-]+\|$", brief, flags=re.M))  # one rule each
    assert tables > 0
    assert page.count("<table>") == tables


def test_html_in_the_brief_is_shown_not_run(token, fresh_page, tmp_path, monkeypatch):
    brief = tmp_path / "brief.md"
    brief.write_text("# T\n\n<script>alert(1)</script>\n\n[x](javascript:alert(1))\n")
    monkeypatch.setattr(api, "BRIEF", brief)
    page = client.get("/api/guide", headers=token).text
    assert "<script>" not in page
    assert "&lt;script&gt;" in page
    assert 'href="javascript:' not in page
