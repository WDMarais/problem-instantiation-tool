"""
Probability — ``outfit_counting`` (the shared-stem compound, NSC P1 outfit question).

The generator's products are never trusted: each instance's wardrobe is expanded
into its items and every outfit enumerated, then the three answers counted off that
list — all outfits, those without both kept-apart colours, those in the two "only"
colours — and the three marks are round-tripped through the verifier.
"""

import itertools

import sympy

from content.problems.outfit_counting import CATEGORIES, analyse, outfit_counting
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = ["total", "restricted", "only_prob"]
_SEEDS = range(80)


def _eng():
    return Engine(registry=InMemoryRegistry({outfit_counting.id: outfit_counting}))


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    if overrides:
        vals.update(overrides)
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def _outfits(p):
    """Every outfit as its three colours, one entry per physical combination."""
    per_cat = [[c for c, n in p[cat] for _ in range(n)] for cat in CATEGORIES]
    return list(itertools.product(*per_cat))


def test_every_answer_matches_enumeration():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(outfit_counting.id, seed=seed).params
        outfits = _outfits(p)
        a, b = p["pair"]
        apart = [o for o in outfits if not (a in o and b in o)]
        only = [o for o in outfits if set(o) <= set(p["s"])]
        assert p["total"] == len(outfits), seed
        assert p["restricted"] == len(apart), seed
        assert p["only_prob"] == sympy.Rational(len(only), len(outfits)), seed


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P1 Q10.1: the wardrobe's counts (numbers, not words)
    wardrobe = {
        "ties": (("blue", 6), ("red", 4), ("green", 5)),
        "trousers": (("blue", 1), ("black", 1), ("brown", 1), ("grey", 1)),
        "shirts": (
            ("red", 3),
            ("pink", 2),
            ("white", 4),
            ("blue", 3),
            ("green", 4),
        ),
    }
    res = analyse(wardrobe, "red", "pink", ("blue", "black"))
    assert res["total"] == 960
    assert res["restricted"] == 928
    assert res["only_prob"] == sympy.Rational(3, 80)


def test_the_wardrobe_keeps_the_restriction_one_product():
    # c1 a tie and a shirt, c2 only a shirt, neither as trousers; both "only"
    # colours reachable in every category
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(outfit_counting.id, seed=seed).params
        colours = {cat: {c for c, _ in p[cat]} for cat in CATEGORIES}
        assert p["c1"] in colours["ties"] and p["c1"] in colours["shirts"]
        assert p["c2"] in colours["shirts"]
        assert p["c2"] not in colours["ties"] | colours["trousers"]
        assert p["c1"] not in colours["trousers"]
        assert set(p["pair"]) == {p["c1"], p["c2"]}
        assert all(colours[cat] & set(p["s"]) for cat in CATEGORIES)


def test_draws_exercise_variety():
    eng = _eng()
    ps = [eng.instantiate(outfit_counting.id, seed=s).params for s in _SEEDS]
    assert len({p["total"] for p in ps}) > 50
    assert {p["pair"][0] == p["c1"] for p in ps} == {True, False}
    # s2 sometimes also a tie or a shirt, not only trousers
    assert any(p["only"]["ties"] != dict(p["ties"]).get(p["s"][0], 0) for p in ps)
    assert any(p["only_prob"].q % 3 == 0 for p in ps)  # not every one a short decimal


def test_all_correct_scores_full_and_a_wrong_answer_loses_only_its_mark():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(outfit_counting.id, seed=seed))
        assert r.marks_awarded == 3 == r.marks_possible, seed
    inst = eng.instantiate(outfit_counting.id, seed=4)
    p = inst.params
    assert _rate(inst, {"restricted": p["total"]}).marks_awarded == 2
    decimal = round(float(p["only_prob"]), 6)
    assert _rate(inst, {"only_prob": decimal}).marks_awarded == 3


def test_the_card_says_same_coloured_items_are_different():
    # the enumeration above counts physical items; read as identical by colour, the
    # wardrobe gives a smaller count, so the card has to say which is meant
    from worksheets.templates.probability import template_outfit_counting

    for seed in _SEEDS:
        p = _eng().instantiate(outfit_counting.id, seed=seed).params
        card = template_outfit_counting(p)
        assert "different, even from others of the same colour" in card.instruction
        by_colour = 1
        for cat in CATEGORIES:
            by_colour *= len(p[cat])
        assert by_colour < p["total"], seed
        total_line = card.subparts[0].memo_steps[-1]
        assert str(len(_outfits(p))) in str(total_line), seed


def test_template_builds_three_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.probability import template_outfit_counting

    p = _eng().instantiate(outfit_counting.id, seed=2).params
    for detail in ("full", "short"):
        card = template_outfit_counting(p, detail=detail)
        assert len(card.subparts) == 3
        assert all(sp.memo_steps for sp in card.subparts)
    full = template_outfit_counting(p)
    assert [sp.marks for sp in full.subparts] == [1, 2, 2]
    assert sum(sp.auto_marks for sp in full.subparts) == 3
    assert r"\begin{array}" in full.display_math
    assert outfit_counting.id in PROBLEMS
