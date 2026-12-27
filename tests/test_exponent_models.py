"""
The step models of the exponent families (run 8, stream E). Numbers only.

Each model's results are worked out again here from what the card prints, parsed
back off its display maths, by means the ops don't use: powers multiplied out at
whole-number values of the letter, and roots found by trying them. The ops are also
replayed, the answers compared with what the verifier grades, and one slip carried
through each method.
"""

from __future__ import annotations

import functools
import re

import sympy

from content.model_catalogue import MODELS
from problem_instantiation_tool.model import check, replay, same
from worksheets.generate import PROBLEMS
from worksheets.grading import read_value
from worksheets.variants import _engine

_SEEDS = range(1, 201)


@functools.cache
def _drawn(pid: str) -> list[tuple]:
    """(seed, instance, model, printed maths) per seed."""
    out = []
    for seed in _SEEDS:
        inst = _engine().instantiate(pid, seed=seed)
        card = PROBLEMS[pid].template(inst.params)
        out.append((seed, inst, MODELS[pid].model(inst.params), card.display_math))
    return out


def _plain(v):
    """``v`` with its letters free of assumptions (a drawn x may be positive)."""
    v = sympy.sympify(v)
    return v.xreplace({s: sympy.Symbol(s.name) for s in v.free_symbols})


def _holds_together(pid: str) -> None:
    """The ops replay to the model's results, which are the values the generator
    stored where it stored one, and the answers are what the verifier grades."""
    for seed, inst, m, _ in _drawn(pid):
        got = replay(m, MODELS[pid].ops)
        assert got.keys() == m.results().keys()
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)
        answers = list(m.answers().items())
        assert len(answers) == len(inst.verifier.canonicals), seed
        for (name, value), canonical in zip(answers, inst.verifier.canonicals):
            stored = inst.params[name]
            if isinstance(value, frozenset):
                assert value == stored == frozenset(canonical), (seed, name)
            else:
                assert _plain(value) == _plain(stored) == _plain(canonical), seed


def _statuses(pid: str, model, typed: dict) -> dict[str, str]:
    return {v.name: v.status for v in check(model, MODELS[pid].ops, typed)}


# ── exponential_common_base: a^(x+k) + a^x = N ────────────────────────────────


def test_common_base_steps_match_the_printed_equation():
    pid = "exponential_common_base"
    _holds_together(pid)
    for seed, _, m, printed in _drawn(pid):
        got = re.fullmatch(r"(\d)\^\{x \+ (\d)\} \+ (\d)\^\{x\} = (\d+)", printed)
        a, k, b, total = map(int, got.groups())
        assert a == b, seed
        (x,) = [x for x in range(20) if a ** (x + k) + a**x == total]
        r = m.results()
        assert (r["power"], r["n"], r["x_answer"]) == (a**x, x, x), seed
        assert r["coeff"] * a**x == total, seed
        assert m.givens == {"base": a, "k": k, "total": total}, seed


def test_common_base_a_bracket_slip_is_followed_through():
    # 2^(x+2) + 2^x = N with the bracket read as 2² instead of 2² + 1: N/4
    pid = "exponential_common_base"
    m = next(m for *_, m, _ in _drawn(pid) if m.givens["k"] == 2)
    c, total = m.results()["coeff"], m.givens["total"]
    typed = {"coeff": c - 1, "power": sympy.Rational(total, c - 1)}
    got = _statuses(pid, m, typed)
    assert (got["coeff"], got["power"]) == ("wrong", "follow_through")


# ── a quadratic in k^x: exponential_equation, _lead, _split ──────────────────────────


def _signed(text: str | None, bare: int = 1) -> int:
    """ "- 3", "+ 12", "-" or None (no such term) as a whole number."""
    if text is None:
        return 0
    text = text.replace(" ", "").replace("\\cdot", "")
    return bare * int(text + "1") if text in ("", "+", "-") else int(text)


def _quadratic_steps_hold(seed, m, k: int, a: int, middle, c: int) -> None:
    """``middle(x)`` is the printed middle term's value at x. The steps against the
    equation itself: its value at x is the quadratic's at u = k^x, its solutions are
    found by trying whole x, and each root of the quadratic is one of theirs or not
    positive."""
    r = m.results()
    u = sympy.Symbol("u")
    for x in range(4):
        printed = a * k ** (2 * x) + middle(x) + c
        assert r["in_u"].subs(u, k**x) == printed, seed
    tried = {
        x for x in range(-6, 9) if a * sympy.Integer(k) ** (2 * x) + middle(x) + c == 0
    }
    assert r["x_roots"] == tried and tried, seed
    assert r["valid_u"] == {sympy.Integer(k) ** x for x in tried}, seed
    rejected = r["candidate_u"] - r["valid_u"]
    assert all(v <= 0 and r["in_u"].subs(u, v) == 0 for v in rejected), seed
    # two roots in all: the draws have no repeated one
    assert len(r["candidate_u"]) == 2, seed


