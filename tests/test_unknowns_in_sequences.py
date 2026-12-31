"""
Sequences with an unknown in them: ``arith_terms_in_x``, ``geo_terms_in_x``,
``geo_convergence_in_x``, ``interleaved_sequences_in_x`` (2023 May/June P1 2.2), and the
proofs of the two sum formulas.

The generators' answers are never trusted: each question is read back off its printed
card and worked by trying values of x, or by adding the terms one at a time. The marks
are round-tripped through the verifier, the models replayed, and the F1 predicates
exercised both ways. Numbers only.
"""

import functools
import re
import types
from fractions import Fraction

import pytest
import sympy

from content.model_catalogue import MODELS
from content.problems import interleaved_sequences_in_x as interleaved
from content.scope_predicates import PREDICATES
from content.steps import sequences
from problem_instantiation_tool.model import check, replay, same
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.generate import PROBLEMS
from worksheets.variants import _engine

_IN_X = (
    "arith_terms_in_x",
    "geo_terms_in_x",
    "geo_convergence_in_x",
    "interleaved_sequences_in_x",
)
_PROOFS = ("arith_sum_proof", "geo_sum_proof")


@functools.cache
def _draws(pid, seeds=150):
    insts = [(seed, _engine().instantiate(pid, seed=seed)) for seed in range(seeds)]
    return [(s, inst, PROBLEMS[pid].template(inst.params)) for s, inst in insts]


def _python(tex: str) -> str:
    """Printed maths as Python: \\frac, powers and juxtaposition."""
    s = tex.replace("{,}", ".")
    s = s.replace(r"\left", "").replace(r"\right", "").replace("[", "(")
    s = s.replace("]", ")").replace(" ", "")
    while r"\frac" in s:
        s, n = re.subn(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"((\1)/(\2))", s)
        assert n, tex
    s = s.replace("^", "**").replace("{", "(").replace("}", ")")
    s = re.sub(r"(?<=[\dA-Za-z)])(?=[A-Za-z(])", "*", s)
    return re.sub(r"(?<![\w.])(\d+)(?![\w.])", r"Fraction(\1)", s)


def _at(tex: str, **letters):
    return eval(_python(tex), {"Fraction": Fraction, **letters})  # our own card's text


def _terms(card) -> list[str]:
    return [t for t in re.split(r";\\quad |;\\ ", card.display_math) if "dots" not in t]


# ── three terms in x ─────────────────────────────────────────────────────────


@pytest.mark.parametrize("pid", ("arith_terms_in_x", "geo_terms_in_x"))
def test_trying_every_x_finds_the_answers_and_no_other(pid):
    def fits(a, b, c):
        if pid == "arith_terms_in_x":
            return b - a == c - b
        return 0 not in (a, b, c) and b * b == a * c

    for seed, inst, card in _draws(pid):
        printed = _terms(card)
        assert len(printed) == 3
        found = {
            v for v in range(-60, 61) if fits(*(_at(t, x=Fraction(v)) for t in printed))
        }
        p = inst.params
        want = {p["x"]} if pid == "arith_terms_in_x" else set(p["values"])
        assert found == want, seed


def test_the_geometric_draws_have_one_value_two_and_a_rejected_one():
    ps = [inst.params for _, inst, _ in _draws("geo_terms_in_x")]
    assert {len(p["values"]) for p in ps} == {1, 2}
    rejected = sum(p["roots"] != p["values"] for p in ps)
    assert 0 < rejected < 25
    linear = [p for p in ps if p["ps"][1] ** 2 == p["ps"][0] * p["ps"][2]]
    assert linear and all(len(p["roots"]) == 1 for p in linear)


def test_the_memo_rejects_a_root_that_makes_a_term_zero():
    for _, inst, card in _draws("geo_terms_in_x"):
        p, memo = inst.params, " ".join(card.worked_steps)
        assert ("rejected" in memo) == (p["roots"] != p["values"])
        assert sum(getattr(s, "engine", 0) for s in card.worked_steps) == 3


# ── convergence ──────────────────────────────────────────────────────────────


def test_the_printed_series_has_a_ratio_under_one_only_inside_the_interval():
    for seed, inst, card in _draws("geo_convergence_in_x"):
        term = r"\\frac\{.+?\}\{\d+\}|\d*x|\d*\(.+?\)"
        a, op, t2, t3, op2 = re.fullmatch(
            rf"(\d+) ([+-]) ({term}) \+ (.+) ([+-]) \\dots", card.display_math
        ).groups()
        assert op == op2
        sign = -1 if op == "-" else 1
        values = inst.params["values"]
        assert values.left_open and values.right_open
        lo, hi = int(values.start), int(values.end)
        step = Fraction(1, 100)

        def ratio(v):
            r = sign * _at(t2, x=v) / int(a)
            assert _at(t3, x=v) == int(a) * r * r, seed
            return r

        assert abs(ratio(Fraction(lo))) == 1 == abs(ratio(Fraction(hi))), seed
        for v in (lo + step, hi - step, Fraction(lo + hi, 2)):
            assert abs(ratio(v)) < 1, seed
        for v in (lo - step, hi + step):
            assert abs(ratio(v)) > 1, seed
        assert card.worked_steps[-1] == f"{lo} < x < {hi}"
        lines = [str(s) for s in card.worked_steps]
        assert len(set(lines)) == len(lines), seed  # no line twice


