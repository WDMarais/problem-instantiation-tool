"""The sequences cluster of the prerequisite graph (content/graph/sequences.py), held to
the rules the algebra cluster is (tests/test_prerequisite_graph.py). Corpus tags are
read for op names and counts only (numbers only)."""

from __future__ import annotations

import collections
import pathlib

import yaml

from content.graph.algebra import ALGEBRA
from content.graph.sequences import LEFT_OUT, SEQUENCES
from worksheets.generate import PROBLEMS

_TAGS = pathlib.Path(__file__).parent.parent / "docs" / "corpus-tags"


def _corpus_ops() -> collections.Counter[str]:
    out: collections.Counter[str] = collections.Counter()
    for f in sorted(_TAGS.glob("*.yaml")):
        for entry in yaml.safe_load(f.read_text()) or []:
            if entry.get("caps") == "sequences_series":
                out.update({op for m in entry["methods"] for op in m["ops"]})
    return out


OPS = _corpus_ops()


def test_every_op_the_papers_use_twice_is_a_node_or_left_out_with_a_reason():
    used = {op for op, n in OPS.items() if n >= 2}
    assert len(used) > 20, "the tags were read"
    missing = used - set(SEQUENCES.nodes) - set(LEFT_OUT)
    assert not missing, sorted(missing)


def test_what_is_left_out_is_a_corpus_op_and_not_also_a_node():
    assert set(LEFT_OUT) <= set(OPS)
    assert not set(LEFT_OUT) & set(SEQUENCES.nodes)
    assert all(LEFT_OUT.values())


def test_left_to_the_algebra_cluster_means_it_is_a_node_there():
    sent = {op for op, why in LEFT_OUT.items() if why.startswith("a move of the alg")}
    assert sent and sent <= set(ALGEBRA.nodes)
    assert {"equation.balance", "inequality.notation"} <= set(ALGEBRA.nodes)


def test_a_node_the_corpus_does_not_name_is_tied_to_one_it_does():
    for nid in set(SEQUENCES.nodes) - set(OPS):
        assert SEQUENCES.needed_by(nid) or SEQUENCES.attached_to(nid), nid


def test_every_node_and_edge_says_what_and_why():
    for n in SEQUENCES.nodes.values():
        assert n.does.strip(), n.id
        assert all(why.strip() for why in n.requires.values()), n.id
        assert all(a.why.strip() for a in n.attached), n.id
        assert set(n.probes) <= set(PROBLEMS), n.id


def test_no_id_is_in_both_clusters():
    # the report names a move by its id alone
    assert not set(SEQUENCES.nodes) & set(ALGEBRA.nodes)


def test_what_a_pass_credits():
    assert SEQUENCES.below("pattern.quad.coefficient_relations") == {
        "pattern.quad.second_difference",
        "pattern.first_differences",
    }
    assert SEQUENCES.below("series.geo.sum_to_infinity") == {"series.geo.common_ratio"}
    # Sₙ from the first and last terms needs no d
    assert SEQUENCES.below("series.arith.sum") == frozenset()
