"""/grade reads a typed value in the type's syllabus's notation: an NSC type takes
2,5 and 2.5; a Cambridge type (0580, 0625) takes 2.5 and refuses 2,5, which there
could as well be a thousands separator. The expected value is the one the reply
shows (reveal), and the test only rewrites its decimal mark."""

import pytest

from worksheets.generate import PROBLEMS
from worksheets.grading import UNTYPED_KINDS, UntypedAnswerError, answer_format, grade
from worksheets.syllabus import syllabus_of

CAMBRIDGE_PID = "wavelength_from_wave_speed"  # 0625, one rounded step


def _shown(problem_id: str, seed: int) -> list[str]:
    blank = [{"value": "0"}] * len(answer_format(problem_id))
    steps = grade(problem_id, seed, blank, reveal=True)["steps"]
    return [s["expected_value"] for s in steps]


def _decimal_nsc_type() -> tuple[str, int]:
    """An NSC type with one step, whose shown answer at seed 1 is a decimal."""
    for pid in sorted(PROBLEMS):
        if syllabus_of(pid) != "nsc":
            continue
        slots = answer_format(pid)
        if len(slots) != 1 or slots[0]["kind"] in UNTYPED_KINDS:
            continue
        try:
            (shown,) = _shown(pid, 1)
        except (UntypedAnswerError, ValueError):
            continue
        if "." in shown:
            return pid, 1
    raise AssertionError("no one-step NSC type shows a decimal at seed 1")


def _marks(problem_id: str, seed: int, typed: str) -> tuple[int, bool]:
    r = grade(problem_id, seed, [{"value": typed}])
    (step,) = r["steps"]
    return r["marks_awarded"], step["value_read"]


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_a_cambridge_type_reads_a_point_and_refuses_a_comma(seed):
    (shown,) = _shown(CAMBRIDGE_PID, seed)
    assert "." in shown
    full = grade(CAMBRIDGE_PID, seed, [{"value": shown}])["marks_possible"]
    assert _marks(CAMBRIDGE_PID, seed, shown) == (full, True)
    assert _marks(CAMBRIDGE_PID, seed, shown.replace(".", ",")) == (0, False)


def test_an_nsc_type_reads_both_marks():
    pid, seed = _decimal_nsc_type()
    (shown,) = _shown(pid, seed)
    full = grade(pid, seed, [{"value": shown}])["marks_possible"]
    assert _marks(pid, seed, shown) == (full, True)
    assert _marks(pid, seed, shown.replace(".", ",")) == (full, True)


def test_the_reply_names_its_notation():
    assert grade(CAMBRIDGE_PID, 1, [{"value": "0"}])["notation"] == "cambridge"
    pid, seed = _decimal_nsc_type()
    assert grade(pid, seed, [{"value": "0"}])["notation"] == "nsc"
