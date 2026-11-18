"""The route's programme: skills qualified by catalogue, attempts that carry the asks
they need (numbers only)."""

from __future__ import annotations

import pytest

from content.steps import hyperbola, parabola
from problem_instantiation_tool.model import replay, same
from route import items
from route.items import (
    AmbiguousSkillError,
    UnknownItemError,
    attempt_asks,
    draw,
    fresh_seed,
    item,
    item_skills,
    programme,
    qualify,
)


def test_a_name_two_catalogues_share_is_two_skills():
    assert qualify({"solve_zero": hyperbola.OPS["solve_zero"]}, "p") == {
        "solve_zero": "hyperbola.solve_zero"
    }
    assert qualify({"solve_zero": parabola.OPS["solve_zero"]}, "p") == {
        "solve_zero": "parabola.solve_zero"
    }


def test_an_op_of_the_problem_own_is_qualified_by_the_problem():
    assert qualify({"mine": lambda: ()}, "some_problem") == {
        "mine": "some_problem.mine"
    }


def test_one_function_in_two_catalogues_is_loud(monkeypatch):
    fn = hyperbola.OPS["solve_zero"]
    monkeypatch.setattr(items, "_catalogues", lambda: {"a": {"x": fn}, "b": {"x": fn}})
    with pytest.raises(AmbiguousSkillError):
        qualify({"x": fn}, "p")


def test_unknown_item_is_loud():
    with pytest.raises(UnknownItemError):
        item("no_such/ask")


@pytest.mark.parametrize("seed", [1, 2, 3, 17, 404])
def test_every_family_replays_from_the_ops_the_route_gives_it(seed):
    # the ops named for a family are the ones its moves were computed with, so a
    # follow-through re-run means the same maths the card printed
    families = {it.problem_id: it.family for it in programme()}
    for f in families.values():
        m = draw(f, seed)
        got = replay(m, f.ops)
        assert all(same(got[n], v) for n, v in m.results().items()), f.problem.id
        assert tuple(a.key for a in m.asks) == tuple(a.key for a in draw(f, 1).asks)


def test_every_item_has_skills_and_they_name_catalogues():
    for it in programme():
        skills = item_skills(it.key)
        assert skills, it.key
        assert all("." in s for s in skills)


def test_an_attempt_at_a_later_part_works_through_what_it_reads():
    m = draw(item("hyperbola_properties/A").family, 1)
    assert attempt_asks(m, "A") == ("M", "A")
    assert attempt_asks(m, "AA'") == ("M", "A", "AA'")
    assert attempt_asks(m, "D") == ("D",)


def test_lines_skills_are_shared_across_families():
    tri = set(item_skills("right_triangle_circumcentre/gradient"))
    tangent = set(item_skills("circle_tangent/tangent"))
    assert "lines.gradient" in tri & tangent


def test_fresh_seeds_are_fixed_per_day_and_change_across_days():
    a = fresh_seed("s", "arith_seq_find_term/term", 1)
    assert a == fresh_seed("s", "arith_seq_find_term/term", 1)
    assert len({fresh_seed("s", "arith_seq_find_term/term", d) for d in range(10)}) > 1


def test_a_fresh_seed_skips_draws_out_of_scope(monkeypatch):
    calls = []

    def reject_first(instance):
        calls.append(instance)
        return ["out of scope"] if len(calls) == 1 else []

    monkeypatch.setitem(items.PREDICATES, "arith_seq_find_n", reject_first)
    key = "arith_seq_find_n/which_term"
    seed = fresh_seed("s", key, 1)
    monkeypatch.setitem(items.PREDICATES, "arith_seq_find_n", lambda i: [])
    assert seed != fresh_seed("s", key, 1)


def test_no_seed_in_scope_is_loud(monkeypatch):
    monkeypatch.setitem(items.PREDICATES, "arith_seq_find_n", lambda i: ["no"])
    with pytest.raises(items.NoSeedInScopeError):
        fresh_seed("s", "arith_seq_find_n/which_term", 1)