def test_the_ratio_is_drawn_with_each_sign_and_coefficient():
    ps = [inst.params for _, inst, _ in _draws("geo_convergence_in_x")]
    assert {p["sign"] for p in ps} == {1, -1}
    assert {p["p"] for p in ps} == {1, 2}
    assert {p["s"] for p in ps} == {1, 2, 3, 4, 5}


# ── the interleaved question ─────────────────────────────────────────────────


def _printed(tex_sum: str) -> Fraction:
    return Fraction(tex_sum.replace("{,}", "."))


def test_the_interleaved_answers_come_from_the_printed_terms():
    n = sympy.Symbol("n")
    for seed, inst, card in _draws("interleaved_sequences_in_x"):
        p = inst.params
        value = Fraction(str(p["x"]))
        first_six = [_at(t, x=value) for t in _terms(card)]
        assert len(first_six) == 6
        (x1, x2), (g1, g2) = first_six[0:3:2], first_six[1:4:2]
        run = [
            x1 + (i // 2) * (x2 - x1) if i % 2 == 0 else g1 * (g2 / g1) ** (i // 2)
            for i in range(40)
        ]
        assert run[:6] == first_six, seed
        sub = {sp.part: sp.instruction for sp in card.subparts}
        place = int(re.search(r"T_\{(\d+)\}", sub["far_term"])[1])
        assert run[place - 1] == Fraction(str(p["far"])), seed
        many = int(re.search(r"first (\d+) terms", sub["x"])[1])
        total = _printed(re.search(r"is \$([\d{},]+)\$", sub["x"])[1])
        assert abs(sum(run[:many]) - total) <= Fraction(1, 200), seed
        at = {sequences.pattern_x: p["x"]}
        assert p["next_x"].subs(at) == p["next_x"].subs(at)
        assert Fraction(str(p["next_x"].subs(at))) == run[6], seed
        assert Fraction(str(p["next_num"])) == run[7], seed
        for i in (1, 2, 5):
            assert Fraction(str(p["T_n"].subs({n: i, **at}))) == run[2 * i - 2], seed
        assert (p["n_x"], p["n_num"]) == (many - many // 2, many // 2)


def test_the_source_numbers_reproduce_its_answers():
    # 2023 May/June P1 2.2, numbers only: x and 2x, 1/3 and 1/9; T26 = (1/3)^13;
    # 21 terms, 66x + 0,5 = 33,5, x = 1/2
    p = interleaved.drawn(1, 1, 3, 13, 10, sympy.Rational(1, 2))
    x = sequences.pattern_x
    assert (p["next_x"], p["next_num"]) == (4 * x, sympy.Rational(1, 81))
    assert p["T_n"] == sympy.Symbol("n") * x
    assert (p["place"], p["far"]) == (26, sympy.Rational(1, 3**13))
    assert (p["N"], p["n_x"], p["n_num"]) == (21, 11, 10)
    assert sympy.expand(p["sum_x"]) == 66 * x
    assert p["total"] == sympy.Rational("33.5") and p["x"] == sympy.Rational(1, 2)


# ── the models and the marks ─────────────────────────────────────────────────


@pytest.mark.parametrize("pid", _IN_X + _PROOFS)
def test_the_model_replays(pid):
    fam = MODELS[pid]
    for seed, inst, _ in _draws(pid)[:60]:
        m = fam.model(inst.params)
        got = replay(m, fam.ops)
        assert all(same(got[k], v) for k, v in m.results().items()), seed


@pytest.mark.parametrize("pid", _IN_X)
def test_the_model_answers_what_is_graded(pid):
    spec = PROBLEMS[pid].problem.verifier_spec
    m = MODELS[pid].model(_draws(pid)[1][1].params)
    graded: dict = {}
    for s in spec:
        graded.setdefault(s.get("part", m.asks[0].key), []).append(s["param_key"])
    assert {a.key: list(a.answers) for a in m.asks} == graded


@pytest.mark.parametrize("pid", _IN_X)
def test_marks_round_trip_and_a_slip_costs_only_its_own(pid):
    spec = PROBLEMS[pid].problem.verifier_spec
    for seed, inst, _ in _draws(pid)[:15]:
        right = [inst.params[s["param_key"]] for s in spec]

        def lost(typed):
            r = inst.verifier.rate(
                SolutionAttempt(steps=[SubmittedStep(v) for v in typed])
            )
            return r.marks_possible - r.marks_awarded

        assert lost(right) == 0, seed
        for i, s in enumerate(spec):
            wrong = (
                {99}
                if s["kind"] == "set_equality"
                else sympy.Interval(right[i].start, right[i].end)  # ends included
                if s["kind"] == "set_solution"
                else right[i] + 1
            )
            typed = [wrong if j == i else v for j, v in enumerate(right)]
            assert lost(typed) == s["marks_possible"], (seed, i)


def test_a_slip_in_the_ratio_follows_through_to_the_values():
    _, inst, _ = next(d for d in _draws("geo_convergence_in_x") if d[1].params["q"])
    fam, x = MODELS["geo_convergence_in_x"], sequences.pattern_x
    typed = {"r": (x + 1) / 2, "values": sympy.Interval.open(-3, 1)}
    status = {v.name: v.status for v in check(fam.model(inst.params), fam.ops, typed)}
    assert status == {"r": "wrong", "values": "follow_through"}


def test_the_new_ops_refuse_what_they_cannot_do():
    x = sequences.pattern_x
    with pytest.raises(sequences.NoUniqueXError):
        sequences.x_from_equal(x + 1, x + 2)
    with pytest.raises(sequences.NoUniqueXError):
        sequences.equal_ratios((x, 2 * x, 4 * x))
    with pytest.raises(sequences.NoConvergenceBoundsError):
        sequences.converges_for(x**2)
    with pytest.raises(sequences.NotATermError):
        sequences.place_among_even(7)
    with pytest.raises(sequences.NoUniqueXError):
        sequences.x_from_total(sympy.Integer(3), 1, 4)


# ── the proofs ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize("pid", _PROOFS)
def test_the_formula_to_prove_is_the_sum(pid):
    forms = set()
    for _, inst, card in _draws(pid, 20):
        forms.add(inst.params["form"])
        left, right = card.display_math.split(" = ")
        assert left == "S_n" and card.display_math in card.worked_steps[-1]
        (ask,) = MODELS[pid].model(inst.params).asks
        s_n = ask.result("S_n")
        for a, step, n in ((3, 4, 6), (-2, 5, 9), (7, -3, 5)):
            run, term = [], Fraction(a)
            for _ in range(n):
                run.append(term)
                term = term + step if pid == "arith_sum_proof" else term * step
            known = dict(a=a, n=n, l=run[-1], d=step, r=step)
            assert _at(right, **known) == sum(run)
            assert s_n.subs(known) == sum(run)
    assert len(forms) == 2
    assert PROBLEMS[pid].problem.verifier_spec == []


# ── F1 predicates (independent, both directions) ─────────────────────────────


@pytest.mark.parametrize("pid", _IN_X)
def test_every_draw_is_in_scope(pid):
    for seed, inst, _ in _draws(pid):
        assert PREDICATES[pid](inst) == [], seed


def _reasons(pid, **params):
    return PREDICATES[pid](types.SimpleNamespace(params=params))


@pytest.mark.parametrize(
    "ps, qs, reason",
    [
        ((1, 2, 3), (0, 5, 1), "x cancels"),
        ((1, 0, 0), (0, 5, 1), "fewer than two"),
        ((1, 2, 1), (0, 4, 1), "not whole"),
        ((1, 3, 1), (0, 0, 0), "terms equal"),
    ],
)
def test_the_arithmetic_predicate_rejects(ps, qs, reason):
    got = _reasons("arith_terms_in_x", ps=ps, qs=qs)
    assert any(reason in r for r in got), got


@pytest.mark.parametrize(
    "ps, qs, reason",
    [
        ((1, 2, 4), (0, 0, 0), "x cancels"),
        ((0, 1, 0), (2, 0, 8), "fewer than two"),
        ((1, 1, 0), (0, 1, 2), "no real x"),
        ((1, 1, 0), (0, 1, 5), "surds"),
        ((0, 2, 1), (1, 0, 3), "not whole"),
        ((1, 1, 1), (0, 0, 4), "makes a term 0"),
        ((1, 1, 0), (0, 0, 5), "terms equal"),
    ],
)
def test_the_geometric_predicate_rejects(ps, qs, reason):
    got = _reasons("geo_terms_in_x", ps=ps, qs=qs)
    assert any(reason in r for r in got), got


@pytest.mark.parametrize(
    "changes, reason",
    [
        ({"a": 0}, "first term of 0"),
        ({"p": 0}, "no x"),
        ({"p": 2, "s": 2}, "an end at"),
    ],
)
def test_the_convergence_predicate_rejects(changes, reason):
    p = {"a": 4, "p": 1, "q": 3, "s": 2}
    assert _reasons("geo_convergence_in_x", **p) == []
    got = _reasons("geo_convergence_in_x", **{**p, **changes})
    assert any(reason in r for r in got), got


@pytest.mark.parametrize(
    "changes, reason",
    [
        ({"place": 25}, "odd"),
        ({"N": 20}, "N is even"),
        ({"total": sympy.Rational("0.2")}, "not positive"),
        ({"total": sympy.Rational("36.80")}, "two values of x"),
    ],
)
def test_the_interleaved_predicate_rejects(changes, reason):
    p = interleaved.drawn(1, 1, 3, 13, 10, sympy.Rational(1, 2))
    assert _reasons("interleaved_sequences_in_x", **p) == []
    got = _reasons("interleaved_sequences_in_x", **{**p, **changes})
    assert any(reason in r for r in got), got
