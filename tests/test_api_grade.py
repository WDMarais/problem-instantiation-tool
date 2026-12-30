"""
Grading over the JSON API: ``/api/answer_format`` and ``/api/grade``
(``worksheets.grading``).

What these pin:

- the right answer, worked out from what the card prints (never from the
  generator's params), earns every mark the engine grades;
- value and reason are judged apart: the right value with the wrong theorem keeps
  the value mark and is named ``semantic_error``, the "right answer, wrong reason"
  signal an eval counts;
- a reason is graded the same whether picked from the menu or typed as one of its
  accepted wordings, and a correct reason in other words is (knowingly) wrong;
- typed values are read by a whitelist, never evaluated, and text outside it is an
  unreadable answer that scores nothing rather than an error;
- a malformed request is refused with the reason, and the expected answers are
  withheld unless asked for.
"""

from __future__ import annotations

import re

import pytest
import sympy
from fastapi.testclient import TestClient

from demo.app import app
from worksheets.generate import PROBLEMS
from worksheets.grading import (
    UNTYPED_KINDS,
    UnreadableValueError,
    ValueOverLimitError,
    _steps,
    answer_format,
    expected_text,
    read_value,
    reason_problems,
)
from worksheets.variants import _engine, variant

client = TestClient(app)
SEEDS = [1, 2, 3]

OPPOSITE = "cyclic_quad_opposite_angles"
TANGENT = "tangent_chord_angle_chase"
COINTERIOR = "parallelogram_cointerior"
SEMICIRCLE = "semicircle_perp_chord"


@pytest.fixture
def token(monkeypatch):
    monkeypatch.setenv("PIT_API_TOKENS", "sam:s3cret")
    return {"Authorization": "Bearer s3cret"}


def _post(token, problem_id, seed, answers, **extra):
    body = {"problem_id": problem_id, "seed": seed, "answers": answers, **extra}
    return client.post("/api/grade", json=body, headers=token)


def _given_angle(text: str) -> int:
    """The one angle size the card prints, read off its LaTeX: ``\\hat{D} =
    76^\\circ`` or ``U\\hat{R}S = 30^\\circ`` (the letters vary by seed)."""
    (size,) = re.findall(r"\\hat\{[A-Z]\}(?:_\d)?[A-Z]? = (\d+)\^\\circ", text)
    return int(size)


# ── the right answer, from the card ───────────────────────────────────────────


@pytest.mark.parametrize("seed", SEEDS)
def test_opposite_angles_answered_from_the_card_earns_every_mark(token, seed):
    v = variant(OPPOSITE, seed)
    a = _given_angle(v.instruction)
    answers = [
        {"value": f"{180 - a}°", "reason_id": "opp_angles_cyclic_quad"},
        {"value": str(a), "reason": "ext ∠ of cyclic quad"},
    ]
    body = _post(token, OPPOSITE, seed, answers).json()
    assert (body["marks_awarded"], body["marks_possible"]) == (4, 4)
    assert all(s["mistake_type"] == "correct" for s in body["steps"])


@pytest.mark.parametrize("seed", SEEDS)
def test_tangent_chord_answered_from_the_card_earns_every_mark(token, seed):
    v = variant(TANGENT, seed)
    x = _given_angle(v.instruction)
    answers = [
        {"value": x, "reason_id": "tan_chord"},
        {"value": f"y = {2 * x}", "reason_id": "centre_double_circumference"},
    ]
    body = _post(token, TANGENT, seed, answers).json()
    assert body["marks_awarded"] == body["marks_possible"] == 4


@pytest.mark.parametrize("seed", SEEDS)
def test_a_flat_reason_problem_is_one_step(token, seed):
    v = variant(COINTERIOR, seed)
    d = _given_angle(v.display_math)
    (slot,) = answer_format(COINTERIOR)
    assert slot["suffix"] is None
    ids = [r["id"] for r in slot["reasons"]]
    # whichever menu entry is the co-interior theorem, by its own wording
    (cointerior,) = [r["id"] for r in slot["reasons"] if "co-int" in r["text"]]
    assert cointerior in ids
    body = _post(
        token, COINTERIOR, seed, [{"value": 180 - d, "reason_id": cointerior}]
    ).json()
    assert body["marks_awarded"] == body["marks_possible"] == 2


