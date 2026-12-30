"""How long an answer a line of maths takes: far past any right one, and no further."""

import pytest

from worksheets.generate import PROBLEMS
from worksheets.grading import GradeRequestError, answer_format, expected_text, grade
from worksheets.pads import LINES, MAX_ITEMS, PadSpecError, items_in, max_items, pad_of
from worksheets.variants import _engine


def _steps(pid):
    spec = PROBLEMS[pid].problem.verifier_spec or []
    return spec if isinstance(spec, list) else [spec]


ON_A_LINE = sorted(p for p in PROBLEMS if any(pad_of(s) in LINES for s in _steps(p)))


@pytest.mark.parametrize(
    "text, n",
    [
        ("-3x^2 + 18", 8),
        ("-3*x**2 + 18", 8),  # as the marking writes it
        ("(-3*(x)^(2))+(18)", 8),  # as the editor does
        ("sqrt(12) or -log_3(x)", 8),
        ("x <= -9 or -1 <= x < 0", 11),
        ("", 0),
    ],
)
def test_items_are_counted_as_keys_are(text, n):
    assert items_in(text) == n


@pytest.mark.parametrize("pid", ON_A_LINE)
def test_a_right_answer_takes_at_most_half_the_items(pid):
    """So a longer way of writing it fits too. A type that fails here names its own
    ``items`` on the step."""
    slots = answer_format(pid)
    for seed in range(1, 21):
        canonicals = _engine().instantiate(pid, seed=seed).verifier.canonicals
        for slot, step, right in zip(slots, _steps(pid), canonicals):
            if slot["pad"] in LINES:
                text = expected_text(slot, step, right)
                assert 2 * items_in(text) <= slot["max_items"], (seed, text)


def test_grading_refuses_a_longer_one_and_says_why():
    pid = "factorise_common_factor"
    (slot,) = answer_format(pid)
    assert slot["max_items"] == MAX_ITEMS
    grade(pid, 1, [{"value": "+".join("1" * 10) + "+"}])  # 20, and unreadable
    grade(pid, 1, [{"value": "3(" + "x + " * 8 + "12)"}])  # 19
    with pytest.raises(GradeRequestError, match="21 items; .* at most 20"):
        grade(pid, 1, [{"value": "3(" + "x + " * 9 + "12)"}])


@pytest.mark.parametrize(
    "step",
    [
        {"pad": "number", "items": 40},  # boxes, with their own length
        {"pad": "expression", "items": MAX_ITEMS},  # says nothing
        {"kind": "numeric_equality", "items": 40},  # no pad at all
    ],
)
def test_a_limit_of_its_own_is_for_a_line_and_a_higher_one(step):
    with pytest.raises(PadSpecError):
        max_items(step)
