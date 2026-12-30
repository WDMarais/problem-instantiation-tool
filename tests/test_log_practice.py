"""
The definition of a logarithm: ``log_exp_convert`` and ``log_find_unknown``.

The generators' answers are never trusted: each equation is read back off the printed
card and tried with numbers. Marks are round-tripped through the verifier and through
typed text, the models are replayed, and the F1 predicates are exercised both ways.
Numbers only.
"""

import functools
import random
import re
import types
from fractions import Fraction

import pytest
import sympy

from content.model_catalogue import MODELS
from content.problems import log_find_unknown
from content.scope.log_exp_convert import log_exp_convert_in_scope
from content.scope.log_find_unknown import log_find_unknown_in_scope
from content.steps import exponents, logs, prime_powers
from problem_instantiation_tool.model import replay, same
from worksheets.generate import PROBLEMS
from worksheets.grading import grade
from worksheets.pads import asked_letter
from worksheets.variants import _engine

_SEEDS = range(1, 301)
_IDS = ("log_exp_convert", "log_find_unknown")
R = sympy.Rational


@functools.cache
def _draws(pid):
    insts = [(seed, _engine().instantiate(pid, seed=seed)) for seed in _SEEDS]
    return [(s, inst, PROBLEMS[pid].template(inst.params)) for s, inst in insts]


_N = r"(?:-?\d+|(?:- )?\\frac\{\d+\}\{\d+\}|[a-z])"
_LOG = re.compile(rf"\\log(?:_\{{({_N})\}})? ({_N}) = ({_N})")
_POWER = re.compile(rf"([a-z]) = (?:\\left\()?({_N})(?:\\right\))?\^\{{([a-z])\}}")


def _read(tex):
    """A printed number as a fraction, or a letter as itself."""
    if tex is None:
        return Fraction(10)  # "log" alone
    if m := re.fullmatch(r"(-?) ?\\frac\{(\d+)\}\{(\d+)\}", tex):
        return Fraction(int(m[1] + m[2]), int(m[3]))
    return tex if tex.isalpha() else Fraction(int(tex))


def test_the_answer_makes_the_printed_log_true():
    for seed, inst, card in _draws("log_find_unknown"):
        base, of, value = map(_read, _LOG.fullmatch(card.display_math).groups())
        x = Fraction(str(inst.params["x"]))
        assert [base, of, value].count("x") == 1, seed
        base, of, value = (x if v == "x" else v for v in (base, of, value))
        assert base > 0 and base != 1 and of > 0, seed
        # base^(p/q) = of, as base^p = of^q
        assert base**value.numerator == of**value.denominator, seed


def test_a_third_have_a_fraction_for_the_log_whichever_is_unknown():
    rng = random.Random(1)
    ps = [log_find_unknown._gen(rng) for _ in range(6000)]
    for unknown in ("value", "argument", "base"):
        name = "x" if unknown == "value" else "value"
        cs = [R(p[name]) for p in ps if p["unknown"] == unknown]
        assert 0.30 < sum(c.q > 1 for c in cs) / len(cs) < 0.37, unknown
        assert {R(1, 2), R(-1, 2), R(2, 3), R(3, 2)} < set(cs), unknown


@pytest.mark.parametrize(
    "unknown, base, c, shown, memo",
    [
        # the same method, with less to do each time
        ("value", R(1, 9), R(-3, 2), r"\log_{\frac{1}{9}} 27 = x",
         ["3^{-2x} = 3^{3}", "-2x = 3"]),
        ("value", R(1, 2), -3, r"\log_{\frac{1}{2}} 8 = x",
         ["2^{-x} = 2^{3}", "-x = 3"]),
        ("value", 9, 2, r"\log_{9} 81 = x", ["9^{x} = 9^{2}"]),
        ("argument", 9, R(1, 2), r"\log_{9} x = \frac{1}{2}",
         [r"x = \left(3^{2}\right)^{\frac{1}{2}} = 3^{1}"]),
        ("argument", 2, 5, r"\log_{2} x = 5", []),
        ("base", 4, R(3, 2), r"\log_{x} 8 = \frac{3}{2}",
         [r"x = 8^{\frac{2}{3}}",
          r"x = \left(2^{3}\right)^{\frac{2}{3}} = 2^{2}"]),
        ("base", 9, R(1, 2), r"\log_{x} 3 = \frac{1}{2}", [r"x = 3^{2}"]),
        ("base", 5, 2, r"\log_{x} 25 = 2",
         ["x^{2} = 5^{2}", r"x = \pm 5, \text{ but a base is positive}"]),
    ],
)  # fmt: skip
def test_the_memo_between_the_exponential_form_and_x(unknown, base, c, shown, memo):
    card = PROBLEMS["log_find_unknown"].template(
        log_find_unknown.drawn(unknown, base, c)
    )
    assert card.display_math == shown
    lines = [str(s).split(r" \quad")[0] for s in card.worked_steps]
    assert lines[1:-1] == memo


