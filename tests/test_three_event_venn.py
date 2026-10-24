"""
Probability — ``three_event_venn`` (the shared-stem compound, NSC P1 three-event
Venn question).

The generator's regions are never trusted: each instance's *presented* clues are
written as equations in the eight region counts — the total, P(all three) × N, the
given counts, the empty A-and-C-only region, only C + none = 2 none, and
independence, which is linear in the regions once n(B) is fixed — and solved with
SymPy; the solution must be unique and match. All seven marks are round-tripped
through the verifier, and the F1 predicate is exercised both ways.
"""

import types

import sympy

from content.problems.three_event_venn import _TRIPLES, REGIONS, three_event_venn
from content.scope_predicates import three_event_venn_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = ["n_a", "ac_only", "abc", "bc_only", "b_only", "c_only", "none"]
_SEEDS = range(120)


def _eng():
    return Engine(registry=InMemoryRegistry({three_event_venn.id: three_event_venn}))


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    if overrides:
        vals.update(overrides)
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def _solve_from_clues(p) -> dict:
    r = {name: sympy.Symbol(name) for name in REGIONS}
    n, n_b = p["n_total"], p["n_b"]
    n_ab = r["ab_only"] + r["abc"]
    n_a = r["a_only"] + n_ab + r["ac_only"]
    eqs = [
        sum(r.values()) - n,
        r["abc"] - p["p_abc"] * n,
        r["abc"] + r["bc_only"] - p["n_bc"],
        r["ab_only"] - p["ab_only"],
        n_ab + r["bc_only"] + r["b_only"] - n_b,
        r["ac_only"],
        r["c_only"] + r["none"] - 2 * r["none"],
        n_a * n_b - n_ab * n,  # n(A∩B)/N = n(A)/N · n(B)/N
    ]
    sol = sympy.solve(eqs, list(r.values()), dict=True)
    assert len(sol) == 1, sol
    out = {name: sol[0][sym] for name, sym in r.items()}
    out["n_a"] = out["a_only"] + out["ab_only"] + out["abc"] + out["ac_only"]
    return out


def test_every_answer_matches_a_solve_of_the_clues():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(three_event_venn.id, seed=seed).params
        got = _solve_from_clues(p)
        for key in (*REGIONS, "n_a"):
            assert p[key] == got[key], (seed, key)
        assert p["none"] >= 1  # "at least one person in none"


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P1 Q10.2: N = 54, P(all three) = 7/54, n(B∩C) = 9,
    # n(A∩B only) = 2, n(B) = 18 (numbers, not words)
    p = {
        "n_total": 54,
        "p_abc": sympy.Rational(7, 54),
        "n_bc": 9,
        "ab_only": 2,
        "n_b": 18,
    }
    got = _solve_from_clues(p)
    assert got["n_a"] == 27
    assert [got[k] for k in ("ac_only", "abc", "bc_only", "b_only", "c_only")] == [
        0,
        7,
        2,
        7,
        9,
    ]
    assert got["none"] == 9 and got["a_only"] == 18
    assert (54, 27, 18) in _TRIPLES


def test_draws_exercise_variety():
    eng = _eng()
    ps = [eng.instantiate(three_event_venn.id, seed=s).params for s in _SEEDS]
    assert len({(p["n_total"], p["n_a"], p["n_b"]) for p in ps}) > 80
    assert any(p["p_abc"].q != p["n_total"] for p in ps)  # a reduced fraction
    assert any(p["p_abc"].q == p["n_total"] for p in ps)
    assert len(_TRIPLES) > 1000


def test_all_correct_scores_full_and_a_wrong_answer_loses_only_its_mark():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(three_event_venn.id, seed=seed))
        assert r.marks_awarded == 7 == r.marks_possible, seed
    inst = eng.instantiate(three_event_venn.id, seed=3)
    p = inst.params
    # the classic slip: only C and none both set to the whole remainder
    assert _rate(inst, {"none": 2 * p["none"]}).marks_awarded == 6
    assert _rate(inst, {"n_a": p["n_ab"]}).marks_awarded == 6


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(three_event_venn.id, seed=seed)
        assert three_event_venn_in_scope(inst) == []


