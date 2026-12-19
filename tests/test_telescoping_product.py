"""
A product that telescopes, and the values that make it whole —
``telescoping_product`` (2024 Nov P1 1.3).

The generator's answers are never trusted: the first factor, the step and the
letter are read off the card, the factors are multiplied out with Fractions up to
300, and the values that give an integer are compared with what the memo lists,
with its first + period·j form, and with the graded product. Every mark is
round-tripped through the verifier, and the F1 predicate is exercised both ways.
Numbers only.
"""

import re
import types
from fractions import Fraction

import sympy

from content.problems import telescoping_product as module
from content.problems.telescoping_product import telescoping_product
from content.scope.telescoping_product import telescoping_product_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.algebra import template_telescoping_product as template

_SEEDS = range(300)
_TOP = 300


def _all(seeds=_SEEDS):
    eng = Engine(
        registry=InMemoryRegistry({telescoping_product.id: telescoping_product})
    )
    return [(s, eng.instantiate(telescoping_product.id, seed=s)) for s in seeds]


def _read(card):
    """(s, d, letter, {N: the product up to (1 + d/N)}), from what the card prints."""
    first = r"\\left\(1 \+ \\frac\{(\d+)\}\{(\d+)\}\\right\)"
    m = re.match(first + first, card.display_math)
    d, s = int(m[1]), int(m[2])
    assert int(m[4]) - s == d  # the second factor's denominator, one step on
    letter = re.search(r"\\frac\{\d+\}\{([a-z])\}\\right\)$", card.display_math)[1]
    out, prod = {}, Fraction(1)
    for last in range(s, _TOP, d):
        prod *= 1 + Fraction(d, last)
        out[last] = prod
    return s, d, letter, out


def test_the_memo_names_exactly_the_values_that_give_an_integer():
    for seed, inst in _all():
        card = template(inst.params)
        _, _, letter, prods = _read(card)
        whole = [k for k, v in prods.items() if v.denominator == 1]
        last = card.worked_steps[-1]
        listed = re.search(r"\\\{(.*?);\\ \\ldots\\\}", last)[1]
        got = [int(t) for t in listed.split(r";\ ")]
        assert got == whole[: len(got)], (seed, got, whole[:5])
        if len(whole) == len(prods):
            assert "always an integer" in last, seed
        else:
            form = re.search(rf"{letter} = (\d+) \+ (\d+)j", last)
            a, step = int(form[1]), int(form[2])
            assert whole == [a + step * j for j in range(len(whole))], seed


def test_the_graded_product_is_the_factors_multiplied_out():
    for seed, inst in _all():
        _, _, letter, prods = _read(template(inst.params))
        product = inst.params["product"]
        assert product.free_symbols == {sympy.Symbol(letter)}, seed
        assert all(product.subs(letter, k) == v for k, v in prods.items()), seed


def test_the_source_numbers_reproduce_its_answers():
    # 2024 Nov P1 1.3: from (1 + 1/2), the product is (n + 1)/2, whole for odd n ≥ 3
    p = module.source_params()
    assert p["product"] == (sympy.Symbol("n") + 1) / 2
    assert p["members"] == [3, 5, 7, 9]
    assert r"n\text{ odd, } n \ge 3" in template(p).worked_steps[-1]


def test_draws_reach_every_shape():
    ps = [inst.params for _, inst in _all()]
    assert {p["start"] for p in ps} == set(module.STARTS)
    assert {p["step"] for p in ps} == set(module.STEPS)
    assert {p["letter"] for p in ps} == set(module.LETTERS)
    assert {p["every"] for p in ps} == {True, False}  # s | d kept
    assert len({(p["start"], p["step"]) for p in ps}) == 24


def _rate(inst, typed):
    return inst.verifier.rate(SolutionAttempt(steps=[SubmittedStep(typed)]))


def test_the_product_scores_and_its_slips_do_not():
    for seed, inst in _all(range(60)):
        p = inst.params
        s, d, x = p["start"], p["step"], p["letter"]
        assert _rate(inst, f"({x}+{d})/{s}").marks_awarded == 1, seed
        assert _rate(inst, f"({x} + {d}) / {s}").marks_awarded == 1, seed
        # the last numerator dropped, the first denominator one step on, the
        # answer in a letter the card did not use
        assert _rate(inst, f"{x}/{s}").marks_awarded == 0, seed
        assert _rate(inst, f"({x}+{d})/{s + d}").marks_awarded == 0, seed
        other = "q" if x != "q" else "z"
        assert _rate(inst, f"({other}+{d})/{s}").marks_awarded == 0, seed


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert telescoping_product_in_scope(inst) == [], seed


def _fake(**over):
    return types.SimpleNamespace(params=module.source_params() | over)


def test_predicate_accepts_the_source():
    assert telescoping_product_in_scope(_fake()) == []


def test_predicate_rejects_bad_draws():
    n = sympy.Symbol("n")
    assert telescoping_product_in_scope(_fake(product=(n + 1) / 3))
    assert telescoping_product_in_scope(_fake(product=(sympy.Symbol("k") + 1) / 2))
    assert telescoping_product_in_scope(_fake(members=[1, 3, 5, 7]))  # N < s
    assert telescoping_product_in_scope(_fake(period=4))
    assert telescoping_product_in_scope(_fake(every=True))
    assert telescoping_product_in_scope(_fake(start=1))


def test_the_card_shows_the_method():
    for _, inst in _all(range(60)):
        p = inst.params
        s, d, x = p["start"], p["step"], p["letter"]
        card = template(p)
        assert len(card.worked_steps) == 3
        assert rf"\frac{{{x} + {d}}}{{{s}}}" in card.worked_steps[0]
        assert rf"divides }} {x} + {d}" in card.worked_steps[1]
        assert f"going up by {d}" in card.instruction
        assert template(p, detail="short").worked_steps == [card.worked_steps[-1]]


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[telescoping_product.id].template is template