def test_quadratic_in_a_power_steps_match_the_printed_equation():
    pid = "exponential_equation"
    _holds_together(pid)
    for seed, _, m, printed in _drawn(pid):
        got = re.fullmatch(
            r"(\d)\^\{2x\}(?: ([+-] (?:\d+ \\cdot )?)\d\^\{x\})?(?: ([+-] \d+))? = 0",
            printed,
        )
        assert got, printed
        k, b, c = int(got[1]), _signed(got[2]), _signed(got[3])
        assert m.givens == {"base": k, "b_coef": b, "c_coef": c}, seed
        _quadratic_steps_hold(seed, m, k, 1, lambda x: b * sympy.Integer(k) ** x, c)


def test_lead_steps_match_the_printed_equation():
    pid = "exponential_equation_lead"
    _holds_together(pid)
    for seed, _, m, printed in _drawn(pid):
        got = re.fullmatch(
            r"(\d+) \\cdot (\d)\^\{2x\}(?: ([+-] (?:\d+ \\cdot )?)\d\^\{x\})?"
            r"(?: ([+-] \d+))? = 0",
            printed,
        )
        assert got, printed
        a, k, b, c = int(got[1]), int(got[2]), _signed(got[3]), _signed(got[4])
        assert m.givens == {"base": k, "a_coef": a, "b_coef": b, "c_coef": c}, seed
        _quadratic_steps_hold(seed, m, k, a, lambda x: b * sympy.Integer(k) ** x, c)


def test_a_fraction_u_gives_a_negative_x_and_a_dropped_sign_is_wrong():
    pid = "exponential_equation_lead"
    m = next(m for *_, m, _ in _drawn(pid) if m.results()["x_roots"] == {-1})
    k = m.givens["base"]
    assert m.results()["valid_u"] == {sympy.Rational(1, k)}
    assert _statuses(pid, m, {"x_roots": frozenset({1})})["x_roots"] == "wrong"


def test_split_steps_match_the_printed_equation():
    pid = "exponential_equation_split"
    _holds_together(pid)
    for seed, _, m, printed in _drawn(pid):
        got = re.fullmatch(
            r"(\d)\^\{2x\} ([+-]) \d\^\{x \+ (\d)\}(?: ([+-] \d+))? = 0", printed
        )
        assert got, printed
        k, sign, j, c = int(got[1]), int(got[2] + "1"), int(got[3]), _signed(got[4])
        assert m.givens == {"base": k, "fold_exponent": j, "sign": sign, "c_coef": c}
        middle = lambda x: sign * sympy.Integer(k) ** (x + j)  # noqa: E731
        # the split: the coefficient times k^x is the printed term, for any x
        assert all(m.results()["b_coef"] * k**x == middle(x) for x in range(4)), seed
        _quadratic_steps_hold(seed, m, k, 1, middle, c)


def test_keeping_a_negative_u_is_wrong_and_what_follows_it_is_judged_on_it():
    pid = "exponential_equation"
    m = next(m for *_, m, _ in _drawn(pid) if min(m.results()["candidate_u"]) < 0)
    r = m.results()
    kept = {"candidate_u": r["candidate_u"], "valid_u": r["candidate_u"]}
    got = _statuses(pid, m, kept | {"x_roots": frozenset({97})})
    # no x gives a negative power, so nothing follows from it
    assert (got["valid_u"], got["x_roots"]) == ("wrong", "wrong")


def test_a_sign_slip_in_the_split_is_followed_through():
    # - 2^(x+1) split as + 2 · 2^x: the quadratic with that sign is follow-through
    pid = "exponential_equation_split"
    m = next(m for *_, m, _ in _drawn(pid) if m.givens["sign"] == -1)
    u, b, c = sympy.Symbol("u"), m.results()["b_coef"], m.givens["c_coef"]
    got = _statuses(pid, m, {"b_coef": -b, "in_u": u**2 - b * u + c})
    assert (got["b_coef"], got["in_u"]) == ("wrong", "follow_through")


# ── exponent_simplify_constant: (a^(x+m) − a^x)/a^(x+k) ───────────────────────


def test_simplify_constant_steps_match_the_printed_ratio():
    pid = "exponent_simplify_constant"
    _holds_together(pid)
    for seed, _, m, printed in _drawn(pid):
        got = re.fullmatch(
            r"\\dfrac\{(\d)\^\{x\+(\d)\} - (\d)\^\{x\}\}\{(\d)\^\{x\+(\d)\}\}", printed
        )
        assert got, printed
        a, hi, a2, a3, k = map(int, got.groups())
        assert a == a2 == a3 and m.givens == {"a": a, "m": hi, "k": k}, seed
        r = m.results()
        for x in range(4):
            top, bottom = a ** (x + hi) - a**x, a ** (x + k)
            assert (r["top"] * a**x, r["bottom"] * a**x) == (top, bottom), seed
            assert r["answer"] == sympy.Rational(top, bottom), seed


