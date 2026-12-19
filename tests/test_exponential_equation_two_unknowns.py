"""
exponential_equation_two_unknowns (2023 Nov P1 1.3): p^(m+a) ± p^(m+b) =
q^(n+c) ± q^(n+d) for integers m and n; find m + n.

The generator's answers are never trusted. The equation is read back off the card's
printed LaTeX and solved by trying every integer pair in a window with exact
rationals, which never factors or mentions brackets; the pair must be the only one.
Every mark is round-tripped through the verifier, and the F1 predicate is exercised
both ways. Numbers only.
"""

import re
import types
from collections import defaultdict

import sympy

from content.problems import exponential_equation_two_unknowns as module
from content.problems.exponential_equation_two_unknowns import (
    exponential_equation_two_unknowns,
)
from content.scope.exponential_equation_two_unknowns import (
    exponential_equation_two_unknowns_in_scope,
)
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import ProblemModel, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.exponents import (
    template_exponential_equation_two_unknowns as template,
)

_SEEDS = range(200)
_WINDOW = range(-16, 17)


def _all(n=200):
    eng = Engine(
        registry=InMemoryRegistry(
            {exponential_equation_two_unknowns.id: exponential_equation_two_unknowns}
        )
    )
    return [
        (s, eng.instantiate(exponential_equation_two_unknowns.id, seed=s))
        for s in range(n)
    ]


_TERM = r"(\d+)\^\{([mn])([+-]\d+)?\}"
_SIDE = rf"{_TERM} ([+-]) {_TERM}"


def _printed(card):
    """The two sides as (base, letter, offset, sign, base, letter, offset), read off
    the card's displayed equation."""
    left, right = card.display_math.split(" = ")
    out = []
    for side in (left, right):
        b1, v1, o1, op, b2, v2, o2 = re.fullmatch(_SIDE, side).groups()
        assert b1 == b2 and v1 == v2
        out.append((int(b1), v1, int(o1 or 0), 1 if op == "+" else -1, int(o2 or 0)))
    return out


def _value(side, x):
    base, _, o1, sign, o2 = side
    return sympy.Integer(base) ** (x + o1) + sign * sympy.Integer(base) ** (x + o2)


def _solve(card):
    """Every integer (m, n) in the window that satisfies the printed equation."""
    left, right = _printed(card)
    assert (left[1], right[1]) == ("m", "n")
    return [
        (m, n) for m in _WINDOW for n in _WINDOW if _value(left, m) == _value(right, n)
    ]


def test_every_answer_matches_an_independent_solve():
    for seed, inst in _all():
        p = inst.params
        assert _solve(template(p)) == [p["mn"]], seed
        assert p["answer"] == sum(p["mn"]), seed


def _results(**d):
    blank = ProblemModel(
        "exponential_equation_two_unknowns",
        d,
        module._asks(defaultdict(lambda: None)),
    )
    return {**d, **replay(blank, module.OPS)}


def test_the_source_numbers_reproduce_its_answers():
    # 2023 Nov P1 Q1.3: 2 and 3, exponents m+1, m and n+2, n; m = 3, n = 1
    p = _results(
        base_m=2, hi_m=1, lo_m=0, sign_m=1, base_n=3, hi_n=2, lo_n=0, sign_n=-1
    )
    assert (p["bracket_m"], p["bracket_n"]) == (3, 8)
    assert (p["j"], p["i"]) == (1, 3)
    assert p["mn"] == (3, 1)
    assert p["answer"] == 4
    card = template(p)
    assert "2^{m+1} + 2^{m} = 3^{n+2} - 3^{n}" == card.display_math
    assert card.worked_steps[-1] == "m + n = 4"


def test_draws_reach_every_shape():
    ps = [inst.params for _, inst in _all(800)]
    # m on 2 and m on the odd prime, every odd prime, every pairing
    assert {p["base_m"] for p in ps} >= {2, 3}
    assert {p["base_m"] for p in ps} | {p["base_n"] for p in ps} == {
        2,
        3,
        5,
        7,
        17,
        31,
        127,
        257,
    }
    seen = {
        tuple(
            sorted(
                [
                    (p["base_m"], p["hi_m"] - p["lo_m"], p["sign_m"]),
                    (p["base_n"], p["hi_n"] - p["lo_n"], p["sign_n"]),
                ]
            )
        )
        for p in ps
    }
    assert len(seen) == len(module.PAIRINGS)
    # every lower exponent from the letter − 3 to the letter + 4
    assert {p["lo_m"] for p in ps} == {p["lo_n"] for p in ps} == set(range(-3, 5))
    # answers of both signs, and zero
    assert min(p["answer"] for p in ps) < 0 < max(p["answer"] for p in ps)
    assert any(p["answer"] == 0 for p in ps)


def _rate(inst, mn=None, answer=None):
    p = inst.params
    vals = [p["mn"] if mn is None else mn, p["answer"] if answer is None else answer]
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(v) for v in vals]))


def test_all_correct_scores_full_and_each_slip_loses_its_mark():
    for seed, inst in _all(30):
        m, n = inst.params["mn"]
        full = _rate(inst)
        assert full.marks_awarded == 2 == full.marks_possible, seed
        # the offsets left in (m = i, n = j), and m − n for m + n
        slip = (inst.params["i"], inst.params["j"])
        if slip != (m, n):
            assert _rate(inst, mn=slip).marks_awarded == 1, seed
        assert _rate(inst, mn=(n, m)).marks_awarded == (2 if m == n else 1), seed
        if n != 0:
            assert _rate(inst, answer=m - n).marks_awarded == 1, seed


def test_replaying_the_ops_gives_every_stored_result():
    for seed, inst in _all(80):
        m = module.model(inst.params)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert exponential_equation_two_unknowns_in_scope(inst) == [], seed


def _fake(**over):
    g = dict(base_m=2, hi_m=1, lo_m=0, sign_m=1, base_n=3, hi_n=2, lo_n=0, sign_n=-1)
    return types.SimpleNamespace(params=g | over)


def test_predicate_accepts_the_source_and_a_swap():
    assert exponential_equation_two_unknowns_in_scope(_fake()) == []
    # 3^(m+1) + 3^m = 2^(n+2) − 2^n: 3·... = 4·3^m and 3·2^n
    swapped = _fake(base_m=3, hi_m=1, sign_m=1, base_n=2, hi_n=2, sign_n=-1)
    assert exponential_equation_two_unknowns_in_scope(swapped) == []


def test_predicate_rejects_a_bracket_with_a_third_prime():
    # 3² + 1 = 10 = 2·5
    assert exponential_equation_two_unknowns_in_scope(_fake(sign_n=1))


def test_predicate_rejects_a_bracket_of_one_and_equal_bases():
    # 2 − 1 = 1 has nothing to match; 2 and 2 are not two primes
    assert exponential_equation_two_unknowns_in_scope(_fake(sign_m=-1))
    assert exponential_equation_two_unknowns_in_scope(_fake(base_n=2))


def test_predicate_rejects_exponents_that_do_not_factor():
    assert exponential_equation_two_unknowns_in_scope(_fake(hi_m=0))


def test_the_card_prints_the_equation_and_the_method():
    from worksheets.generate import PROBLEMS

    for _, inst in _all(60):
        p = inst.params
        card = template(p)
        assert card.instruction.endswith("the value of $m + n$:")
        # factor, one or two lines of brackets, exponents, m and n, the sum
        assert len(card.worked_steps) in (5, 6)
        assert card.worked_steps[-2] == rf"m = {p['m']},\quad n = {p['n']}"
    assert PROBLEMS[exponential_equation_two_unknowns.id].template is template