def test_an_answer_in_terms_of_a_variable_is_read(token):
    # semicircle_perp_chord answers in terms of the printed y (or x): 90° − y
    v = variant(SEMICIRCLE, 1)
    letter = re.search(r"\\hat\{B\}_1 = ([a-z])", v.instruction)[1]
    answers = [
        {"value": f"90° - {letter}", "reason_id": "angle_in_semicircle"},
        {"value": letter, "reason_id": "same_segment"},
        {"value": f"90 - 2{letter}"},
    ]
    body = _post(token, SEMICIRCLE, 1, answers, reveal=True).json()
    first = body["steps"][0]
    assert first["value_ok"], body
    assert first["expected_value"] == f"90 - {letter}"


# ── value and reason, apart ───────────────────────────────────────────────────


def test_the_right_value_with_the_wrong_theorem_keeps_only_the_value_mark(token):
    v = variant(OPPOSITE, 1)
    a = _given_angle(v.instruction)
    answers = [
        {"value": 180 - a, "reason_id": "ext_angle_cyclic_quad"},  # wrong theorem
        {"value": a + 1, "reason_id": "ext_angle_cyclic_quad"},  # wrong value
    ]
    first, second = _post(token, OPPOSITE, 1, answers).json()["steps"]
    assert first["mistake_type"] == "semantic_error"
    assert (first["value_ok"], first["reason_ok"], first["marks_awarded"]) == (
        True,
        False,
        1,
    )
    assert second["mistake_type"] == "computation_error"
    assert (second["value_ok"], second["reason_ok"], second["marks_awarded"]) == (
        False,
        True,
        1,
    )


def test_a_wording_inside_a_longer_reason_is_marked_right(token):
    # the wording "opposite angles of a cyclic quad" occurs whole inside the gloss
    v = variant(OPPOSITE, 1)
    a = _given_angle(v.instruction)
    answers = [
        {"value": 180 - a, "reason": "the opposite angles of a cyclic quad add to 180"},
        {"value": a, "reason_id": "ext_angle_cyclic_quad"},
    ]
    first = _post(token, OPPOSITE, 1, answers).json()["steps"][0]
    assert (first["value_ok"], first["reason_ok"]) == (True, True)
    assert first["reasons_named"] == ["opp_angles_cyclic_quad"]


def test_a_correct_reason_in_other_words_is_marked_wrong(token):
    # the grader's known false negative: wordings are a closed list, not NLP
    v = variant(OPPOSITE, 1)
    a = _given_angle(v.instruction)
    answers = [
        {"value": 180 - a, "reason": "the angles across from each other add to 180"},
        {"value": a, "reason_id": "ext_angle_cyclic_quad"},
    ]
    first = _post(token, OPPOSITE, 1, answers).json()["steps"][0]
    assert (first["value_ok"], first["reason_ok"]) == (True, False)
    assert (first["reason_named"], first["reasons_named"]) == (None, [])


def test_naming_a_second_theorem_loses_the_reason_mark(token):
    # listing theorems must not pay: the right one plus a wrong one earns nothing
    v = variant(OPPOSITE, 1)
    a = _given_angle(v.instruction)
    both = "opp angles of cyclic quad; ext angle of cyclic quad"
    answers = [
        {"value": 180 - a, "reason": both},
        {"value": a, "reason_id": "ext_angle_cyclic_quad"},
    ]
    first = _post(token, OPPOSITE, 1, answers).json()["steps"][0]
    assert (first["value_ok"], first["reason_ok"]) == (True, False)
    assert first["reason_named"] is None
    assert len(first["reasons_named"]) == 2


def test_a_pick_off_the_menu_is_a_wrong_reason_not_a_bad_request(token):
    answers = [
        {"value": 1, "reason_id": "no_such_theorem"},
        {"value": 1, "reason_id": "ext_angle_cyclic_quad"},
    ]
    r = _post(token, OPPOSITE, 1, answers)
    assert r.status_code == 200
    assert r.json()["steps"][0]["reason_ok"] is False


@pytest.mark.parametrize("problem_id", ["cyclic_quad_opposite_angles", TANGENT])
def test_every_menu_holds_the_right_reason_among_others(problem_id):
    for slot in answer_format(problem_id):
        ids = [r["id"] for r in slot["reasons"]]
        assert len(ids) > 2 and len(set(ids)) == len(ids)


