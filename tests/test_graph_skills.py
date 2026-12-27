"""The join between the models' skills and the prerequisite graph
(content/graph/skills.py), and the items it gives a node (placement/probes.py)."""

from __future__ import annotations

import functools

from content.graph.algebra import ALGEBRA
from content.graph.skills import NODES_OF, UNPLACED
from content.model_catalogue import MODELS
from placement.next_lines import grade
from placement.probes import coverage, items_for, shapes
from srs.items import qualify


@functools.cache
def _used_skills() -> dict[str, set[str]]:
    """Every skill some model's moves name (at the family's scenarios, or seed 1),
    with its problems."""
    out: dict[str, set[str]] = {}
    for pid, fam in MODELS.items():
        q = qualify(fam.ops, pid)
        for model in shapes(pid).values():
            for a in model.asks:
                for mv in a.moves:
                    out.setdefault(q[mv.op], set()).add(pid)
    return out


def test_every_mapped_or_unplaced_skill_is_one_a_model_uses():
    unknown = (set(NODES_OF) | set(UNPLACED)) - set(_used_skills())
    assert not unknown, sorted(unknown)


def test_every_mapped_node_is_in_the_graph_and_says_why():
    for skill, nodes in NODES_OF.items():
        assert nodes, skill
        for node, why in nodes.items():
            assert node in ALGEBRA.nodes, f"{skill} → {node!r}: no such node"
            assert why.strip(), f"{skill} → {node} has no reason"


def test_a_skill_is_mapped_or_unplaced_not_both():
    assert not set(NODES_OF) & set(UNPLACED)
    assert all(UNPLACED.values())


def test_every_probe_with_a_model_has_a_move_that_is_its_node():
    # a node names a probe because its memo has a step that is the node; where the
    # probe has a model, the join must find that step
    unjoined = [
        (n.id, pid)
        for n in ALGEBRA.nodes.values()
        for pid in n.probes
        if pid in MODELS
        and not any(
            n.id in NODES_OF.get(skill, {})
            for skill, pids in _used_skills().items()
            if pid in pids
        )
    ]
    assert not unjoined


def test_a_node_gives_next_line_items_from_its_probes():
    # factorised_roots, seed 1: x(x − 7) = 0; each factor set to 0 is the move
    items = [
        i
        for i in items_for("solve.zero_product", 1)
        if i.model.problem_id == "factorised_roots"
    ]
    assert [i.asked_names() for i in items] == [("first_root",), ("second_root",)]
    first, second = items
    assert first.shown == {"k_nonzero": 1}
    assert second.shown == {"k_nonzero": 1, "first_root": 0}
    fam = MODELS["factorised_roots"]
    assert grade(second, fam.ops, {"second_root": 7})[0].status == "correct"


def test_a_node_no_skill_maps_to_gives_no_items():
    mapped = {node for nodes in NODES_OF.values() for node in nodes}
    assert items_for(min(set(ALGEBRA.nodes) - mapped), 1) == []


def test_coverage_names_the_families_a_node_has_and_the_nodes_with_none():
    got = coverage()
    assert set(got) == set(ALGEBRA.nodes)
    # shapes of quadratic_factor that few seeds draw
    for node in ("factorise.common", "factorise.difference_of_squares"):
        assert got[node] == ("quadratic_factor",)
    assert got["expand.binomial_product"] == ("parabola_from_graph",)
    assert got["expand.square_binomial"] == (
        "parabola_from_turning_point",
        "parabola_properties",
    )
    assert got["expand.distribute"] == ()


def test_a_family_not_listed_as_a_probe_still_gives_items_when_its_moves_map():
    # reciprocal_simultaneous isn't a probe of rearrange.make_subject; its first
    # move, the line's letter made the subject, is that node
    items = items_for("rearrange.make_subject", 1)
    assert (
        "reciprocal_simultaneous" not in ALGEBRA.nodes["rearrange.make_subject"].probes
    )
    ours = [i for i in items if i.model.problem_id == "reciprocal_simultaneous"]
    assert ours and ours[0].k == 0
