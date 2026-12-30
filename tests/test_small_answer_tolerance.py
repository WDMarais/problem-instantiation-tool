"""
Steps whose answer is often smaller than the 0,005 a decimal is allowed by default: half
or double the answer must be wrong, and the answer to three significant figures right
wherever the question does not ask for an exact form.
"""

import pytest
import sympy

from content.steps.exact import exact
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.generate import PROBLEMS
from worksheets.variants import _engine

_SMALL = [
    ("geo_series_in_t", "term"),
    ("shrinking_circles", "r_target"),
    ("shrinking_circles", "power"),
    ("interleaved_sequences_in_x", "next_num"),
    ("interleaved_sequences_in_x", "far"),
    ("log_find_unknown", "x"),
]


def _marks(inst, index, value) -> int:
    """The marks for ``value`` at one step, every other step left empty."""
    blank = [SubmittedStep("")] * index
    attempt = SolutionAttempt(steps=[*blank, SubmittedStep(value)])
    return inst.verifier.rate(attempt).marks_awarded


@pytest.mark.parametrize("pid, key", _SMALL)
def test_half_or_double_a_small_answer_is_wrong(pid, key):
    spec = PROBLEMS[pid].problem.verifier_spec
    index = next(i for i, s in enumerate(spec) if s["param_key"] == key)
    small = 0
    for seed in range(40):
        inst = _engine().instantiate(pid, seed=seed)
        answer = sympy.sympify(exact(inst.params[key]))
        if not 0 < abs(answer) < sympy.Rational(1, 20):
            continue
        small += 1
        assert _marks(inst, index, str(answer)), (seed, answer)
        for slip in (answer / 2, answer * 2):
            assert not _marks(inst, index, str(slip)), (seed, answer, slip)
        if not spec[index].get("require_exact_form"):
            rounded = f"{float(answer):.3g}"
            assert _marks(inst, index, rounded), (seed, answer, rounded)
    assert small >= 3