def test_the_reason_problems_are_the_geometry_families():
    found = set(reason_problems())
    assert {OPPOSITE, TANGENT, COINTERIOR, SEMICIRCLE} <= found
    for problem_id in found:
        assert any(s["kind"] == "value_and_reason" for s in answer_format(problem_id))


# ── reading what was typed ────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "typed, want",
    [
        ("121", "121"),
        ("121°", "121"),
        ("x = 121^\\circ", "121"),
        ("2,5", "5/2"),
        ("9/7", "9/7"),
        ("90 − 2y", "90 - 2*y"),
        ("√60", "2*sqrt(15)"),
        ("2√3", "2*sqrt(3)"),
        ("099°", "99"),
        ("007", "7"),
        ("0.05", "1/20"),
        ("100", "100"),
        ("2,05", "41/20"),
        ("2^x", "2**x"),
        ("3 × 2^(x-1) - 4", "3*2**(x - 1) - 4"),
        ("(1/2)^(-x)", "(1/2)**(-x)"),
        ("log_2(x)", "log(x)/log(2)"),
        ("log_2 8x", "(log(x) + 3*log(2))/log(2)"),
        ("log_(1/3)(x-1)", "-log(x - 1)/log(3)"),
        ("log _((1)/(3))(x-1)", "-log(x - 1)/log(3)"),  # as the maths editor writes
        ("2log_0,5(x)", "-2*log(x)/log(2)"),
        ("log 5", "log(5)/log(10)"),
    ],
)
def test_a_value_is_read_as_typed(typed, want):
    assert str(read_value(typed)) == want


@pytest.mark.parametrize(
    "typed, want",
    [
        ("1e-5", sympy.Rational(1, 100000)),
        ("2.5e3", sympy.Integer(2500)),
        ("1E+4", sympy.Integer(10000)),
        ("-3.2e-2", sympy.Rational(-4, 125)),
        ("2,5e3", sympy.Integer(2500)),  # a decimal comma, as elsewhere
        ("1e-5 + x", sympy.Rational(1, 100000) + sympy.Symbol("x")),
        (0.00001, sympy.Rational(1, 100000)),  # JSON; its repr is "1e-05"
        (1e16, sympy.Integer(10**16)),  # repr "1e+16"
        (1.5e-7, sympy.Rational(3, 20000000)),
    ],
)
def test_e_notation_is_a_number_exactly(typed, want):
    # numbers only: the value is checked against what the notation means
    got = read_value(typed)
    assert got == want
    assert got.is_Rational == want.is_Rational  # exact, never a Float


E = sympy.Symbol("e")


@pytest.mark.parametrize(
    "typed, want",
    [
        ("e", E),
        ("2e", 2 * E),
        ("e-5", E - 5),
        ("2 e-5", 2 * E - 5),  # a space: juxtaposition, as before
        ("3e + 1", 3 * E + 1),
        ("e**2", E**2),
    ],
)
def test_a_bare_e_is_still_the_letter(typed, want):
    assert read_value(typed) == want


@pytest.mark.parametrize(
    "typed",
    [
        "__import__('os').system('true')",
        "().__class__",
        "lambda: 1",
        "(lambda: 1)()",
        "abc",
        "__builtins__",
        "x.real",  # attribute access
        "sqrt.__globals__",
        "abs(3)",  # a call outside the list
        "sqrt(4, 2)",
        "sqrt(x=4)",
        "[1, 2]",
        "{1: 2}",
        "f'{1}'",
        "x if 1 else 2",
        "x**x",  # a letter in a power needs a number under it
        "2**(1/x)",
        "log_1(x)",
        "log_2(0)",
        "log x^2",  # of x, or of x^2?
        "log[2](8)",
        "",
    ],
)
def test_text_outside_the_grammar_is_unreadable_and_never_run(typed):
    with pytest.raises(UnreadableValueError):
        read_value(typed)


