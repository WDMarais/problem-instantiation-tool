"""
One question answered on screen (``worksheets/answer_page.py``) and which pad each
answer takes (``worksheets/pads.py``), without a browser: the page posts and marks by
itself, tells a blank or unread answer from a wrong one, and is served only with the
drafts. Numbers only.
"""

import re

import pytest
from fastapi.testclient import TestClient

import demo.app as app_module
from content.renderers.katex_static import _deno_bin
from worksheets.answer_page import NoAnswerPadError, _words_say, mark, slots
from worksheets.generate import PROBLEMS
from worksheets.grading import answer_format, grade
from worksheets.pads import (
    PADS,
    PadSpecError,
    asked_letter,
    asks_text,
    letters_of,
    pad_of,
    printed_letters,
)
from worksheets.variants import variant

PADS_BY_FAMILY = {
    "digit_cards_in_interval": ["number"],
    "factorise_common_factor": ["expression"],
    "linear_both_sides": ["number"],
    "linear_formula_subject": ["expression"],
    "ratio_simplest_form": ["ratio"],
    "simultaneous_one_multiplier": ["named"],
    "time_zone_difference": ["clock", "difference"],
    "whole_number_part_rounded": ["number", "words", "number"],
}


def _have_deno() -> bool:
    try:
        _deno_bin()
    except RuntimeError:
        return False
    return True


def test_a_label_names_the_numbered_term_the_question_asks_for():
    said = "Given that $T_{117} = 25998$, calculate $T_{116}$."
    assert asks_text("$T_?$", said) == "$T_{116}$"
    assert asks_text("$d$", said) == "$d$"
    for none_or_two in ("Calculate $S_{18}$.", "Find $T_{3}$ and $T_{4}$."):
        with pytest.raises(PadSpecError):
            asks_text("$T_?$", none_or_two)


@pytest.mark.parametrize(
    "pid",
    [
        "arithmetic_series",
        "geo_series_in_t",
        "interleaved_sequences_in_x",
        "quad_pattern_from_differences",
    ],
)
def test_every_draw_of_a_numbered_term_has_its_label(pid):
    (asks, part) = next((s.asks, s.part) for s in slots(pid) if "T_?" in s.asks)
    for seed in range(1, 40):
        card = PROBLEMS[pid].template(variant(pid, seed).params)
        said = next(sp.instruction for sp in card.subparts if sp.part == part)
        assert re.fullmatch(r"\$T_\{\d+\}\$", asks_text(asks, said)), (seed, said)


def test_a_letter_naming_a_point_is_in_maths_type_in_every_label():
    for pid, entry in PROBLEMS.items():
        spec = entry.problem.verifier_spec or []
        for step in spec if isinstance(spec, list) else [spec]:
            asks = step.get("asks", "")
            assert not re.search(r"\b[A-Z]\b", re.sub(r"\$[^$]*\$", "", asks)), pid
            assert asks != "the term", pid


needs_deno = pytest.mark.skipif(not _have_deno(), reason="needs Deno (KaTeX)")


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(app_module, "DRAFTS", True)
    return TestClient(app_module.app)


def _expected(problem_id, seed):
    blank = [{"value": ""}] * len(answer_format(problem_id))
    steps = grade(problem_id, seed, blank, reveal=True)["steps"]
    return {f"a{s['index']}": s["expected_value"].split(" or ")[0] for s in steps}


def test_every_family_of_the_first_version_has_its_pads():
    for problem_id, want in PADS_BY_FAMILY.items():
        assert [s["pad"] for s in answer_format(problem_id)] == want
        assert [s.pad for s in slots(problem_id)] == want


def test_every_pad_named_in_the_library_is_one():
    for entry in PROBLEMS.values():
        spec = entry.problem.verifier_spec or []
        for step in spec if isinstance(spec, list) else [spec]:
            assert pad_of(step) in PADS | {None}


def test_a_step_cant_name_an_unknown_pad_or_overrule_its_kind():
    with pytest.raises(PadSpecError):
        pad_of({"kind": "symbolic_equality", "pad": "abacus"})
    with pytest.raises(PadSpecError):
        pad_of({"kind": "ratio", "pad": "number"})


def test_the_letters_are_the_ones_the_question_prints():
    def card(problem_id, seed=3):
        params = variant(problem_id, seed).params
        return PROBLEMS[problem_id].template(params, detail="full")

    formula = card("linear_formula_subject")
    assert printed_letters(formula) == ["d", "r"]  # the subject too, not only d
    assert asked_letter(formula.instruction) == "r"
    # not the letters of \begin{array}{ll}
    assert printed_letters(card("simultaneous_one_multiplier")) == ["x", "y"]
    assert printed_letters(card("digit_cards_in_interval")) == []
    assert asked_letter(card("factorise_common_factor").instruction) is None


