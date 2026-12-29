"""The algebra check's page (placement/page.py), driven through the site: a right
answer typed for every kind, what is asked again rather than marked wrong, what the
result says to whom, and that nothing typed gets into an address."""

from __future__ import annotations

import re
from html import unescape

import pytest
import sympy
from fastapi.testclient import TestClient

from content.renderers.katex_static import _deno_bin
from demo.app import app
from placement.estimate import EASY, KINDS, MEDIUM, Answer, item
from placement.page import (
    BOXES,
    PATH,
    PRACTICE,
    AnswerUnreadError,
    CheckRequestError,
    render_shared,
    share_code,
)
from worksheets.paper import PAPERS

client = TestClient(app)


def _have_deno() -> bool:
    try:
        _deno_bin()
    except RuntimeError:
        return False
    return True


needs_deno = pytest.mark.skipif(not _have_deno(), reason="needs Deno (KaTeX)")


def _text(v) -> str:
    """A number as an NSC student types it: a decimal comma, a fraction."""
    return str(v).replace(".", ",")


def _typed(kind: str, expected: dict) -> dict[str, str]:
    """The boxes for the model's own answer."""
    values = list(expected.values())
    if kind == "formula":
        big, small = values[1], values[0]
        return {"a": _text(big), "b": _text(small)}  # either order will do
    (value,) = values
    if kind == "inequality":
        if isinstance(value, sympy.Interval):
            return {
                "lo": _text(value.start),
                "hi": _text(value.end),
                "lo_sign": "lt" if value.left_open else "le",
                "hi_sign": "lt" if value.right_open else "le",
            }
        left, right = sorted(value.args, key=lambda i: i.start)
        return {
            "p_sign": "lt" if left.right_open else "le",
            "p_end": _text(left.end),
            "q_sign": "gt" if right.left_open else "ge",
            "q_end": _text(right.start),
        }
    if kind == "simultaneous":
        return {
            f"{letter}{n}": _text(v)
            for n, point in enumerate(value, 1)
            for letter, v in zip("xy", point)
        }
    roots = value if isinstance(value, frozenset) else [value]
    return dict(zip("ab", map(_text, roots)))


def _reads(kind: str, seed: int, typed: dict[str, str]) -> bool:
    it = item(kind, seed)
    return it.passed(BOXES[kind].read(it, typed))


# ── reading and marking ──────────────────────────────────────────────────────────


@pytest.mark.parametrize("kind", KINDS)
def test_the_right_answer_typed_is_right(kind):
    for seed in range(1, 41):
        typed = _typed(kind, item(kind, seed).expected())
        assert _reads(kind, seed, typed), (seed, typed)


@pytest.mark.parametrize("kind", KINDS)
def test_one_number_changed_is_wrong(kind):
    for seed in range(1, 16):
        typed = _typed(kind, item(kind, seed).expected())
        for key in [k for k in typed if not k.endswith("_sign")]:
            assert not _reads(kind, seed, {**typed, key: "97"}), (seed, key, typed)


def test_an_extra_answer_is_wrong_even_where_the_model_holds_one_number():
    seeds = [
        s
        for s in range(1, 60)
        if item("exponential", s).problem_id == "exponential_common_base"
    ]
    assert seeds
    for seed in seeds:
        typed = _typed("exponential", item("exponential", seed).expected())
        assert _reads("exponential", seed, {**typed, "b": typed["a"]})  # said twice
        assert not _reads("exponential", seed, {**typed, "b": "97"})


def test_a_strict_sign_is_not_a_loose_one():
    swap = {"lt": "le", "le": "lt", "gt": "ge", "ge": "gt"}
    for seed in range(1, 16):
        typed = _typed("inequality", item("inequality", seed).expected())
        for key in [k for k in typed if k.endswith("_sign")]:
            assert not _reads("inequality", seed, {**typed, key: swap[typed[key]]})


@pytest.mark.parametrize(
    "kind, typed",
    [
        ("factorise", {}),
        ("factorise", {"a": "3 or 4"}),
        ("factorise", {"a": "x"}),
        ("factorise", {"a": "1/0"}),
        ("factorise", {"a": "9" * 300}),
        ("factorise", {"a": "__import__('os')"}),
        ("formula", {"a": "1,5"}),
        ("simultaneous", {}),
        ("simultaneous", {"x1": "3"}),
        ("inequality", {}),
        ("inequality", {"lo": "3"}),
        ("inequality", {"lo": "3", "lo_sign": "gt", "hi": "5", "hi_sign": "lt"}),
        ("inequality", {"p_sign": "lt"}),
        ("inequality", {"p_sign": "lt", "p_end": "sqrt(-1)"}),
        ("inequality", {"lo": "3", "p_sign": "lt", "p_end": "2"}),
    ],
)
def test_what_cannot_be_read_is_not_marked(kind, typed):
    with pytest.raises(AnswerUnreadError):
        BOXES[kind].read(item(kind, 1), typed)


# ── the whole check, on the site ─────────────────────────────────────────────────


def _post(**form):
    return client.post(PATH, data=form)


def _take(right: set[str], seed: int = 7, writing: str = "no") -> str:
    """The result page for someone who gets these kinds right."""
    so_far = ""
    page = _post(seed=seed, writing=writing)
    for kind in KINDS:
        assert page.status_code == 200, page.text
        if 'name="so_far"' not in page.text:
            break
        assert f'name="so_far" value="{so_far}"' in page.text
        ok = kind in right
        typed = _typed(kind, item(kind, seed).expected()) if ok else {}
        page = _post(
            seed=seed,
            writing=writing,
            so_far=so_far,
            do="answer" if ok else "skip",
            **typed,
        )
        so_far += "1" if ok else "0"
    assert 'name="so_far"' not in page.text
    return page.text


