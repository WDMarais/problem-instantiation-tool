"""Evidence records from check verdicts and from self-marks (numbers only)."""

from __future__ import annotations

import pytest

from content.problems import hyperbola_properties as hp
from content.steps.hyperbola import OPS
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.evidence import (
    SelfMarkError,
    UnknownSkillError,
    from_check,
    from_self_mark,
)
from problem_instantiation_tool.model import check
from problem_instantiation_tool.registry import InMemoryRegistry

SKILLS = {op: f"hyperbola.{op}" for op in OPS}


def _model(seed: int):
    engine = Engine(
        InMemoryRegistry({hp.hyperbola_properties.id: hp.hyperbola_properties})
    )
    return hp.model(engine.instantiate(hp.hyperbola_properties.id, seed=seed).params)


def _evidence(model, submitted):
    return from_check(
        check(model, OPS, submitted),
        SKILLS,
        problem_id=model.problem_id,
        seed=5,
        day=3,
    )


def test_all_right_passes_every_result():
    m = _model(5)
    ev = _evidence(m, m.results())
    assert len(ev) == len(m.results())
    assert {e.outcome for e in ev} == {"pass"}
    assert {(e.source, e.day, e.seed) for e in ev} == {("check", 3, 5)}


def test_follow_through_passes_the_later_move_and_fails_the_earlier():
    m = _model(5)
    sub = m.results()
    wrong_x = sub["x_asymptote"] + 3
    sub["x_asymptote"] = wrong_x
    sub["m_x"] = wrong_x  # right, from the student's own asymptote
    by_name = {(e.skill, e.status) for e in _evidence(m, sub) if e.ask == "M"}
    assert ("hyperbola.read_asymptotes", "wrong") in by_name
    assert ("hyperbola.intersect", "follow_through") in by_name
    outcomes = {e.status: e.outcome for e in _evidence(m, sub)}
    assert outcomes["follow_through"] == "pass"
    assert outcomes["wrong"] == "fail"


def test_a_blank_box_gives_no_evidence():
    m = _model(5)
    sub = m.results()
    del sub["d_y"]
    ev = _evidence(m, sub)
    assert "hyperbola.substitute" not in {e.skill for e in ev}
    assert len(ev) == len(m.results()) - 1


def test_an_unmapped_op_is_loud():
    m = _model(5)
    with pytest.raises(UnknownSkillError):
        from_check(
            check(m, OPS, m.results()), {}, problem_id=m.problem_id, seed=5, day=0
        )


def test_self_mark_spreads_over_the_ask_moves():
    m = _model(5)
    full = from_self_mark(m, "AA'", 3, 3, SKILLS, seed=5, day=1)
    assert [e.skill for e in full] == [
        "hyperbola.identify_transformation",
        "hyperbola.image",
        "hyperbola.distance",
    ]
    assert {(e.outcome, e.source) for e in full} == {("pass", "self")}
    short = from_self_mark(m, "AA'", 2, 3, SKILLS, seed=5, day=1)
    assert {e.outcome for e in short} == {"fail"}


@pytest.mark.parametrize("got,out_of", [(-1, 3), (4, 3), (0, 0)])
def test_self_mark_out_of_range_is_loud(got, out_of):
    with pytest.raises(SelfMarkError):
        from_self_mark(_model(5), "M", got, out_of, SKILLS, seed=5, day=1)