def test_a_type_without_a_pad_for_every_step_is_refused(client):
    with pytest.raises(NoAnswerPadError):
        slots("nope")
    with pytest.raises(NoAnswerPadError):
        slots("quadratic_inequality")
    assert client.get("/answer/quadratic_inequality?seed=1").status_code == 404


def test_the_page_is_a_draft(client, monkeypatch):
    monkeypatch.setattr(app_module, "DRAFTS", False)
    assert client.get("/answer/linear_both_sides?seed=1").status_code == 404
    assert client.post("/answer/linear_both_sides?seed=1").status_code == 404


@pytest.mark.parametrize("problem_id", PADS_BY_FAMILY)
@pytest.mark.parametrize("seed", range(1, 21))
def test_the_expected_answer_as_text_is_right(problem_id, seed):
    outcomes = mark(problem_id, seed, _expected(problem_id, seed))
    assert {o.state for o in outcomes.values()} == {"right"}


def test_blank_unread_and_wrong_are_told_apart():
    assert mark("linear_both_sides", 3, {"a0": "  "}) is None
    states = [
        o.state
        for o in mark(
            "whole_number_part_rounded", 3, {"a0": "12 726 books", "a2": "5"}
        ).values()
    ]
    assert states == ["unread", "blank", "wrong"]


def test_a_right_final_answer_makes_up_for_working_left_blank():
    working, final = slots("time_zone_difference")
    assert working.optional and not final.optional
    given = _expected("time_zone_difference", 3)
    outcomes = mark("time_zone_difference", 3, {"a1": given["a1"]})
    assert [(o.state, o.marks) for o in outcomes.values()] == [
        ("implied", 1),
        ("right", 2),
    ]


@needs_deno
def test_the_page_works_without_a_script(client):
    url = "/answer/linear_both_sides?seed=3"
    asked = client.get(url).text
    assert re.search(r'<input id="a0" name="a0" value=""', asked)
    assert "katex-error" not in asked
    right = client.post(url, data={"a0": "-4/3"}).text
    assert "2 of 2 marks" in right and 'value="-4/3"' in right
    assert "0 of 2 marks" in client.post(url, data={"a0": "4/3"}).text
    assert "Fill in an answer first" in client.post(url, data={"a0": ""}).text


@needs_deno
def test_what_was_typed_comes_back_as_text_only(client):
    page = client.post(
        "/answer/linear_both_sides?seed=3", data={"a0": '"><script>$x$</script>'}
    ).text
    assert '"><script>$x$' not in page
    # unread: asked for again, with no score
    assert "couldn't read" in page and "of 2 marks" not in page


def test_an_oversized_or_malformed_post_is_refused(client):
    url = "/answer/linear_both_sides?seed=3"
    assert client.post(url, content=b"a0=" + b"1" * 5000).status_code == 413
    assert client.post(url, content=b"a0=\xff\xfe").status_code == 400
    assert client.post(url, data={"a0": "1" * 201}).status_code == 422


def test_an_unseeded_link_is_sent_to_a_seed(client):
    reply = client.get("/answer/linear_both_sides", follow_redirects=False)
    assert re.search(r"seed=\d+$", reply.headers["location"])


@needs_deno
@pytest.mark.parametrize(
    ("typed", "said"),
    [
        (
            "six hundred and seventy four",
            "0 of 1 mark. Your words say 674; the question asks for 19\xa0326.",
        ),
        (
            "nineteen thousand and twenty six",
            "Your words say 19\xa0026; the question asks for 19\xa0326.",
        ),
        ("nineteen three hundred", "0 of 1 mark. These words don't make a number."),
    ],
)
def test_wrong_words_are_read_back(client, typed, said):
    url = "/answer/whole_number_part_rounded?seed=1"
    assert said in client.post(url, data={"a1": typed}).text


@needs_deno
def test_only_wrong_words_are_read_back(client):
    url = "/answer/whole_number_part_rounded?seed=1"
    right = "nineteen thousand three hundred twenty six"
    for typed in ({"a1": right}, {"a0": "5"}, {"a1": "19 326"}):
        page = client.post(url, data=typed).text
        assert "Your words say" not in page and "make a number" not in page


def test_the_number_is_named_only_where_the_question_prints_it():
    assert _words_say("six", "Write 119\xa0326 in words.", 19326) == "Your words say 6."
    assert _words_say("six", "Write the total in words.", 19326) == "Your words say 6."


def test_a_value_per_letter_keeps_the_letters_of_its_question():
    problem_id = "simultaneous_one_multiplier"
    (step,) = [PROBLEMS[problem_id].problem.verifier_spec]
    step = step[0] if isinstance(step, list) else step
    card = PROBLEMS[problem_id].template(variant(problem_id, 3).params)
    assert letters_of(step, card) == printed_letters(card) != []
