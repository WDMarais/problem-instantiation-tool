"""
Calculus — ``cubic_graph_analysis`` (a cubic read off its graph).

The generator's arithmetic is never trusted: each instance is re-derived from the
*presented* f with independent SymPy — f′'s roots by ``solve``, the sign regions
of f′, f″ and f′·f″ by ``solveset``, the k range by counting real roots of
f(x) = k across sample values, and g(x) = f(x − h) by substitution — then all
eight marks are round-tripped through the verifier. The F1 predicate is exercised
both ways.
"""

import types

import sympy

from content.problems.cubic_graph_analysis import cubic_graph_analysis
from content.scope_predicates import cubic_graph_analysis_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_x = sympy.Symbol("x")
_KEYS = [
    "derivative_roots",
    "f_prime_set",
    "inflection_x",
    "concave_set",
    "k_set",
    "shifted_set",
    "product_set",
    "derivative_roots",  # the paper-only stationary_x, one mark for both
]
_SEEDS = range(150)
_R = sympy.S.Reals


def _eng():
    return Engine(
        registry=InMemoryRegistry({cubic_graph_analysis.id: cubic_graph_analysis})
    )


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    if overrides:
        vals.update(overrides)
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def _independent(p) -> dict:
    f = p["f_expanded"]
    f1, f2 = sympy.diff(f, _x), sympy.diff(f, _x, 2)
    infl = sympy.solve(f2, _x)[0]
    sign = sympy.Lt if p["sign_ask"] == "<" else sympy.Gt
    concave = sympy.Gt if p["concave_ask"] == "up" else sympy.Lt
    h = p["h"]
    return {
        "derivative_roots": frozenset(sympy.solve(f1, _x)),
        "f_prime_set": sympy.solveset(sign(f1, 0), _x, _R),
        "inflection_x": infl,
        "concave_set": sympy.solveset(concave(f2, 0), _x, _R),
        "shifted_set": sympy.solveset(sympy.diff(f.subs(_x, _x - h), _x) > 0, _x, _R),
        "product_set": sympy.solveset(f1 * f2 < 0, _x, _R),
    }


def _three_roots(f, k) -> bool:
    return (
        len(sympy.real_roots(sympy.Poly(f - k, _x))) == 3
        and len(set(sympy.real_roots(sympy.Poly(f - k, _x)))) == 3
    )


# --- generator correctness (independently re-derived) -----------------------


def test_every_answer_matches_an_independent_solve():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(cubic_graph_analysis.id, seed=seed).params
        for key, want in _independent(p).items():
            assert p[key] == want, (seed, key, p[key], want)


def test_the_k_range_is_where_three_distinct_roots_are():
    eng = _eng()
    for seed in range(40):
        p = eng.instantiate(cubic_graph_analysis.id, seed=seed).params
        f, ks = p["f_expanded"], p["k_set"]
        # f(x) = k directly, or f(x) + k = 0, i.e. f(x) = −k
        level = (lambda k: k) if p["k_form"] == "equals" else (lambda k: -k)
        lo, hi = int(ks.inf), int(ks.sup)
        for k in range(lo - 2, hi + 3):
            assert _three_roots(f, level(k)) == (lo < k < hi), (seed, k)


def test_the_printed_turning_points_are_fs():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(cubic_graph_analysis.id, seed=seed).params
        f = p["f_expanded"]
        assert f.subs(_x, p["t1"]) == p["y1"] and f.subs(_x, p["t2"]) == p["y2"]
        assert all(int(c) == c for c in sympy.Poly(f, _x).all_coeffs())


def test_draws_exercise_every_mode():
    eng = _eng()
    seen = {k: set() for k in ("a", "sign_ask", "concave_ask", "k_form", "gap")}
    for seed in _SEEDS:
        p = eng.instantiate(cubic_graph_analysis.id, seed=seed).params
        for k in ("a", "sign_ask", "concave_ask", "k_form"):
            seen[k].add(p[k])
        seen["gap"].add(p["t2"] - p["t1"])
    assert seen["a"] == {-2, -1, 1, 2}
    assert seen["sign_ask"] == {"<", ">"}
    assert seen["concave_ask"] == {"up", "down"}
    assert seen["k_form"] == {"equals", "plus"}
    assert seen["gap"] == {2, 4}


# --- verifier round trip ----------------------------------------------------


