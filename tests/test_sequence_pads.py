"""
Which pad each sequence answer takes (``worksheets/pads.py``), and that the answer can
be given through it: the letters are on the pad, the number fits its boxes, the text is
read, and full marks follow. Where one question has several boxes, each says what goes
in it. Numbers only.
"""

import functools
import re

import pytest

import worksheets.templates.sequences as school
import worksheets.templates.sequences_practice as practice
from worksheets.answer_page import NoAnswerPadError, render_answer_html, slots
from worksheets.generate import PROBLEMS
from worksheets.grading import answer_format, grade
from worksheets.pads import EXPRESSION, NUMBER, printed_letters
from worksheets.variants import _engine

_IDS = sorted(
    pid
    for pid, e in PROBLEMS.items()
    if e.template.__module__ in (school.__name__, practice.__name__)
    and e.problem.verifier_spec
)
# answers no pad can give yet: a power with n on top, a set of values, an interval, the
# name of a type, a multiple of pi, a time on a slow clock
_NO_PAGE = {
    "geo_seq_nth_term_formula",
    "geo_seq_nth_term_unlabeled",
    "geo_sigma_upper_limit",
    "series_to_sigma",
    "geo_terms_in_x",
    "geo_convergence_in_x",
    "quad_seq_shift_negative",
    "identify_sequence_type",
    "possible_sequence_types",
    "shrinking_circles",
    "slow_clock_series",
}
_SEEDS = range(1, 9)
_MAX_DIGITS = 12  # NumberField.max in demo/static/pad.js


@functools.cache
def _revealed(pid):
    """The expected text of every step, by seed."""
    blank = [{"value": ""}] * len(answer_format(pid))
    return {
        s: [x["expected_value"] for x in grade(pid, s, blank, reveal=True)["steps"]]
        for s in _SEEDS
    }


@pytest.mark.parametrize("pid", _IDS)
def test_a_family_has_all_its_pads_or_is_known_to_lack_one(pid):
    if pid in _NO_PAGE:
        with pytest.raises(NoAnswerPadError):
            slots(pid)
    else:
        assert {s.pad for s in slots(pid)} <= {NUMBER, EXPRESSION}


@pytest.mark.parametrize("pid", _IDS)
def test_the_pad_can_give_the_answer(pid):
    pads = [s["pad"] for s in answer_format(pid)]
    for seed, texts in _revealed(pid).items():
        params = _engine().instantiate(pid, seed=seed).params
        letters = set(printed_letters(PROBLEMS[pid].template(params)))
        for pad, text in zip(pads, texts):
            if pad == NUMBER:
                assert re.fullmatch(r"-?\d+(\.\d+)?(/\d+)?", text), (seed, text)
                assert max(map(len, re.findall(r"\d+", text))) <= _MAX_DIGITS, seed
            elif pad == EXPRESSION:
                assert set(re.findall("[A-Za-z]", text)) <= letters, (seed, text)


@pytest.mark.parametrize("pid", sorted(set(_IDS) - _NO_PAGE))
def test_the_expected_text_earns_full_marks(pid):
    for seed, texts in _revealed(pid).items():
        got = grade(pid, seed, [{"value": t} for t in texts])
        assert got["marks_awarded"] == got["marks_possible"], seed


@pytest.mark.parametrize("pid", sorted(set(_IDS) - _NO_PAGE))
def test_several_boxes_in_one_question_each_say_what_goes_in(pid):
    by_part: dict = {}
    for s in slots(pid):
        by_part.setdefault(s.part, []).append(s.asks)
    for part, asks in by_part.items():
        if len(asks) > 1:
            assert all(asks) and len(set(asks)) == len(asks), (part, asks)


def test_a_far_term_is_typed_as_a_power():
    pid = "interleaved_sequences_in_x"
    at = [s["pad"] for s in answer_format(pid)].index(EXPRESSION, 3)
    for seed in _SEEDS:
        p = _engine().instantiate(pid, seed=seed).params
        answers = [{"value": ""}] * len(answer_format(pid))
        answers[at] = {"value": f"(1/{p['q']})^{p['j']}"}
        assert grade(pid, seed, answers)["steps"][at]["marks_awarded"] == 1


def test_the_page_shows_a_parts_own_maths_and_names_each_box():
    page = render_answer_html("arith_series_term_sum_sigma", 1, None)
    params = _engine().instantiate("arith_series_term_sum_sigma", seed=1).params
    card = PROBLEMS["arith_series_term_sum_sigma"].template(params)
    assert any(sp.display_math for sp in card.subparts)
    assert page.count('class="katex-display"') >= 1
    page = render_answer_html("geo_series_sigma", 1, None)
    assert "Your answer: the number of terms" in page


def test_a_show_that_part_says_it_is_not_marked_here():
    page = render_answer_html("quad_pattern_context_max", 1, None)
    assert page.count("it isn't marked here") == 1
