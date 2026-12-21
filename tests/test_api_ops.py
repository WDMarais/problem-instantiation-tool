"""
``GET /api/ops`` and ``content.op_catalogue``.

What these pin:

- every op in every table is listed exactly once, recomputed here from the tables
  themselves: a cluster's op under its cluster, a problem's own op under the
  problem, and an op a problem copies from a cluster under the cluster only;
- a meaning is one plain line, not code;
- op ids and the prerequisite graph's node ids do not overlap (what the catalogue
  says about the graph; if they are ever unified, this fails and the text changes);
- the route serves the catalogue, behind the token, with the version.
"""

from __future__ import annotations

import importlib
import pkgutil

import pytest
from fastapi.testclient import TestClient

import content.graph
import content.problems
import content.steps
from content.op_catalogue import MEANINGS, OpCatalogueError, catalogue
from demo.api import API_VERSION
from demo.app import app

client = TestClient(app)


@pytest.fixture
def token(monkeypatch):
    monkeypatch.setenv("PIT_API_TOKENS", "sam:s3cret")
    return {"Authorization": "Bearer s3cret"}


def _ops_of(package) -> dict[str, dict]:
    out = {}
    for m in pkgutil.iter_modules(package.__path__):
        ops = getattr(
            importlib.import_module(f"{package.__name__}.{m.name}"), "OPS", None
        )
        if isinstance(ops, dict):
            out[m.name] = ops
    return out


def _expected_ids() -> set[str]:
    clusters = _ops_of(content.steps)
    cluster_fns = {fn for ops in clusters.values() for fn in ops.values()}
    want = {f"{c}.{n}" for c, ops in clusters.items() for n in ops}
    for problem, ops in _ops_of(content.problems).items():
        want |= {f"{problem}.{n}" for n, fn in ops.items() if fn not in cluster_fns}
    return want


def test_every_op_is_listed_once_under_its_home_table():
    ids = [e.id for e in catalogue()]
    assert len(ids) == len(set(ids))
    assert set(ids) == _expected_ids()


def test_a_copied_op_is_listed_under_its_cluster_only():
    # exponential_point_image copies three exponential ops and adds three of its own
    tables = {e.table for e in catalogue() if e.name == "base_from_point"}
    assert tables == {"exponential"}
    own = {e.name for e in catalogue() if e.table == "exponential_point_image"}
    assert own == {"real_root", "write_exponential", "reflect_in_y_eq_x"}


def test_a_name_repeated_across_clusters_is_told_apart_by_its_table():
    expands = {e.id for e in catalogue() if e.name == "expand"}
    assert expands >= {"cubic.expand", "parabola.expand"}


@pytest.mark.parametrize("entry", catalogue(), ids=lambda e: e.id)
def test_a_meaning_is_one_plain_line(entry):
    means = entry.means
    assert means and "\n" not in means and len(means) <= 160
    for code in ("lambda", "sympy", "def ", "return", "``", "_x", "**"):
        assert code not in means, (entry.id, code)


def test_an_op_without_a_meaning_is_loud(monkeypatch):
    gone = dict(MEANINGS)
    del gone["lines.gradient"]
    monkeypatch.setattr("content.op_catalogue.MEANINGS", gone)
    catalogue.cache_clear()
    try:
        with pytest.raises(OpCatalogueError, match="lines.gradient"):
            catalogue()
    finally:
        monkeypatch.undo()
        catalogue.cache_clear()


def test_a_meaning_for_no_op_is_loud(monkeypatch):
    monkeypatch.setattr(
        "content.op_catalogue.MEANINGS", MEANINGS | {"lines.nothing": "no such op"}
    )
    catalogue.cache_clear()
    try:
        with pytest.raises(OpCatalogueError, match="lines.nothing"):
            catalogue()
    finally:
        monkeypatch.undo()
        catalogue.cache_clear()


def _graph_node_ids() -> set[str]:
    ids = set()
    for m in pkgutil.iter_modules(content.graph.__path__):
        nodes = getattr(importlib.import_module(f"content.graph.{m.name}"), "NODES", [])
        ids |= {n.id for n in nodes}
    return ids


def test_op_ids_and_graph_node_ids_are_separate_vocabularies():
    nodes = _graph_node_ids()
    assert nodes, "the graph has no nodes to compare with"
    assert not {e.id for e in catalogue()} & nodes


def test_the_route_serves_the_catalogue(token):
    r = client.get("/api/ops", headers=token)
    assert r.status_code == 200
    body = r.json()
    assert body["api_version"] == API_VERSION
    assert body["count"] == len(body["ops"]) == len(_expected_ids())
    assert {o["op"] for o in body["ops"]} == _expected_ids()
    for o in body["ops"]:
        assert o["op"] == f"{o['table']}.{o['name']}"
        assert o["means"] == MEANINGS[o["op"]]
    assert "separate vocabularies" in body["graph"]


def test_the_route_wants_a_token(token):
    assert client.get("/api/ops").status_code == 401