def test_all_correct_scores_full_nine():
    eng = _eng()
    for seed in range(20):
        r = _rate(eng.instantiate(cubic_graph_analysis.id, seed=seed))
        assert r.marks_awarded == 9 == r.marks_possible, seed


def test_one_turning_point_earns_one_of_two_and_none_of_the_one_mark_part():
    inst = _eng().instantiate(cubic_graph_analysis.id, seed=3)
    one = frozenset({inst.params["t1"]})
    assert _rate(inst, {"derivative_roots": one}).marks_awarded == 9 - 1 - 1


def test_the_wrong_side_of_the_inflection_loses_its_mark():
    inst = _eng().instantiate(cubic_graph_analysis.id, seed=3)
    p = inst.params
    other = p["concave_up_set" if p["concave_ask"] == "down" else "concave_down_set"]
    assert _rate(inst, {"concave_set": other}).marks_awarded == 8


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(cubic_graph_analysis.id, seed=seed)
        assert cubic_graph_analysis_in_scope(inst) == []


def _fake(a, t1, t2, d, printed=None):
    f = sympy.expand(sympy.integrate(3 * a * (_x - t1) * (_x - t2), _x) + d)
    y1, y2 = printed or (f.subs(_x, t1), f.subs(_x, t2))
    return types.SimpleNamespace(
        params={"f_expanded": f, "t1": t1, "t2": t2, "y1": y1, "y2": y2}
    )


def test_predicate_accepts_a_well_posed_construction():
    assert cubic_graph_analysis_in_scope(_fake(1, -1, 1, 2)) == []


def test_predicate_rejects_a_half_integer_inflection():
    assert cubic_graph_analysis_in_scope(_fake(2, 0, 1, 0))  # x = 1/2


def test_predicate_rejects_misprinted_turning_points():
    assert cubic_graph_analysis_in_scope(_fake(1, -1, 1, 2, printed=(5, 0)))


def test_predicate_rejects_a_graph_off_the_printable_scale():
    assert cubic_graph_analysis_in_scope(_fake(1, -3, 3, 0))  # y = ±54


def test_predicate_rejects_non_integer_coefficients():
    f = sympy.Rational(1, 2) * _x**3 - 6 * _x  # f′ roots ±2, but half-coefficients
    inst = types.SimpleNamespace(
        params={"f_expanded": f, "t1": -2, "t2": 2, "y1": 8, "y2": -8}
    )
    assert cubic_graph_analysis_in_scope(inst)


# --- template + registration ------------------------------------------------


def test_template_builds_seven_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.calculus import template_cubic_graph_analysis

    p = _eng().instantiate(cubic_graph_analysis.id, seed=2).params
    for detail in ("full", "short"):
        card = template_cubic_graph_analysis(p, detail=detail)
        assert len(card.subparts) == 7
        assert card.graph_svg
        assert all(sp.memo_steps for sp in card.subparts)
    full = template_cubic_graph_analysis(p)
    assert sum(sp.auto_marks for sp in full.subparts) == 8
    assert sum(sp.marks for sp in full.subparts) == 15
    assert cubic_graph_analysis.id in PROBLEMS


def test_the_one_mark_part_is_on_papers_only():
    from worksheets.paper import DRAFT_PAPERS, PAPERS, build_paper
    from worksheets.templates.calculus import template_cubic_graph_analysis

    p = _eng().instantiate(cubic_graph_analysis.id, seed=2).params
    card = template_cubic_graph_analysis(p)
    assert "stationary_x" not in [sp.part for sp in card.subparts]
    (alias,) = card.paper_parts
    assert (alias.part, alias.marks, alias.auto_marks) == ("stationary_x", 1, 1)
    # 2026 May/June 7.3.1 picks it; 2024 Nov 9.2 keeps the two-mark part
    rows = build_paper(PAPERS["2026_mj_p1"], seed=4)
    q73 = [rs for rs in rows if rs.slot.number.startswith("7.3")]
    assert [(rs.slot.number, rs.slot.marks) for rs in q73] == [
        ("7.3", 0),
        ("7.3.1", 1),
        ("7.3.2", 2),
        ("7.3.3", 2),
    ]
    assert not any(rs.warnings or rs.mark_warning for rs in q73)
    rows = build_paper(DRAFT_PAPERS["2024_nov_p1"], seed=4)
    (q92,) = [rs for rs in rows if rs.slot.number == "9.2"]
    assert (q92.slot.marks, q92.auto_marks) == (2, 2)
