"""
Which pad each function and exponent answer takes (``worksheets/pads.py``), and that the
answer can be given through it: its letters are the pad's, it is made of what the pad's
keys make, and the text ``reveal`` shows is read and earns full marks. Numbers only.
"""

import functools
import re

import pytest
import sympy

import worksheets.templates.exponents as exponents
import worksheets.templates.functions as functions
from worksheets.answer_page import slots
from worksheets.generate import PROBLEMS
from worksheets.grading import answer_format, grade
from worksheets.pads import (
    EXPRESSION,
    INTERVAL,
    LOG,
    NUMBER,
    POINT,
    SOLUTIONS,
    PadSpecError,
    letters_of,
    pad_of,
)
from worksheets.variants import _engine

# analytical geometry or Cambridge, in the same modules
_ELSEWHERE = {
    "circle_from_graph",
    "lines_region_draw",
    "monomial_quotient_indices",
    "speed_time_decelerate",
}
_IDS = sorted(
    {
        pid
        for pid, e in PROBLEMS.items()
        if e.template.__module__ in (functions.__name__, exponents.__name__)
    }
    - _ELSEWHERE
    | {"parabola_inverse"}
)
_SEEDS = range(1, 21)
_MAX_DIGITS = 12  # NumberField.max in demo/static/pad.js
_NUMBER = r"-?\d+(?:/\d+)?"


def _steps(pid):
    spec = PROBLEMS[pid].problem.verifier_spec
    return spec if isinstance(spec, list) else [spec]


@functools.cache
def _revealed(pid):
    """The expected text of every step, by seed."""
    blank = [{"value": ""}] * len(answer_format(pid))
    return {
        s: [x["expected_value"] for x in grade(pid, s, blank, reveal=True)["steps"]]
        for s in _SEEDS
    }


@pytest.mark.parametrize("pid", _IDS)
def test_every_answer_has_a_pad(pid):
    assert {s.pad for s in slots(pid)} <= {
        NUMBER,
        EXPRESSION,
        LOG,
        SOLUTIONS,
        INTERVAL,
        POINT,
    }


@pytest.mark.parametrize("pid", _IDS)
def test_the_pad_can_give_the_answer(pid):
    for seed, texts in _revealed(pid).items():
        params = _engine().instantiate(pid, seed=seed).params
        card = PROBLEMS[pid].template(params)
        for step, text in zip(_steps(pid), texts):
            pad, letters = pad_of(step), set(letters_of(step, card))
            where = (seed, step["param_key"] if "param_key" in step else "", text)
            assert max(map(len, re.findall(r"\d+", text)), default=0) <= _MAX_DIGITS
            if pad == NUMBER:
                assert re.fullmatch(_NUMBER, text), where
            elif pad == POINT:
                assert re.fullmatch(rf"\({_NUMBER} ; {_NUMBER}\)", text), where
            elif pad == INTERVAL:
                # numbers a key can type; the letter is the pad's own
                bare = re.sub(rf"{_NUMBER}|x|or|[<>≤≥=≠∈ℝ ]|sqrt\(\d+\)", "", text)
                assert not bare.strip("*/-"), where
                assert len(letters) == 1
            elif pad == SOLUTIONS:
                for value in text.split(" or "):
                    assert not sympy.sympify(value).free_symbols, where
            else:
                used = set(re.findall("[A-Za-z]", re.sub("sqrt|log", "", text)))
                assert used <= letters, where
                assert "log" not in text or pad == LOG, where


@pytest.mark.parametrize("pid", _IDS)
def test_the_expected_text_earns_full_marks(pid):
    for seed, texts in _revealed(pid).items():
        got = grade(pid, seed, [{"value": t} for t in texts])
        assert got["marks_awarded"] == got["marks_possible"], (seed, texts)


@pytest.mark.parametrize("pid", _IDS)
def test_several_boxes_in_one_question_each_say_what_goes_in(pid):
    by_part: dict = {}
    for s in slots(pid):
        by_part.setdefault(s.part, []).append(s.asks)
    for part, asks in by_part.items():
        if len(asks) > 1:
            assert all(asks) and len(set(asks)) == len(asks), (part, asks)


@pytest.mark.parametrize(
    "step",
    [
        {"kind": "symbolic_equality", "pad": "interval"},
        {"kind": "set_equality", "pad": "interval"},
        {"kind": "set_solution", "pad": "solutions"},
        {"kind": "set_solution", "pad": "point"},
    ],
)
def test_a_pad_whose_text_the_kind_cant_read_is_refused(step):
    with pytest.raises(PadSpecError):
        pad_of(step)


@pytest.mark.parametrize(
    "step",
    [
        {"kind": "set_solution", "pad": "interval"},  # of which letter?
        {"kind": "set_solution", "pad": "interval", "letters": "xy"},
        {"pad": "number", "letters": "x"},
        {"pad": "expression", "letters": "x y"},
    ],
)
def test_letters_that_dont_fit_the_pad_are_refused(step):
    params = _engine().instantiate("line_from_graph", seed=1).params
    with pytest.raises(PadSpecError):
        letters_of(step, PROBLEMS["line_from_graph"].template(params))
