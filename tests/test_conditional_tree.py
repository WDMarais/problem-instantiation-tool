"""
Probability, a two-stage tree — ``conditional_tree`` (2023 Nov P1 10.2): three
percentages, draw the tree, then the chance of the second event or its complement.

The generator's answers are never trusted. The three percentages are read off the
card's stem and the outcome off 10.2.2's instruction; the answer is recomputed by
counting a population of 10 000 000 split by those percentages (no tree formula),
and the tree's six branch labels are read back out of the memo's figure. Every mark
is round-tripped through the verifier, the model is replayed, and the F1 predicate
is exercised both ways. Numbers only.
"""

import re
import types
from collections import defaultdict
from fractions import Fraction

import sympy

from content.problems import conditional_tree as module
from content.problems.conditional_tree import CONTEXTS, conditional_tree
from content.scope.conditional_tree import conditional_tree_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import ProblemModel, replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.probability import template_conditional_tree as template

_SEEDS = range(200)


def _all(n=200):
    eng = Engine(registry=InMemoryRegistry({conditional_tree.id: conditional_tree}))
    return [(s, eng.instantiate(conditional_tree.id, seed=s)) for s in range(n)]


def _read(card):
    """(first %, second % after it, second % after not, asked the complement?)."""
    p, q1, q2 = map(int, re.findall(r"(\d+)%", card.instruction))
    return p, q1, q2, "NOT" in card.subparts[1].instruction


def _count(card) -> Fraction:
    """The asked outcome's share of 10⁷ people split by the printed percentages."""
    p, q1, q2, negated = _read(card)
    people = 10**7
    first = people * p // 100
    others = people - first
    second = first * q1 // 100 + others * q2 // 100
    return Fraction(people - second if negated else second, people)


def _labels(svg):
    return re.findall(r">([^<>]+)</text>", svg)


def test_every_answer_matches_an_independent_count():
    for seed, inst in _all():
        card = template(inst.params)
        assert Fraction(str(inst.params["answer"])) == _count(card), seed


def test_the_memo_prints_the_answer_it_grades():
    for seed, inst in _all():
        card = template(inst.params)
        last = card.subparts[1].memo_steps[-1].split("=")[-1].strip()
        printed = Fraction(last.replace("{,}", "."))
        assert printed == _count(card), seed


def test_the_tree_carries_every_branch():
    for seed, inst in _all():
        card = template(inst.params)
        p, q1, q2, _ = _read(card)
        want = {Fraction(v, 100) for v in (p, 100 - p, q1, 100 - q1, q2, 100 - q2)}
        a, a_not, b, b_not = CONTEXTS[inst.params["context"]]["labels"]
        texts = _labels(card.subparts[0].memo_svg)
        probs = [Fraction(t.replace(",", ".")) for t in texts if t[0].isdigit()]
        assert len(probs) == 6 and set(probs) == want, seed
        names = [t for t in texts if not t[0].isdigit()]
        assert sorted(names) == sorted([a, a_not, b, b_not, b, b_not]), seed


def test_the_source_numbers_reproduce_its_answer():
    # 2023 Nov P1 Q10.2: 5 %, 72 % after, 35 % after not; the complement is 0,6315
    drawn = {"p_pct": 5, "q1_pct": 72, "q2_pct": 35, "ask": "not", "context": 0}
    givens = module._givens(drawn)
    blank = ProblemModel(
        "conditional_tree", givens, module._asks(defaultdict(lambda: None), "not")
    )
    p = {**drawn, **givens, **replay(blank, module.OPS)}
    assert p["answer"] == sympy.Rational(6315, 10000)
    steps = template(p).subparts[1].memo_steps
    assert steps[1] == r"= 0{,}05 \times 0{,}28 + 0{,}95 \times 0{,}65"
    assert steps[2].endswith("= 0{,}6315")


def test_draws_reach_every_shape():
    ps = [inst.params for _, inst in _all(400)]
    assert {p["ask"] for p in ps} == {"yes", "not"}
    assert {p["context"] for p in ps} == set(range(len(CONTEXTS)))
    pcts = {p[k] for p in ps for k in ("p_pct", "q1_pct", "q2_pct")}
    assert min(pcts) < 5 and max(pcts) > 95


def _rate(inst, branches, answer):
    """Marks for the tree's three other branches, then the outcome."""
    steps = [SubmittedStep(v) for v in (*branches, answer)]
    return inst.verifier.rate(SolutionAttempt(steps=steps)).marks_awarded


def _branches(card):
    """The three other branches, worked from the stem's percentages."""
    p, q1, q2, _ = _read(card)
    return [sympy.Rational(100 - v, 100) for v in (p, q1, q2)]


def test_every_mark_round_trips():
    for seed, inst in _all(40):
        p = inst.params
        branches = _branches(template(p))
        assert _rate(inst, branches, _count(template(p))) == 4, seed
        # the calculator's decimals are the same answers
        floats = [float(b) for b in branches]
        assert _rate(inst, floats, float(p["answer"])) == 4, seed
        # the given branches copied, not their partners: unless a given one is
        # 50 %, no tree mark
        given = [1 - b for b in branches]
        halves = sum(b == sympy.Rational(1, 2) for b in branches)
        assert _rate(inst, given, p["answer"]) == 1 + halves, seed
        # the other outcome (the complement slip)
        assert _rate(inst, branches, 1 - p["answer"]) == 3 or (
            p["answer"] == sympy.Rational(1, 2)
        ), seed
        # one path only
        assert _rate(inst, branches, p["via_first"]) == 3 or (p["via_other"] == 0), seed


def test_replaying_the_ops_gives_every_stored_result():
    for seed, inst in _all(80):
        m = module.model(inst.params)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert conditional_tree_in_scope(inst) == [], seed


def _fake(**over):
    g = {"p_pct": 5, "q1_pct": 72, "q2_pct": 35, "ask": "not"}
    return types.SimpleNamespace(params=g | over)


def test_predicate_accepts_the_source():
    assert conditional_tree_in_scope(_fake()) == []
    assert conditional_tree_in_scope(_fake(ask="yes", q1_pct=35)) == []


def test_predicate_rejects_a_branch_that_never_happens():
    assert conditional_tree_in_scope(_fake(p_pct=0))
    assert conditional_tree_in_scope(_fake(q2_pct=100))
    assert conditional_tree_in_scope(_fake(q1_pct=7.5))
    assert conditional_tree_in_scope(_fake(ask="both"))


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[conditional_tree.id].template is template