def test_every_line_of_the_memo_is_true_of_the_answer():
    side = re.compile(r"\\left\((.*?)\\right\)")

    def number(tex, x):
        tex = side.sub(r"(\1)", tex)
        tex = re.sub(r"(- )?\\frac\{(\d+)\}\{(\d+)\}", r"(\1R(\2,\3))", tex)
        tex = tex.replace("^{", "**(").replace("}", ")")
        tex = re.sub(r"(\d)x", r"\1*x", tex)
        return eval(re.sub(r"(?<![\w,])(\d+)\*\*", r"R(\1)**", tex), {"R": R, "x": x})

    for seed, inst, card in _draws("log_find_unknown"):
        x = R(inst.params["x"])
        for line in map(str, card.worked_steps):
            if line.startswith(r"\text") or r"x = \pm" in line:
                continue
            sides = [number(s, x) for s in line.split(r" \quad")[0].split(" = ")]
            assert len(set(sides)) == 1, (seed, line, sides)


def test_what_is_left_after_the_log_is_named_as_exponent_moves():
    fam = MODELS["log_find_unknown"]
    for name, p in log_find_unknown.SCENARIOS.items():
        ops = [m.op for m in fam.model(p).asks[0].moves]
        assert ops[0] == "exponential_form", name
        rest = set(ops[1:])
        assert rest == {"base_of"} or rest < set(exponents.OPS), name


def test_the_rewritten_equation_says_the_same_as_the_printed_one():
    for seed, inst, card in _draws("log_exp_convert"):
        wanted = asked_letter(card.instruction)
        answer = inst.params["answer"]
        (letter,) = answer.free_symbols
        if "log" in card.display_math:
            given, log = card.display_math.split(" = ")
            base, of, _ = _LOG.fullmatch(f"{log} = {given}").groups()
            assert "logarithmic" not in card.instruction and of == wanted, seed
            back = lambda k: sympy.log(k) / sympy.log(R(str(_read(base))))  # noqa: E731
        else:
            given, base, power = _POWER.fullmatch(card.display_math).groups()
            assert "logarithmic" in card.instruction and power == wanted, seed
            back = lambda c: R(str(_read(base))) ** c  # noqa: E731
        assert str(letter) == given != wanted, seed
        for t in (R(2), R(7, 3)):
            assert abs((back(answer.subs(letter, t)) - t).evalf(30)) < 1e-20, seed


def test_draws_exercise_variety():
    ps = [inst.params for _, inst, _ in _draws("log_find_unknown")]
    kinds = [p["unknown"] for p in ps]
    assert all(kinds.count(k) > 60 for k in ("value", "argument", "base"))
    answers = [p["x"] for p in ps if p["unknown"] == "value"]
    assert {0, 1} < set(answers) and min(answers) < 0
    assert any(R(x).q > 1 for x in answers)
    assert any(R(p["x"]).q > 1 for p in ps if p["unknown"] == "base")
    qs = [inst.params for _, inst, _ in _draws("log_exp_convert")]
    assert 100 < [q["shown"] for q in qs].count("log") < 200
    assert len({q["base"] for q in qs}) == 13 and len({q["given"] for q in qs}) == 4


@pytest.mark.parametrize("pid", _IDS)
def test_the_model_replays_and_answers_what_is_graded(pid):
    fam, (step,) = MODELS[pid], PROBLEMS[pid].problem.verifier_spec
    for seed, inst, _ in _draws(pid):
        m = fam.model(inst.params)
        got = replay(m, fam.ops)
        assert all(same(got[k], v) for k, v in m.results().items()), seed
        (ask,) = m.asks
        assert list(ask.answers) == [step["param_key"]]
        assert same(ask.result(ask.answers[0]), inst.params[ask.answers[0]]), seed


def _earns(pid, seed, text) -> int:
    return grade(pid, seed, [{"value": text}])["marks_awarded"]


def _as_typed(q) -> str:
    return f"({q})" if "/" in str(q) else str(q)


def test_the_answer_as_a_student_types_it_is_right_and_the_slips_are_not():
    for seed, inst, _ in _draws("log_exp_convert")[:30]:
        p = inst.params
        b, y, x = _as_typed(p["base"]), p["given"], p["wanted"]
        log, power = f"log_{b}({y})", f"{b}^{y}"
        right, form = (log, power) if p["shown"] == "power" else (power, log)
        assert _earns("log_exp_convert", seed, right) == 1, (seed, right)
        assert _earns("log_exp_convert", seed, f"{x} = {right}") == 1, seed
        # the other form, the base and the letter swapped, the letter on the wrong side
        for slip in (form, f"{y}^{b}", y, f"log_{b}({x})", f"{b}^{x}", f"{b}{y}"):
            assert _earns("log_exp_convert", seed, slip) == 0, (seed, slip)