@pytest.mark.parametrize(
    "typed, limit",
    [
        ("1" * 300, "length"),
        ("9" * 61, "digits"),
        ("1." + "5" * 60, "digits"),
        ("1e61", "digits"),
        ("1e-999999999", "digits"),  # refused before 10**-999999999 is built
        ("-" * 25 + "1", "depth"),
        ("sqrt(" * 21 + "2" + ")" * 21, "depth"),
        ("2**3**4", "exponent"),
        ("(2**3)**4", "exponent"),
        ("x**13", "exponent"),
        ("x**(1/13)", "exponent"),
        ("2**200", "exponent"),  # 61 digits
        ("(1/3)**999999999999", "exponent"),
        ("9**(1/13)", "exponent"),
        ("sqrt(2)**13", "exponent"),
        ("(a+b+c+d+e+f+g+h+i+j)**10", "terms"),  # 25 characters, minutes of simplify
        ("(a+b+c+d)**10", "terms"),
        ("(a+b+c)**10*(d+e)**10", "terms"),
        ("1/(a+b+c+d+e+f+g)**10", "terms"),
        ("2**(13x)", "exponent"),
        ("2**(2**x)", "exponent"),
        ("2^a+2^b+2^c+2^d", "functions"),
        ("log(log(x))", "functions"),
        ("2^x+(a+b+c)**10", "function_terms"),
    ],
)
def test_a_value_past_a_limit_is_refused_by_name_before_any_work(typed, limit):
    with pytest.raises(ValueOverLimitError) as caught:
        read_value(typed)
    assert caught.value.limit == limit


@pytest.mark.parametrize(
    "typed",
    [
        "9" * 60,
        "1e59",
        "-" * 19 + "1",
        "x**12",
        "2**199",  # a number's power, by its size: 60 digits
        "81(1/3)**28",
        "(-1/5)**-27",
        "x**(9/7)",
        "(a+b+c)**10",
        "(2x - 3)**3",
    ],
)
def test_a_value_at_a_limit_is_read(typed):
    read_value(typed)


def test_an_answer_past_a_limit_is_a_422_naming_it(token):
    answers = [
        {"value": "(a+b+c+d+e+f+g+h+i+j)**10", "reason_id": "opp_angles_cyclic_quad"},
        {"value": "1", "reason_id": "ext_angle_cyclic_quad"},
    ]
    reply = _post(token, OPPOSITE, 1, answers)
    assert reply.status_code == 422
    assert "answer 0" in reply.json()["detail"]
    assert "'terms' limit" in reply.json()["detail"]


def _kinds(problem_id: str) -> set[str]:
    return {s.get("kind", "symbolic_equality") for s in _steps(problem_id)}


TYPED = sorted(p for p in PROBLEMS if not _kinds(p) & set(UNTYPED_KINDS))
UNTYPED = sorted(p for p in PROBLEMS if _kinds(p) & set(UNTYPED_KINDS))


@pytest.mark.parametrize("problem_id", TYPED)
def test_every_expected_answer_typed_back_is_within_the_limits(problem_id):
    """The limits refuse no answer the library asks for: each step's expected value,
    written as ``reveal`` writes it, reads without passing one (it may be
    unreadable, as a set or an interval is; that is the grammar, not a limit). A
    type answered by taps or ticks is refused whole, below."""
    specs = _steps(problem_id)
    for slot, spec in zip(answer_format(problem_id), specs):
        for seed in SEEDS:
            expected = _engine().instantiate(problem_id, seed=seed).verifier.canonicals
            text = expected_text(slot, spec, expected[slot["index"]])
            try:
                read_value(text)
            except UnreadableValueError:
                pass


def test_an_unreadable_value_scores_nothing_and_says_so(token):
    answers = [
        {"value": "about a hundred", "reason_id": "opp_angles_cyclic_quad"},
        {"value": "__import__('os')", "reason_id": "ext_angle_cyclic_quad"},
    ]
    body = _post(token, OPPOSITE, 1, answers).json()
    for step in body["steps"]:
        assert (step["value_read"], step["value_ok"], step["reason_ok"]) == (
            False,
            False,
            True,
        )


# ── the request ───────────────────────────────────────────────────────────────


def test_grading_wants_a_token(token):
    body = {"problem_id": OPPOSITE, "seed": 1, "answers": []}
    assert client.post("/api/grade", json=body).status_code == 401
    assert client.get(f"/api/answer_format/{OPPOSITE}").status_code == 401


def test_the_answer_format_route_matches_the_module(token):
    body = client.get(f"/api/answer_format/{OPPOSITE}", headers=token).json()
    assert body["steps"] == answer_format(OPPOSITE)
    assert [s["suffix"] for s in body["steps"]] == ["1", "2"]


