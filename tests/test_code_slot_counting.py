"""
Codes counted slot by slot — ``code_slot_counting`` (2024 Nov P1 Q12).

The generator's answers are never trusted: the rules are read off the card and
every code that keeps them is listed by brute force, slot by slot, for 12.2 and
again with 12.3's rule dropped. Every mark is round-tripped through the verifier,
and the F1 predicate is exercised both ways. Numbers only.
"""

import re
import string
import types

import sympy

from content.problems import code_slot_counting as module
from content.problems.code_slot_counting import code_slot_counting
from content.scope.code_slot_counting import code_slot_counting_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.probability import template_code_slot_counting as template

R = sympy.Rational
_KEYS = ("n_free", "n_restricted", "n_relaxed", "pct")
_DIGIT_RULES = {
    "an odd digit": lambda d, k: d % 2 == 1,
    "an even digit": lambda d, k: d % 2 == 0,
    "a prime digit": lambda d, k: d in (2, 3, 5, 7),
}


def _all(n=200):
    eng = Engine(registry=InMemoryRegistry({code_slot_counting.id: code_slot_counting}))
    return [(s, eng.instantiate(code_slot_counting.id, seed=s)) for s in range(n)]


def _letters(phrase: str) -> set[str]:
    return set(re.findall(r"\b[A-Z]\b", phrase))


def _read(card):
    """The rules of 12.2 and which one 12.3 drops, off the card."""
    rules = card.subparts[1].instruction
    barred = _letters(re.search(r"The letters? (.*?) may not be used", rules)[1])
    starts = _letters(re.search(r"may not start with (.*?)\.<", rules)[1])
    end = re.search(r"must end in (.*?)\.<", rules)[1]
    if end in _DIGIT_RULES:
        ok = {d for d in range(10) if _DIGIT_RULES[end](d, None)}
    else:
        k = int(re.fullmatch(r"a digit more than (\d)", end)[1])
        ok = {d for d in range(10) if d > k}
    relaxed = card.subparts[2].instruction
    if "to be repeated" in relaxed:
        drop = "repeats"
    elif "to start with" in relaxed:
        drop = "start"
    else:
        assert _letters(re.search(r"now allows (.*?) to be used", relaxed)[1]) == barred
        drop = "barred"
    return barred, starts, ok, drop


def _count(barred, starts, ok, repeats=False):
    """Every letter-digit-letter-digit code that keeps the rules, listed."""
    letters = [c for c in string.ascii_uppercase if c not in barred]
    return sum(
        1
        for a in letters
        if a not in starts
        for c in letters
        if repeats or c != a
        for b in range(10)
        for d in ok
        if repeats or b != d
    )


def _solve(card):
    barred, starts, ok, drop = _read(card)
    old = _count(barred, starts, ok)
    new = _count(
        set() if drop == "barred" else barred,
        set() if drop == "start" else starts,
        ok,
        repeats=drop == "repeats",
    )
    free = 26 * 10 * 26 * 10
    return free, old, new, R(new - old, old) * 100


def test_every_answer_matches_a_brute_force_count():
    for seed, inst in _all(120):
        p = inst.params
        assert _solve(template(p)) == tuple(p[k] for k in _KEYS), seed


def test_the_source_numbers_reproduce_its_answers():
    # 2024 Nov P1 Q12: 26 × 10 × 26 × 10 = 67 600; 18 × 9 × 19 × 5 = 15 390;
    # 24 × 9 × 25 × 5 = 27 000; 75,44 %
    p = module.source_params()
    assert p["n_free"] == 67600
    assert (p["first"], p["second"], p["third"], p["last"]) == (18, 9, 19, 5)
    assert p["n_restricted"] == 15390 and p["n_relaxed"] == 27000
    assert round(float(p["pct"]), 2) == 75.44
    assert _solve(template(p)) == tuple(p[k] for k in _KEYS)


def test_draws_reach_every_shape():
    ps = [inst.params for _, inst in _all(300)]
    assert {p["drop"] for p in ps} == set(module.DROPS)
    assert {p["rule"] for p in ps} == set(module.RULES)
    assert {len(p["barred"]) for p in ps} == set(module.BARRED)
    assert {len(p["starts"]) for p in ps} == set(module.STARTS)


def _rate(inst, **over):
    vals = {k: inst.params[k] for k in _KEYS} | over
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[k]) for k in _KEYS])
    )


def test_all_correct_scores_full_and_each_slip_loses_its_mark():
    for seed, inst in _all(60):
        p = inst.params
        full = _rate(inst)
        assert full.marks_awarded == 4 == full.marks_possible, seed
        # repeats not taken out of 12.2's second letter and digit
        careless = p["first"] * 10 * p["allowed"] * p["last"]
        assert _rate(inst, n_restricted=careless).marks_awarded == 3, seed
        # the percentage taken of the new count, not the old
        wrong = R(p["n_relaxed"] - p["n_restricted"], p["n_relaxed"]) * 100
        assert _rate(inst, pct=wrong).marks_awarded == 3, seed


def test_the_percentage_typed_to_two_places_scores():
    for seed, inst in _all(60):
        typed = f"{float(inst.params['pct']):.2f}"
        assert _rate(inst, pct=typed).marks_awarded == 4, seed


def test_replaying_the_ops_gives_every_stored_result():
    for seed, inst in _all(80):
        m = module.model(inst.params)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert code_slot_counting_in_scope(inst) == [], seed


def _fake(**over):
    return types.SimpleNamespace(params=module.source_params() | over)


def test_predicate_accepts_the_source():
    assert code_slot_counting_in_scope(_fake()) == []


def test_predicate_rejects_bad_numbers():
    # a barred start that is barred anyway, a wrong stored count, a wrong percentage
    assert code_slot_counting_in_scope(_fake(starts=("D", "Z")))
    assert code_slot_counting_in_scope(_fake(n_restricted=15391))
    assert code_slot_counting_in_scope(_fake(pct=R(75)))
    assert code_slot_counting_in_scope(_fake(drop="digits"))


def test_the_card_shows_the_method():
    for _, inst in _all(40):
        p = inst.params
        card = template(p)
        assert [sp.suffix for sp in card.subparts] == ["1", "2", "3"]
        assert [sp.auto_marks for sp in card.subparts] == [1, 1, 2]
        steps = card.subparts[1].memo_steps
        # each slot's options, then their product
        assert len(steps) == 6
        assert steps[-1].startswith(
            rf"{p['first']} \times {p['second']} \times {p['third']} \times {p['last']}"
        )


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[code_slot_counting.id].template is template
