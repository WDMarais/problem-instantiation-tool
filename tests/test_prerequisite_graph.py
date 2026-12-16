"""The prerequisite graph (content/graph): it holds together, its top is the corpus's
algebra ops, every lower node is there because something above needs or attaches to it,
and attachments never count as preconditions.

Corpus tags are read for op names and counts only (numbers only)."""

from __future__ import annotations

import collections
import pathlib

import pytest
import yaml

from content.graph import Attachment, Graph, GraphError, Node
from content.graph.algebra import ALGEBRA, LEFT_OUT
from worksheets.generate import PROBLEMS

_TAGS = pathlib.Path(__file__).parent.parent / "docs" / "corpus-tags"


def _corpus_ops(caps: str) -> collections.Counter[str]:
    """How many tagged sub-questions of ``caps`` use each op (in any method)."""
    out: collections.Counter[str] = collections.Counter()
    for f in sorted(_TAGS.glob("*.yaml")):
        for entry in yaml.safe_load(f.read_text()) or []:
            if entry.get("caps") != caps:
                continue
            out.update({op for m in entry["methods"] for op in m["ops"]})
    return out


ALGEBRA_OPS = _corpus_ops("algebra")


# ── the Graph type ──────────────────────────────────────────────────────────────


def test_an_edge_to_no_node_is_refused():
    with pytest.raises(GraphError, match="'b', which is no node"):
        Graph.of("t", [Node("a", "", requires={"b": "why"})])


def test_two_nodes_with_one_id_are_refused():
    with pytest.raises(GraphError, match="two nodes are called 'a'"):
        Graph.of("t", [Node("a", ""), Node("a", "")])


def test_a_cycle_is_refused_and_named():
    with pytest.raises(GraphError, match="a → b → a"):
        Graph.of(
            "t",
            [Node("a", "", requires={"b": "x"}), Node("b", "", requires={"a": "y"})],
        )


def test_below_is_everything_a_pass_credits():
    g = Graph.of(
        "t",
        [
            Node("top", "", requires={"mid": "x"}),
            Node("mid", "", requires={"low": "y"}),
            Node("low", ""),
            Node("other", ""),
        ],
    )
    assert g.below("top") == {"mid", "low"}
    assert g.below("low") == frozenset()
    assert g.needed_by("low") == {"mid"}
    order = g.order()
    assert order.index("low") < order.index("mid") < order.index("top")


def test_an_attachment_of_an_unknown_kind_or_to_no_node_is_refused():
    with pytest.raises(GraphError, match="of kind 'like'"):
        Graph.of(
            "t",
            [Node("a", "", attached=(Attachment("like", "b", "x"),)), Node("b", "")],
        )
    with pytest.raises(GraphError, match="attaches to 'b', which is no node"):
        Graph.of("t", [Node("a", "", attached=(Attachment("same_idea", "b", "x"),))])


def test_attachments_may_loop_and_never_count_as_preconditions():
    g = Graph.of(
        "t",
        [
            Node("a", "", attached=(Attachment("inverse_of", "b", "x"),)),
            Node("b", "", attached=(Attachment("same_idea", "a", "y"),)),
        ],
    )
    assert g.below("a") == g.below("b") == frozenset()
    assert g.needed_by("a") == frozenset()
    assert g.attached_to("a") == {"b"}


# ── the algebra cluster ─────────────────────────────────────────────────────────


def test_every_algebra_op_the_papers_use_twice_is_a_node_or_left_out_with_a_reason():
    used = {op for op, n in ALGEBRA_OPS.items() if n >= 2}
    missing = used - set(ALGEBRA.nodes) - set(LEFT_OUT)
    assert not missing, f"corpus algebra ops with no node: {sorted(missing)}"


def test_what_is_left_out_is_a_corpus_op_and_not_also_a_node():
    assert set(LEFT_OUT) <= set(ALGEBRA_OPS)
    assert not set(LEFT_OUT) & set(ALGEBRA.nodes)
    assert all(LEFT_OUT.values())


def test_every_lower_node_is_needed_by_or_attached_to_something():
    # top-down: a node the corpus doesn't name is in only because a node requires it
    # or attaches to it
    for nid in ALGEBRA.nodes:
        if nid in ALGEBRA_OPS:
            continue
        assert ALGEBRA.needed_by(nid) or ALGEBRA.attached_to(nid), (
            f"{nid!r} is in the graph, but nothing needs it or attaches to it"
        )


def test_every_edge_says_why():
    for n in ALGEBRA.nodes.values():
        assert n.does, n.id
        for r, why in n.requires.items():
            assert why.strip(), f"{n.id} → {r} has no reason"
        for a in n.attached:
            assert a.why.strip(), f"{n.id} {a.kind} {a.target} has no reason"


def test_every_probe_is_a_problem_we_have():
    unknown = {
        (n.id, p) for n in ALGEBRA.nodes.values() for p in n.probes if p not in PROBLEMS
    }
    assert not unknown


def test_kinds_of_number_are_not_nodes():
    # negatives, surds and rounding are what a draw contains, an axis of the probes;
    # as nodes they would sit under everything and credit nothing
    for nid in ("integer.signed", "surd.simplify", "number.round", "exponent.negative"):
        assert nid not in ALGEBRA.nodes


def test_expanding_and_factorising_are_attached_not_prerequisite():
    # factorising is expanding run backwards: walkable both ways, required neither way
    assert "expand.binomial_product" not in ALGEBRA.below("factorise.trinomial")
    assert "factorise.trinomial" in ALGEBRA.attached_to("expand.binomial_product")