@pytest.mark.parametrize(
    "answers, problem",
    [
        ([{"value": 1, "reason_id": "x"}], "one answer per step"),
        (
            [{"value": 1}, {"value": 1, "reason_id": "x"}],
            "one of 'reason' or 'reason_id'",
        ),
        (
            [
                {"value": 1, "reason": "a", "reason_id": "b"},
                {"value": 1, "reason": "a"},
            ],
            "one of 'reason' or 'reason_id'",
        ),
        ([{"value": [1], "reason": "a"}, {"value": 1, "reason": "a"}], "'value'"),
        ([{"value": 1, "reason": "a", "why": 1}, {"value": 1, "reason": "a"}], "why"),
    ],
)
def test_a_malformed_answer_is_refused_with_the_reason(token, answers, problem):
    r = _post(token, OPPOSITE, 1, answers)
    assert r.status_code == 422
    assert problem in r.json()["detail"]


def test_a_value_only_step_takes_no_reason(token):
    slots = answer_format("parallel_lines_ratio_area")
    answers = [{"value": 1, "reason": "a"} for _ in slots]
    r = _post(token, "parallel_lines_ratio_area", 1, answers)
    assert r.status_code == 422 and "value only" in r.json()["detail"]


def test_unknown_problem_and_bad_seed(token):
    assert _post(token, "no_such_problem", 1, []).status_code == 404
    assert client.get("/api/answer_format/nope", headers=token).status_code == 404
    answers = [{"value": 1, "reason": "a"}] * 2
    assert _post(token, OPPOSITE, 0, answers).status_code == 422


def test_the_expected_answers_are_withheld_unless_asked_for(token):
    answers = [{"value": 1, "reason": "a"}] * 2
    plain = _post(token, OPPOSITE, 1, answers).json()["steps"][0]
    shown = _post(token, OPPOSITE, 1, answers, reveal=True).json()["steps"][0]
    assert "expected_value" not in plain and "expected_reason_id" not in plain
    assert shown["expected_reason_id"] == "opp_angles_cyclic_quad"


def test_a_missed_reason_says_whether_it_named_another_theorem(token):
    # a wrong theorem and an unrecognised wording are different misses: only the
    # second can be the right theorem in other words
    answers = [
        {"value": 1, "reason": "ext ∠ of cyclic quad"},  # another theorem's wording
        {"value": 1, "reason": "because the quad is cyclic"},  # no theorem's
    ]
    first, second = _post(token, OPPOSITE, 1, answers).json()["steps"]
    assert first["reason_ok"] is False
    assert first["reason_named"] == "ext_angle_cyclic_quad"
    assert second["reason_ok"] is False
    assert second["reason_named"] is None


def test_a_right_reason_names_its_own_theorem(token):
    answers = [
        {"value": 1, "reason_id": "opp_angles_cyclic_quad"},
        {"value": 1, "reason": "EXT ∠  of cyclic quad"},
    ]
    first, second = _post(token, OPPOSITE, 1, answers).json()["steps"]
    assert first["reason_named"] == "opp_angles_cyclic_quad"
    assert (second["reason_ok"], second["reason_named"]) == (
        True,
        "ext_angle_cyclic_quad",
    )


def test_some_types_are_answered_otherwise_than_by_typing():
    # the taps, ticked-points and self-marked families; if this empties, the
    # refusal below tests nothing
    assert {k for p in UNTYPED for k in _kinds(p)} & set(UNTYPED_KINDS) == set(
        UNTYPED_KINDS
    )


@pytest.mark.parametrize("problem_id", UNTYPED)
def test_a_type_answered_by_taps_or_ticks_is_refused_by_name(token, problem_id):
    """``/grade`` takes typed values; a type with a step answered by taps, ticked
    points or a self-mark is a 422 naming the step's kind, before anything is read
    (no repr of a blank or a points spec passed through as a value)."""
    slots = answer_format(problem_id)
    answers = [{"value": "1"} for _ in slots]
    reply = _post(token, problem_id, 1, answers)
    assert reply.status_code == 422, reply.text
    detail = reply.json()["detail"]
    (kind,) = {s["kind"] for s in slots if s["kind"] in UNTYPED_KINDS} or {None}
    assert f"kind {kind!r}" in detail
    assert "/grade takes typed values only" in detail


@pytest.mark.parametrize("problem_id", UNTYPED)
def test_answer_format_names_the_untyped_kind(token, problem_id):
    reply = client.get(f"/api/answer_format/{problem_id}", headers=token)
    assert reply.status_code == 200
    kinds = {s["kind"] for s in reply.json()["steps"]}
    assert kinds & set(UNTYPED_KINDS)
