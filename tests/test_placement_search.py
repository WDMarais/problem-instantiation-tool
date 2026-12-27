"""The placement search and its three-state profile (placement/search.py), the question
it asks for a node (placement/probes.py), and whole placements of simulated students who
know a given set of nodes (placement/simulate.py)."""

from __future__ import annotations

import random

import pytest
import sympy

from content.graph import Graph, Node
from content.graph.algebra import ALGEBRA
from content.graph.skills import NODES_OF
from content.model_catalogue import MODELS
from placement.next_lines import next_lines
from placement.probes import (
    COPIED,
    NoQuestionError,
    askable,
    copied,
    question,
)
from placement.search import (
    CREDITED,
    MISSED,
    PASSED,
    Answer,
    PlacementError,
    next_node,
    profile,
)
from placement.simulate import Student, knows_some, place, place_on_items
from problem_instantiation_tool.model import Ask, Move, ProblemModel
from srs.items import qualify

X = sympy.Symbol("x")


def _graph(**requires: str) -> Graph:
    """``_graph(top="mid", mid="")``: each node with the nodes it requires."""
    return Graph.of(
        "t", [Node(n, "", {r: "why" for r in rs.split()}) for n, rs in requires.items()]
    )


#   top      side
#    |        |
#   mid       |      lone
#    \--low--/
G = _graph(lone="", side="low", top="mid", mid="low", low="")
ALL = frozenset(G.nodes)


def _next(*answers: tuple[str, bool], nodes=ALL, tries=1):
    return next_node(profile(G, [Answer(*a) for a in answers]), nodes, tries)


# ── the profile ─────────────────────────────────────────────────────────────────


def test_a_pass_credits_what_is_below_and_says_what_the_credit_rests_on():
    p = profile(G, [Answer("top", True)])
    assert p.having(PASSED) == ("top",)
    assert set(p.having(CREDITED)) == {"mid", "low"}
    assert p.entries["low"].because == ("top",)
    assert p.state("side") is None and p.state("lone") is None


def test_a_miss_says_nothing_about_other_nodes_but_blocks_those_above():
    p = profile(G, [Answer("mid", False)])
    assert set(p.entries) == {"mid"} and p.state("mid") == MISSED
    assert p.blocked_by("top") == {"mid"}
    assert p.blocked_by("low") == p.blocked_by("side") == frozenset()


def test_an_answer_outranks_credit_whichever_came_first():
    for order in (("top", "low"), ("low", "top")):
        p = profile(G, [Answer(n, n == "top") for n in order])
        assert p.state("low") == MISSED
        assert p.state("mid") == CREDITED


def test_the_latest_answer_on_a_node_counts():
    p = profile(G, [Answer("top", False), Answer("top", True)])
    assert p.state("top") == PASSED and p.state("low") == CREDITED


def test_credit_is_scaffolded_only_when_every_pass_behind_it_is():
    top, side = Answer("top", True, scaffolded=True), Answer("side", True)
    assert profile(G, [top]).entries["low"].scaffolded
    both = profile(G, [top, side])
    assert both.entries["low"].because == ("side", "top")
    assert not both.entries["low"].scaffolded and both.entries["mid"].scaffolded
    assert not profile(G, [Answer("top", False, True)]).entries["top"].scaffolded


def test_the_gaps_are_the_lowest_misses():
    p = profile(G, [Answer("top", False), Answer("mid", False), Answer("low", True)])
    assert p.gaps() == ("mid",)


def test_a_node_the_graph_lacks_is_refused():
    with pytest.raises(PlacementError, match="no node nope"):
        profile(G, [Answer("nope", True)])
    with pytest.raises(PlacementError, match="no node nope"):
        next_node(profile(G, []), {"nope"})
    with pytest.raises(PlacementError, match="no node nope"):
        profile(G, []).state("nope")


# ── the next node ───────────────────────────────────────────────────────────────


def test_it_starts_at_the_node_with_the_most_below():
    assert _next() == "top"


def test_a_pass_moves_on_and_credited_nodes_are_not_asked():
    assert _next(("top", True)) == "lone"
    assert _next(("top", True), ("lone", True)) == "side"
    assert _next(("top", True), ("lone", True), ("side", True)) is None


def test_a_miss_drops_a_level_before_anything_else():
    assert _next(("top", False)) == "mid"
    assert _next(("top", False), ("mid", False)) == "low"


def test_a_node_above_a_miss_is_not_asked():
    missed = (("top", False), ("mid", False), ("low", False))
    assert _next(*missed) == "lone"
    assert _next(*missed, ("lone", True)) is None  # side needs low


def test_a_node_without_items_is_looked_through():
    nodes = ALL - {"mid"}
    assert _next(("top", False), nodes=nodes) == "low"
    p = profile(G, [Answer("top", False), Answer("low", True)])
    assert p.state("mid") is None  # never asked, and nothing above it passed