@needs_deno
def test_everything_right_says_so_and_what_to_do_next():
    page = _take(set(KINDS), writing="yes")
    assert "get most of the marks for algebra" in page and "a whole Paper 1" in page
    assert "30%" not in page and "only marked final answers" not in page
    assert "you'd pass" not in unescape(page).lower().replace("could you", "")
    assert f"{PATH}/result?r=1-1111111" in page


@needs_deno
def test_one_miss_is_not_told_only_that_it_passes():
    page = _take(set(KINDS) - {"simultaneous"}, writing="yes")
    assert "more than half the marks for algebra" in page and "30%" not in page
    assert "only marked final answers" in page and "not a reason to stop" in page


@needs_deno
def test_just_over_the_pass_mark_is_told_so():
    page = _take({*EASY, "exponential"}, writing="yes")
    assert "between 30% and half the marks" in page and "no reason to stop" in page
    assert "30% is the lowest pass mark" in page


@needs_deno
def test_two_easy_misses_end_it_and_a_student_gets_practice():
    page = _take({"formula"}, writing="yes")
    assert "less than 30%" in page and page.count("(not asked)") == len(MEDIUM)
    assert "parts=1.1.1" in page and f"{PATH}/result?r=1-001" in page
    assert "helping someone" not in page and "least you can expect" not in page


@needs_deno
def test_an_adult_is_told_that_solving_is_not_explaining():
    page = _take(set(EASY))
    assert "close to 30%" in page
    assert "Explaining one" in page.replace("\n", " ")
    assert "writing this year" not in page
    none = _take(set())
    assert "Explaining one" not in none and "Want it back?" in none


@needs_deno
def test_an_unreadable_answer_asks_again_and_keeps_what_was_typed():
    page = _post(seed=7, writing="no", so_far="1", do="answer", a='$x$"><script>', b="")
    assert page.status_code == 200
    assert 'name="so_far" value="1"' in page.text and "Question 2 of 3" in page.text
    assert 'role="alert"' in page.text
    # below the nav: the site's own scripts come before it
    assert '"><script>' not in page.text.partition("</nav>")[2]
    typed = re.search(r'<input name="a" value="([^"]*)"', page.text)[1]
    assert unescape(typed) == '$x$"><script>'


@needs_deno
def test_the_next_question_says_how_the_last_one_went():
    page = _post(seed=7, writing="no", so_far="", do="skip").text
    assert "Question 1:" in page and "Not right" in page and "its working" in page


@pytest.mark.parametrize(
    "form",
    [
        {},
        {"seed": "0", "writing": "no"},
        {"seed": "10000", "writing": "no"},
        {"seed": "7", "writing": '"><b>'},
        {"seed": "7", "writing": "no", "so_far": "2", "do": "skip"},
        {"seed": "7", "writing": "no", "so_far": "1111111", "do": "skip"},
        {"seed": "7", "writing": "no", "so_far": "000", "do": "skip"},
        {"seed": "7", "writing": "no", "so_far": "0001", "do": "skip"},
        {"seed": "7", "writing": "no", "so_far": "1", "do": "nope"},
        {"seed": "7", "writing": "no", "so_far": "1"},
    ],
)
def test_a_form_this_page_did_not_make_is_refused(form):
    assert client.post(PATH, data=form).status_code == 400


def test_too_much_typed_and_bytes_that_are_not_text_are_refused():
    assert _post(seed=7, writing="no", a="1" * 5000).status_code == 413
    headers = {"content-type": "application/x-www-form-urlencoded"}
    assert client.post(PATH, content=b"\xff", headers=headers).status_code == 400


# ── the link ─────────────────────────────────────────────────────────────────────


@needs_deno
def test_the_link_shows_the_result_and_nothing_for_its_owner():
    answers = [Answer(k, k != "surd") for k in KINDS]
    page = client.get(f"{PATH}/result", params={"r": share_code(answers)})
    assert page.status_code == 200
    assert "Probably more than half the marks for algebra" in page.text
    assert page.text.count("✓") == 6 and page.text.count("✗") == 1
    for not_theirs in ("Share your result", "writing this year", "its working"):
        assert not_theirs not in page.text
    assert f'href="{PATH}"' in page.text
    assert 'property="og:title"' in page.text


@pytest.mark.parametrize(
    "code", ["", "1-", "2-111", "1-11", "1-1111", "1-0001111", "x"]
)
def test_a_link_no_result_has_is_not_found(code):
    with pytest.raises(CheckRequestError):
        render_shared(code)
    assert client.get(f"{PATH}/result", params={"r": code}).status_code == 404


def test_every_kind_has_boxes_and_practice_on_a_served_paper():
    assert BOXES.keys() == PRACTICE.keys() == KINDS.keys()
    for kind, (pid, part) in PRACTICE.items():
        slot = next(s for s in PAPERS[pid].slots if s.number == part)
        assert slot.problem_id in KINDS[kind].answers, kind


def test_the_help_page_says_what_happens_to_the_answers():
    words = " ".join(client.get("/help").text.split())
    assert "marked and dropped, not kept" in words
