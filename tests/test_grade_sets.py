"""/grade reads the answers that are not one value: several solutions, points, an
interval or a union, in the text ``reveal`` shows and in a student's other wordings.
Numbers only."""

import pytest

from worksheets.grading import answer_format, grade

FAMILIES = [
    "exponential_equation",  # solutions
    "hyperbola_and_line",  # x not 1, a union, two values of k
    "parabola_and_line",
    "parabola_at_hyperbola_centre",
    "log_inverse_shifted_range",
    "exponential_and_line",  # a power of a letter, a log
]
SETS = ("set_equality", "set_solution")


def _blank(pid):
    return [{"value": ""}] * len(answer_format(pid))


@pytest.mark.parametrize("pid", FAMILIES)
def test_the_text_reveal_shows_earns_full_marks(pid):
    for seed in range(1, 6):
        shown = [
            s["expected_value"]
            for s in grade(pid, seed, _blank(pid), reveal=True)["steps"]
        ]
        steps = grade(pid, seed, [{"value": t} for t in shown])["steps"]
        for step, text in zip(steps, shown):
            if step["kind"] in SETS:
                assert step["marks_awarded"] == step["marks_possible"], (seed, text)


def _one(pid, seed, index, text):
    answers = _blank(pid)
    answers[index] = {"value": text}
    step = grade(pid, seed, answers)["steps"][index]
    return step["marks_awarded"], step["value_read"]


@pytest.mark.parametrize(
    "text, got",
    [
        ("x ≥ 0 and x < 1", (0, False)),
        ("x ≤ 0 or 1 < x ≤ 12", (2, True)),
        ("(-∞ ; 0] ∪ (1 ; 12]", (2, True)),
        ("x ≤ 0 or 1 ≤ x ≤ 12", (0, True)),  # 1 is the asymptote
        ("x ≤ 0", (0, True)),
        ("5", (0, True)),
    ],
)
def test_an_interval_is_marked_by_what_it_holds(text, got):
    # f(x) + g(x) >= 0 at seed 1: x <= 0 or 1 < x <= 12
    assert _one("hyperbola_and_line", 1, 6, text) == got


@pytest.mark.parametrize("text", ["8 or 16", "k = 16 or k = 8", "16 ; 8", "8 and 16"])
def test_two_values_in_any_order(text):
    assert _one("hyperbola_and_line", 1, 7, text) == (1, True)


@pytest.mark.parametrize(
    "text, marks",
    [
        ("-log_3(x)", 1),
        ("log_(1/3)(x)", 1),
        ("log(x)/log(1/3)", 1),
        ("log_3(1/x)", 1),
        ("log_3(x)", 0),
    ],
)
def test_a_log_is_right_to_either_base(text, marks):
    # the inverse of (1/3)^x
    assert _one("exponential_and_line", 1, 7, text) == (marks, True)