def test_base_ten_may_be_left_out():
    seed = next(
        s
        for s, i, _ in _draws("log_exp_convert")
        if i.params["base"] == 10 and i.params["shown"] == "power"
    )
    letter = _engine().instantiate("log_exp_convert", seed=seed).params["given"]
    assert _earns("log_exp_convert", seed, f"log({letter})") == 1


def test_x_typed_back_is_right_and_near_it_is_not():
    for seed, inst, _ in _draws("log_find_unknown")[:30]:
        x = R(inst.params["x"])
        assert _earns("log_find_unknown", seed, str(x)) == 1, seed
        for slip in {-x, x + 1, x * 2, 1 / x if x else 1} - {x}:
            assert _earns("log_find_unknown", seed, str(slip)) == 0, (seed, slip)


def test_the_memo_shows_the_exponential_form_and_drops_a_negative_base():
    for seed, inst, card in _draws("log_find_unknown"):
        p, memo = inst.params, [str(s) for s in card.worked_steps]
        assert sum(getattr(s, "hand", 0) for s in card.worked_steps) == 1, seed
        assert sum(getattr(s, "engine", 0) for s in card.worked_steps) == 1, seed
        assert memo[-1] == f"x = {sympy.latex(p['x'])}", seed
        even = p["unknown"] == "base" and R(p["value"]).p % 2 == 0
        assert any(r"\pm" in line for line in memo) == even, seed
        assert any("base 10" in line for line in memo) == (p.get("base") == 10), seed


# ── the steps ─────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "call, error",
    [
        (lambda: logs.exponential_form(1, 2, 1), logs.NotABaseError),
        (lambda: logs.exponential_form(-2, 2, 4), logs.NotABaseError),
        (lambda: exponents.common_base(9, 6), exponents.NoCommonBaseError),
        (lambda: exponents.common_base(R(2, 3), 2), prime_powers.NotAPowerError),
        (lambda: exponents.as_power(1), prime_powers.NotAPowerError),
        (lambda: logs.base_of(1, 0), logs.NoOneBaseError),
        (lambda: logs.base_of(1, 3), logs.NoOneBaseError),
        (lambda: logs.base_of(-8, 3), logs.NoOneBaseError),
        (lambda: logs.base_of(10, 2), logs.NoExactBaseError),
    ],
)
def test_a_step_with_no_answer_says_so(call, error):
    with pytest.raises(error):
        call()


# ── F1 predicates (independent, both directions) ──────────────────────────────


@pytest.mark.parametrize("pid", _IDS)
def test_every_draw_is_in_scope(pid):
    pred = {
        "log_exp_convert": log_exp_convert_in_scope,
        "log_find_unknown": log_find_unknown_in_scope,
    }[pid]
    for seed, inst, _ in _draws(pid):
        assert pred(inst) == [], seed


@pytest.mark.parametrize(
    "changes, reason",
    [
        ({"base": 1}, "no log to the base"),
        ({"base": R(-1, 2)}, "no log to the base"),
        ({"wanted": "y"}, "the same letter twice"),
        ({"given": "e"}, "also a number"),
        ({"shown": "root"}, "neither form"),
    ],
)
def test_the_convert_predicate_rejects(changes, reason):
    p = {"shown": "log", "base": 3, "given": "y", "wanted": "x"} | changes
    got = log_exp_convert_in_scope(types.SimpleNamespace(params=p))
    assert any(reason in r for r in got), got


@pytest.mark.parametrize(
    "p, reason",
    [
        ({"unknown": "value", "base": 1, "of": 1}, "no log to the base"),
        ({"unknown": "value", "base": 3, "of": -9}, "no log of"),
        ({"unknown": "value", "base": 9, "of": 6}, "not powers of one number"),
        ({"unknown": "argument", "base": 5, "value": R(1, 2)}, "no exact root"),
        ({"unknown": "argument", "base": 9, "value": R(1, 3)}, "no exact root"),
        ({"unknown": "base", "of": 4, "value": R(3, 2)}, "no exact root"),
        ({"unknown": "argument", "base": 9, "value": 4}, "is past"),
        ({"unknown": "base", "of": 1, "value": 0}, "any base will do"),
        ({"unknown": "base", "of": 5, "value": 0}, "no base has"),
        ({"unknown": "base", "of": 1, "value": 2}, "would be 1"),
        ({"unknown": "base", "of": 10, "value": 2}, "no exact root"),
    ],
)
def test_the_unknown_predicate_rejects(p, reason):
    got = log_find_unknown_in_scope(types.SimpleNamespace(params=p))
    assert any(reason in r for r in got), got
