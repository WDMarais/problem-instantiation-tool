"""
Compound sub-parts own their verifier steps (docs/composable-compounds-design.md).

Every verifier step of a compound generator carries the key of the sub-part it
grades (``"part"``), and every compound ``SubPart`` names its key. A sub-part's
``auto_marks`` is derived from its tagged steps (``part_auto_marks``); the
compound characterization snapshot pins the resulting split. These tests check
the derivation and its loud errors, that show-that parts grade nothing the
question states, and that the flat verifier chain runs in sub-part order (so a
picked subset can later be graded as a filtered chain).
"""

import re
from types import SimpleNamespace

import pytest
from test_compound_characterization import PINNED

from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from worksheets.generate import PROBLEMS, REGISTRY
from worksheets.templates._compound import (
    PartSpec,
    PartTagError,
    PartText,
    part_auto_marks,
)

SEEDS = range(30)


def _steps(pid: str) -> list[dict]:
    spec = PROBLEMS[pid].problem.verifier_spec
    return spec if isinstance(spec, list) else [spec]


def _cards(pid: str):
    engine = Engine(registry=InMemoryRegistry(REGISTRY))
    for seed in SEEDS:
        yield seed, PROBLEMS[pid].template(engine.instantiate(pid, seed=seed).params)


@pytest.mark.parametrize("pid", PINNED)
def test_every_step_names_its_part(pid):
    untagged = [i for i, s in enumerate(_steps(pid)) if not s.get("part")]
    assert not untagged, f"{pid}: verifier steps {untagged} have no part"


def _toy_parts(*keys: str) -> tuple[PartSpec, ...]:
    return tuple(PartSpec(k, lambda v: PartText("", []), default_marks=3) for k in keys)


def _toy_problem(*steps: dict) -> SimpleNamespace:
    return SimpleNamespace(id="toy", verifier_spec=list(steps))


def test_auto_marks_sum_each_parts_tagged_steps():
    problem = _toy_problem(
        {"part": "a"},
        {"part": "a", "marks_possible": 2},
        {"part": "c", "marks_possible": 1},
    )
    assert part_auto_marks(_toy_parts("a", "b", "c"), problem) == {
        "a": 3,
        "b": 0,
        "c": 1,
    }


@pytest.mark.parametrize(
    "step", [{"part": "z"}, {"kind": "symbolic_equality"}], ids=["orphan", "untagged"]
)
def test_a_step_outside_every_part_is_loud(step):
    with pytest.raises(PartTagError, match="verifier step 1"):
        part_auto_marks(_toy_parts("a"), _toy_problem({"part": "a"}, step))


def test_duplicate_part_keys_are_loud():
    with pytest.raises(PartTagError, match="duplicate part keys"):
        part_auto_marks(_toy_parts("a", "a"), _toy_problem({"part": "a"}))


_SHOW_THAT = re.compile(r"\bshow that\b", re.IGNORECASE)

# A "show that" prints its result in the question, so grading that result only
# checks the student copied it. Such a part may grade a genuine intermediate the
# question does not give — listed here by (compound, part) → the allowed keys.
_SHOW_THAT_INTERMEDIATES = {
    ("parabola_properties", "f_formula"): {"a_coeff"},
    # the circle prints in general form; r² = MP² is the step towards it
    ("circle_perpendicular_tangents", "equation"): {"radius_sq"},
    # Tₚ is printed; the last first difference added towards it is not
    ("quad_pattern_show", "show_term"): {"f_last"},
    # "monotone" is printed; Tₙ′ and the n past which it keeps its sign are not
    ("quad_pattern_show", "show_monotone"): {"dT", "n_bound"},
    # A(x) is printed; the rectangle's other side, P/x, is not
    ("poster_margins", "show"): {"other"},
    # e is printed; P(Grade 12) and P(Grade 12 and Walk) from the table are not
    ("two_way_independent_cell", "show"): {"p_row", "p_joint"},
}


@pytest.mark.parametrize("pid", PINNED)
def test_show_that_parts_grade_no_stated_result(pid):
    steps = _steps(pid)
    _, card = next(_cards(pid))
    for sp in card.subparts:
        if not _SHOW_THAT.search(sp.instruction):
            continue
        graded = {
            s.get("param_key") or s.get("value_key")
            for s in steps
            if s["part"] == sp.part
        }
        allowed = _SHOW_THAT_INTERMEDIATES.get((pid, sp.part), set())
        assert graded <= allowed, (
            f"{pid} {sp.suffix} ({sp.part}) is a show-that but grades "
            f"{graded - allowed} — the question gives that result"
        )


@pytest.mark.parametrize("pid", PINNED)
def test_steps_run_in_sub_part_order(pid):
    _, card = next(_cards(pid))
    keys = [sp.part for sp in card.subparts + card.paper_parts]
    order = [keys.index(s["part"]) for s in _steps(pid)]
    assert order == sorted(order), f"{pid}: step parts out of sub-part order"