def _source(**changes):
    p = {
        "n_total": 54,
        "p_abc": sympy.Rational(7, 54),
        "n_bc": 9,
        "ab_only": 2,
        "n_b": 18,
    }
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_accepts_the_source_construction():
    assert three_event_venn_in_scope(_source()) == []


def test_predicate_rejects_a_fractional_count_in_all_three():
    (why,) = three_event_venn_in_scope(_source(p_abc=sympy.Rational(1, 4)))
    assert "not a whole count of people" in why


def test_predicate_rejects_independence_with_no_whole_n_a():
    (why,) = three_event_venn_in_scope(_source(n_b=17))
    assert "independence" in why


def test_predicate_rejects_a_negative_region():
    # only B and C = 6 − 7
    assert "only B and C = -1 is negative" in three_event_venn_in_scope(_source(n_bc=6))


def test_predicate_rejects_an_odd_remainder():
    # N = 36: n(A) = 18, so 27 are in A or B, leaving 9 to halve
    (why,) = three_event_venn_in_scope(_source(n_total=36, p_abc=sympy.Rational(7, 36)))
    assert "odd" in why


def test_predicate_rejects_nobody_in_none():
    # N = 18: n(A) = 9, so all 18 are in A or B
    (why,) = three_event_venn_in_scope(_source(n_total=18, p_abc=sympy.Rational(7, 18)))
    assert "none = 0" in why


# --- template + registration ------------------------------------------------


def test_template_builds_two_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.probability import template_three_event_venn

    p = _eng().instantiate(three_event_venn.id, seed=2).params
    for detail in ("full", "short"):
        card = template_three_event_venn(p, detail=detail)
        assert len(card.subparts) == 2
        assert card.graph_svg and card.graph_svg.count("<circle") == 3
        assert all(sp.memo_steps for sp in card.subparts)
        # the diagram part's memo is the filled diagram, the short memo too
        n_a_part, diagram = card.subparts
        assert n_a_part.memo_svg is None and diagram.memo_svg
    full = template_three_event_venn(p)
    assert [sp.marks for sp in full.subparts] == [3, 6]
    assert [sp.auto_marks for sp in full.subparts] == [1, 6]
    assert three_event_venn.id in PROBLEMS


def test_the_memo_diagram_puts_each_count_in_its_region():
    from math import dist

    from render.venn import _CENTRES, _R, REGION_SPOTS, VennCountsError, filled_venn3

    inside = {
        "a_only": "A",
        "b_only": "B",
        "c_only": "C",
        "ab_only": "AB",
        "ac_only": "AC",
        "bc_only": "BC",
        "abc": "ABC",
        "none": "",
    }
    for region, spot in REGION_SPOTS.items():
        hit = "".join(n for n, c in zip("ABC", _CENTRES) if dist(spot, c) < _R)
        assert hit == inside[region], region
        # room for a two-digit count either side of the spot
        assert all(abs(dist(spot, c) - _R) > 15 for c in _CENTRES), region
    p = _eng().instantiate(three_event_venn.id, seed=5).params
    svg = filled_venn3({r: p[r] for r in REGIONS})
    for r in REGIONS:
        assert f">{p[r]}</text>" in svg
    try:
        filled_venn3({r: p[r] for r in REGIONS if r != "none"})
    except VennCountsError:
        pass
    else:
        raise AssertionError("a missing region must be refused")


def test_the_paper_memo_shows_the_filled_diagram():
    from worksheets.paper import DRAFT_PAPERS, build_paper, render_paper_html

    spec = DRAFT_PAPERS["2026_mj_p1"]
    rendered = build_paper(spec, seed=4)
    (row,) = [rs for rs in rendered if rs.slot.number == "10.2.2"]
    assert row.memo_svg and row.memo_svg.count("<circle") == 3
    page = render_paper_html(spec, rendered, seed=4)
    assert page.count('class="memo-figure"') == 1
