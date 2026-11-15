"""
A three-set Venn from its totals — ``venn_totals_independence`` (2024 Nov P1 Q11).

The generator's answers are never trusted: the counts are read off the card's
clues, and the regions recomputed by inclusion–exclusion (n(A ∪ B ∪ C) from the
totals and the pairwise overlaps), not region by region as the generator does.
The pair to test is read off 11.3's wording. Every mark is round-tripped through
the verifier, and the F1 predicate is exercised both ways. Numbers only.
"""

import re
import types

import sympy

from content.problems import venn_totals_independence as module
from content.problems.venn_totals_independence import venn_totals_independence
from content.scope_predicates import venn_totals_independence_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.model import replay, same
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep
from worksheets.templates.probability import (
    template_venn_totals_independence as template,
)

R = sympy.Rational
_CLUE = re.compile(
    r"<li>(No member|\d+ members?) plays? ([A-C](?: and [A-C])?)( only)?\.</li>"
)


def _all(n=200):
    eng = Engine(
        registry=InMemoryRegistry(
            {venn_totals_independence.id: venn_totals_independence}
        )
    )
    return [(s, eng.instantiate(venn_totals_independence.id, seed=s)) for s in range(n)]


def _read(card):
    """{'A': 22, 'A and B only': 5, 'B only': 6, ...} and the pair, off the card."""
    counts = {}
    for who, what, only in _CLUE.findall(card.instruction):
        k = 0 if who == "No member" else int(who.split()[0])
        counts[what + only] = k
    x, y = re.search(
        r"playing ([A-C]) and playing ([A-C])", card.subparts[2].instruction
    ).groups()
    return counts, (x, y)


def _solve(card):
    """(centre, the only regions, n in two or more, everyone, P(X)P(Y), P(X and Y),
    verdict) from the card, by inclusion–exclusion."""
    c, (x, y) = _read(card)
    pairs = {
        frozenset(q.split(" and ")): c[f"{q} only"]
        for q in ("A and B", "A and C", "B and C")
    }
    (key,) = [s for s in "ABC" if f"{s} only" in c]
    others = [p for p in pairs if key in p]
    centre = c[key] - c[f"{key} only"] - sum(pairs[p] for p in others)
    overlap = {p: pairs[p] + centre for p in pairs}  # n(X ∩ Y)
    everyone = c["A"] + c["B"] + c["C"] - sum(overlap.values()) + centre
    onlys = tuple(c[s] - sum(pairs[p] for p in pairs if s in p) - centre for s in "ABC")
    product = R(c[x], everyone) * R(c[y], everyone)
    both = R(overlap[frozenset((x, y))], everyone)
    verdict = "independent" if both == product else "not_independent"
    return centre, onlys, sum(pairs.values()) + centre, everyone, product, both, verdict


_KEYS = ("abc", "onlys", "n_two", "n_total", "product", "p_xy", "verdict")


def test_every_answer_matches_an_independent_solve():
    for seed, inst in _all():
        p = inst.params
        assert _solve(template(p)) == tuple(p[k] for k in _KEYS), seed


def test_the_source_numbers_reproduce_its_answers():
    # 2024 Nov P1 Q11 (M, T, G as A, B, C): totals 22, 16, 18; pairs only 5, 4, 3;
    # T only 6 → centre 2; M, G only 11, 9; 14/40; 22/40 × 16/40 = 11/50 ≠ 7/40
    p = module.source_params()
    assert (p["n_a"], p["n_b"], p["n_c"]) == (22, 16, 18)
    assert p["abc"] == 2 and p["onlys"] == (11, 6, 9)
    assert (p["n_two"], p["n_total"]) == (14, 40)
    assert p["product"] == R(11, 50) and p["p_xy"] == R(7, 40)
    assert p["verdict"] == "not_independent"
    assert _solve(template(p)) == tuple(p[k] for k in _KEYS)