def test_simplify_constant_a_bracket_slip_is_followed_through():
    # a^x taken out of a^x leaving 0, not 1: aᵐ over aᵏ
    pid = "exponent_simplify_constant"
    *_, m, _ = _drawn(pid)[0]
    r = m.results()
    typed = {"top": r["top"] + 1, "answer": sympy.Rational(r["top"] + 1, r["bottom"])}
    got = _statuses(pid, m, typed)
    assert (got["top"], got["answer"]) == ("wrong", "follow_through")


# ── exponent_variable_simplify: (k·b^(pn+a) − m·b^(pn+c)) / ((b^p)^n · b^d) ───

_TERM = r"(?:(\d+) \\cdot )?(\d)\^\{(2?)n(?:\+(\d))?\}"


def test_variable_simplify_steps_match_the_printed_expression():
    pid = "exponent_variable_simplify"
    _holds_together(pid)
    n = sympy.Symbol("n")
    left_out = 0
    for seed, _, m, printed in _drawn(pid):
        got = re.fullmatch(
            rf"\\dfrac\{{{_TERM} - {_TERM}\}}"
            r"\{(\d+)\^\{n\}(?: \\cdot (\d)\^\{(\d)\})?\}",
            printed,
        )
        assert got, printed
        k, b, p, hi, m_, b2, p2, lo, under, b3, d = (int(g or 0) for g in got.groups())
        k, m_, p, p2 = k or 1, m_ or 1, p or 1, p2 or 1
        assert b == b2 and p == p2 and under == b**p and b3 in (0, b), seed
        r = m.results()
        # nothing to write as one power when the denominator is printed as bⁿ
        plain = under == b and not b3
        left_out += plain
        assert ("bottom" in r) is not plain, seed
        bottom = r.get("bottom", n)
        for v in range(4):
            below = under**v * b**d
            low = b ** (p * v + lo)
            top = k * b ** (p * v + hi) - m_ * low
            assert b ** bottom.subs(n, v) == below, seed
            assert r["bracket"] * low == top, seed
            assert r["power"] == sympy.Rational(low, below), seed
            assert r["answer"] == sympy.Rational(top, below), seed
    assert 0 < left_out < len(_SEEDS)


def test_variable_simplify_a_bracket_slip_is_followed_through():
    pid = "exponent_variable_simplify"
    *_, m, _ = _drawn(pid)[0]
    r = m.results()
    typed = {"bracket": r["bracket"] + 1, "answer": r["power"] * (r["bracket"] + 1)}
    got = _statuses(pid, m, typed)
    assert (got["bracket"], got["answer"]) == ("wrong", "follow_through")


# ── exponent_algebraic_simplify: (c·x^i)^(−1/k) · B·x^j − x^l ─────────────────


def test_algebraic_simplify_steps_match_the_printed_expression():
    pid = "exponent_algebraic_simplify"
    _holds_together(pid)
    x = sympy.Symbol("x")
    for seed, _, m, printed in _drawn(pid):
        got = re.fullmatch(
            r"\\left\((\d+)x\^\{(\d+)\}\\right\)\^\{-\\frac\{1\}\{(\d)\}\} "
            r"\\cdot (\d+)x\^\{-(\d+)\} - x\^\{-(\d+)\}",
            printed,
        )
        assert got, printed
        c, i, k, by, j, less = map(int, got.groups())
        r = m.results()
        for v in (1, 2, 3):
            v = sympy.Integer(v)
            first = r["root_coef"] * v ** r["root_index"]
            # (c·vⁱ)^(−1/k) is the positive number whose k-th power is 1/(c·vⁱ)
            assert first > 0 and first**k * c * v**i == 1, seed
            product = r["product_coef"] * v ** r["product_index"]
            assert product == first * by / v**j, seed
            assert _plain(r["answer"]).subs(x, v) == product - 1 / v**less, seed


def test_algebraic_simplify_reads_a_typed_answer_and_follows_a_slip():
    pid = "exponent_algebraic_simplify"
    m = next(m for *_, m, _ in _drawn(pid) if m.results()["answer"] != 0)
    r = m.results()
    # typed text reads to a plain x, which has to match the model's
    typed = read_value(str(r["answer"]))
    assert _statuses(pid, m, {"answer": typed})["answer"] == "correct"
    # c^(−1/k) taken as c^(1/k): the number is upside down, the indices right
    coef = 1 / r["root_coef"]
    x = sympy.Symbol("x")
    followed = (coef * m.givens["by"] - 1) * x ** r["product_index"]
    got = _statuses(pid, m, {"root_coef": coef, "answer": followed})
    assert (got["root_coef"], got["root_index"]) == ("wrong", "missing")
    assert got["answer"] == "follow_through"
