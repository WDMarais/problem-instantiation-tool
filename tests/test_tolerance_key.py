"""A numeric step's ``tolerance_key``: its band read from the draw's params (a
map's ± 0.1 cm is ± 0.1 × the scale in km), widened by a hair so a value typed
exactly on the edge is not lost to binary rounding. Numbers only."""

import pytest
import sympy

from problem_instantiation_tool.exceptions import CanonicalResolutionError
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from problem_instantiation_tool.verifier import build_verifier_chain

_STEP = {
    "kind": "numeric_equality",
    "marks_possible": 1,
    "param_key": "d",
    "tolerance_key": "band",
}


def _marks(spec, params, typed):
    chain = build_verifier_chain([spec], params)
    attempt = SolutionAttempt(steps=[SubmittedStep(sympy.Rational(typed))])
    return chain.rate(attempt).marks_awarded


@pytest.mark.parametrize(
    "typed, marks",
    [("33", 1), ("32.7", 1), ("33.3", 1), ("32.69", 0), ("33.31", 0)],
)
def test_the_band_comes_from_the_params(typed, marks):
    params = {"d": sympy.Integer(33), "band": sympy.Rational(3, 10)}
    assert _marks(_STEP, params, typed) == marks


def test_a_different_draw_gets_a_different_band():
    params = {"d": sympy.Integer(33), "band": sympy.Rational(1, 10)}
    assert _marks(_STEP, params, "33.1") == 1
    assert _marks(_STEP, params, "33.3") == 0


def test_a_spec_without_one_is_unchanged():
    spec = {k: v for k, v in _STEP.items() if k != "tolerance_key"}
    params = {"d": sympy.Integer(33), "band": sympy.Rational(3, 10)}
    assert _marks(spec, params, "33") == 1
    assert _marks(spec, params, "33.1") == 0


@pytest.mark.parametrize(
    "change, params",
    [
        ({"kind": "rounded_equality", "sf": 3}, {"d": 33, "band": 0.3}),
        ({"tolerance": 0.3}, {"d": 33, "band": 0.3}),
        ({}, {"d": 33}),
    ],
    ids=["not numeric", "both given", "no such param"],
)
def test_a_tolerance_key_that_cannot_resolve_raises(change, params):
    with pytest.raises(CanonicalResolutionError):
        build_verifier_chain([_STEP | change], params)