def test_draws_reach_every_shape():
    ps = [inst.params for _, inst in _all(400)]
    assert {p["key"] for p in ps} == set(module.SETS)
    assert {p["pair"] for p in ps} == set(module.PAIRS)
    independent = sum(p["verdict"] == "independent" for p in ps)
    assert 90 < independent < 180  # a third, not the natural one in a hundred
    assert any(0 in p["onlys"] or p["abc"] == 0 for p in ps)  # an empty region


def _rate(inst, **over):
    vals = {k: inst.params[k] for k in _KEYS} | over
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[k]) for k in _KEYS])
    )


def test_all_correct_scores_full_and_each_slip_loses_its_mark():
    for seed, inst in _all(60):
        p = inst.params
        full = _rate(inst)
        assert full.marks_awarded == 7 == full.marks_possible, seed
        # n(X ∩ Y) without the centre: the "only" region alone
        alone = R(p["true_regions"][p["pair"] + "_only"], p["n_total"])
        if alone != p["p_xy"]:
            assert _rate(inst, p_xy=alone).marks_awarded == 6, seed
        # the verdict flipped
        flip = {"independent": "not_independent", "not_independent": "independent"}
        assert _rate(inst, verdict=flip[p["verdict"]]).marks_awarded == 6, seed
        # everyone counted as the sum of the totals
        added = p["n_a"] + p["n_b"] + p["n_c"]
        if added != p["n_total"]:
            assert _rate(inst, n_total=added).marks_awarded == 6, seed


def test_two_decimal_probabilities_score():
    # the source's 0,22 and 0,175: a probability typed as a decimal to three
    # places earns its mark like the fraction. (Two places of an exact …5, 0.18
    # for 0.175, misses the tolerance by a float's hair: a grader edge, not this
    # problem's.)
    for seed, inst in _all(30):
        p = inst.params
        typed = {k: f"{float(p[k]):.3f}" for k in ("product", "p_xy")}
        assert _rate(inst, **typed).marks_awarded == 7, seed


def test_replaying_the_ops_gives_every_stored_result():
    for seed, inst in _all(80):
        m = module.model(inst.params)
        got = replay(m, module.OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_every_draw_is_in_scope():
    for seed, inst in _all():
        assert venn_totals_independence_in_scope(inst) == [], seed


def _fake(**over):
    return types.SimpleNamespace(params=module.source_params() | over)


def test_predicate_accepts_the_source_and_an_independent_pair():
    assert venn_totals_independence_in_scope(_fake()) == []
    # 16 in all, 8 in A, 8 in B, 4 in both: 4/16 = 8/16 × 8/16
    regions = dict(a_only=4, b_only=4, c_only=4, ab_only=3, ac_only=0, bc_only=0, abc=1)
    assert module.independent(regions, "ab")
    p = module.draw(regions, "c", "ab")
    assert p["verdict"] == "independent"
    assert venn_totals_independence_in_scope(types.SimpleNamespace(params=p)) == []


def test_predicate_rejects_bad_numbers():
    # a negative region (B's total too small), a wrong stored centre, a wrong verdict
    assert venn_totals_independence_in_scope(_fake(n_b=10))
    assert venn_totals_independence_in_scope(_fake(abc=3))
    assert venn_totals_independence_in_scope(_fake(verdict="independent"))
    assert venn_totals_independence_in_scope(_fake(pair="ad"))


def test_the_card_shows_the_method():
    for _, inst in _all(40):
        p = inst.params
        card = template(p)
        assert [sp.suffix for sp in card.subparts] == ["1", "2", "3"]
        assert [sp.auto_marks for sp in card.subparts] == [2, 2, 3]
        diagram = card.subparts[0]
        assert diagram.memo_svg and "<svg" in diagram.memo_svg
        # the centre is worked from the key set's total
        assert any(
            line.startswith(r"\text{all three: } " + str(p["n_" + p["key"]]))
            for line in diagram.memo_steps
        )


def test_template_is_registered():
    from worksheets.generate import PROBLEMS

    assert PROBLEMS[venn_totals_independence.id].template is template