def test_with_two_tries_a_miss_is_asked_again_before_it_counts():
    assert _next(("top", False), tries=2) == "top"
    assert _next(("top", False), ("top", False), tries=2) == "mid"
    assert _next(("top", False), ("top", True), tries=2) == "lone"
    with pytest.raises(PlacementError, match="at least 1"):
        _next(tries=0)


# ── students who know a given set of nodes, on the algebra graph ────────────────


@pytest.mark.parametrize("share", [0, 0.3, 0.6, 0.9, 1])
@pytest.mark.parametrize("tries", [1, 2])
def test_the_profile_of_a_student_who_never_slips_is_the_truth(share, tries):
    rng = random.Random(f"{share}")
    for _ in range(40):
        knows = knows_some(ALGEBRA, share, rng)
        p = place(lambda node, _nth: node in knows, tries=tries)
        good = {*p.having(PASSED), *p.having(CREDITED)}
        assert good <= knows
        assert not set(p.having(MISSED)) & knows
        # every node with items is placed, or something it needs was missed
        for n in askable() - p.entries.keys():
            assert p.blocked_by(n) and n not in knows
        assert askable() & knows <= good
        asked = [a.node for a in p.answers]
        assert max((asked.count(n) for n in asked), default=0) <= tries


def test_stopping_early_leaves_a_true_partial_profile():
    knows = knows_some(ALGEBRA, 0.7, random.Random(5))
    whole = place(lambda node, _nth: node in knows)
    for k in range(len(whole.answers)):
        part = profile(ALGEBRA, whole.answers[:k])
        assert {*part.having(PASSED), *part.having(CREDITED)} <= knows
        assert not set(part.having(MISSED)) & knows


def test_a_second_try_recovers_a_single_slip():
    slipped = "rearrange.make_subject"

    def does(node, nth):
        return (node, nth) != (slipped, 0)

    assert place(does).having(MISSED) == (slipped,)
    assert place(does, tries=2).having(MISSED) == ()


# ── the question for a node ─────────────────────────────────────────────────────


def test_the_askable_nodes_are_those_a_skill_maps_to_unless_it_is_only_copied():
    mapped = {n for nodes in NODES_OF.values() for n in nodes}
    assert COPIED.keys() <= NODES_OF.keys()
    assert mapped - askable() == {"idea.zero_product"}


@pytest.mark.parametrize("node", sorted(askable()))
def test_a_question_asks_its_node_alone_and_marks_right_and_wrong(node):
    for seed in (1, 2):
        q = question(node, seed)
        assert q == question(node, seed)
        (move,) = q.item.asked
        skill = qualify(MODELS[q.problem_id].ops, q.problem_id)[move.op]
        assert set(NODES_OF[skill]) == {node}
        assert not copied(q.item)
        assert q.passed(Student(frozenset({node})).types(q))
        assert not q.passed(Student(frozenset()).types(q))
        assert not q.passed({})  # left blank


def test_another_try_or_another_placement_is_another_draw():
    qs = [question("factorise.trinomial", s, n) for s, n in ((1, 0), (1, 1), (2, 0))]
    assert len({(q.problem_id, q.seed) for q in qs}) == 3


@pytest.mark.parametrize(
    "reads, results, is_copy",
    [
        ({"f": (X + 1) * (X + 2)}, {"out": X**2 + 3 * X + 2}, True),  # equal by value
        ({"a": 2, "b": 3}, {"out": 5}, False),
        ({"first": -1, "second": 5}, {"lower": -1, "upper": 5}, True),
        ({"first": 5, "second": -1}, {"lower": -1, "upper": 5}, False),  # reordered
        ({"roots": frozenset({1, 6})}, {"kept": frozenset({1, 6})}, True),
        ({"roots": frozenset({1, 6})}, {"kept": frozenset({6})}, False),
        ({"signs": "reversed", "a": 2}, {"out": 2 * X}, False),  # kinds don't compare
    ],
)
def test_an_answer_that_is_what_the_move_reads_is_a_copy(reads, results, is_copy):
    move = Move("op", {k: k for k in reads}, results)
    model = ProblemModel("t", reads, (Ask("a", (move,), tuple(results)),))
    assert copied(next_lines(model, "a", 0)) is is_copy


def test_a_node_with_no_fair_item_is_refused():
    with pytest.raises(NoQuestionError, match="expand.distribute"):
        question("expand.distribute", 1)


@pytest.mark.parametrize("share", [0, 0.6, 1])
def test_a_placement_on_real_items_finds_what_the_student_knows(share):
    knows = knows_some(ALGEBRA, share, random.Random(f"items {share}"))
    p = place_on_items(Student(knows), seed=3)
    # the graded items give the same answers as asking the student outright
    assert p == place(lambda node, _nth: node in knows)
