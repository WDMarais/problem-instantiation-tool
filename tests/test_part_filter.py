"""
Grading a subset of a compound's parts — the engine's part filter, step 4 of the
composable-compounds refactor (docs/composable-compounds-design.md).

``Engine.instantiate(..., parts=...)`` keeps only the verifier steps tagged with
the asked-for parts, grouped in the order asked (the order a paper prints them).
The draw itself does not depend on the parts, so a seed gives the same numbers
either way. Every request the filter can't honour exactly is loud.
"""

import pytest
import sympy

from problem_instantiation_tool.engine import Engine, select_part_steps
from problem_instantiation_tool.exceptions import PartFilterError
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import Problem
from worksheets.generate import REGISTRY

PID = "hyperbola_properties"


@pytest.fixture
def engine():
    return Engine(registry=InMemoryRegistry(REGISTRY))


def _toy(verifier_spec, **extra) -> Problem:
    return Problem(
        id="toy",
        type_id="algebra",
        name="toy",
        artifact_type=extra.pop("artifact_type", "srs_card"),
        problem_spec={
            "kind": "quadratic_factor",
            "a_range": [1, 5],
            "root_range": [-9, 9],
        },
        verifier_spec=verifier_spec,
        **extra,
    )


def test_no_parts_keeps_the_whole_chain(engine):
    full = engine.instantiate(PID, seed=3)
    same = engine.instantiate(PID, seed=3, parts=None)
    assert same.spec.verifier_spec == full.spec.verifier_spec
    assert same.verifier.canonicals == full.verifier.canonicals


def test_parts_keep_only_their_steps_in_the_order_asked(engine):
    full = engine.instantiate(PID, seed=3)
    sub = engine.instantiate(PID, seed=3, parts=("t", "M"))
    picked = [
        i
        for key in ("t", "M")
        for i, s in enumerate(full.spec.verifier_spec)
        if s["part"] == key
    ]
    assert picked, "hyperbola's t and M parts should grade something"
    assert sub.params == full.params
    assert sub.spec.verifier_spec == [full.spec.verifier_spec[i] for i in picked]
    assert sub.verifier.canonicals == [full.verifier.canonicals[i] for i in picked]
    assert [s.value for s in sub.solution.steps] == sub.verifier.canonicals


@pytest.mark.parametrize(
    "parts, match",
    [
        ((), "no parts"),
        (("M", "M"), "more than once"),
        (("M", "nope"), "'nope' tags no step"),
    ],
    ids=["empty", "duplicate", "unknown"],
)
def test_a_request_the_steps_cannot_honour_is_loud(engine, parts, match):
    with pytest.raises(PartFilterError, match=match):
        engine.instantiate(PID, seed=3, parts=parts)


def test_an_untagged_step_is_loud(engine):
    toy = _toy([{"kind": "set_equality", "part": "a"}, {"kind": "set_equality"}])
    with pytest.raises(PartFilterError, match="step 1 has no part"):
        engine.instantiate(toy, seed=1, parts=("a",))


def test_an_index_reference_between_steps_is_loud(engine):
    toy = _toy(
        [
            {"kind": "set_equality", "part": "a"},
            {
                "kind": "symbolic_equality",
                "part": "b",
                "depends_on": [0],
                "symbolic_expr": "step0_result",
            },
        ]
    )
    with pytest.raises(PartFilterError, match="depends_on"):
        engine.instantiate(toy, seed=1, parts=("b",))


def test_gap_fill_cannot_be_filtered(engine):
    toy = _toy(
        [{"kind": "set_equality", "part": "a"}, {"kind": "set_equality", "part": "b"}],
        artifact_type="gap_fill",
        source_id="toy_source",
        blank_steps=[1],
        difficulty="standard",
    )
    with pytest.raises(PartFilterError, match="blank_steps"):
        engine.instantiate(toy, seed=1, parts=("a",))


def _chain_toy():
    return _toy(
        [
            {"kind": "set_equality", "part": "a"},
            {"kind": "symbolic_equality", "part": "b"},
            {
                "kind": "symbolic_equality",
                "part": "c",
                "depends_on": [1],
                "symbolic_expr": "2 * step1_result",
            },
        ],
        artifact_type="practice",
    )


def test_a_reference_within_the_parts_asked_is_renumbered():
    # c carries forward from b; asked for b and c, b is step 0 of the two
    steps = select_part_steps(_chain_toy(), ("b", "c"))
    assert steps[1]["depends_on"] == [0]
    assert sympy.sympify(steps[1]["symbolic_expr"]) == sympy.sympify("2 * step0_result")
    # the problem's own spec is untouched
    assert _chain_toy().verifier_spec[2]["depends_on"] == [1]


def test_a_reference_to_a_part_not_asked_is_loud():
    with pytest.raises(PartFilterError, match="depends_on"):
        select_part_steps(_chain_toy(), ("a", "c"))


def test_a_reference_to_a_part_asked_later_is_loud():
    with pytest.raises(PartFilterError, match="depends_on"):
        select_part_steps(_chain_toy(), ("c", "b"))
