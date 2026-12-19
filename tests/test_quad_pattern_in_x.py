"""
Sequences — ``quad_pattern_in_x`` (the shared-stem compound, NSC P1 quadratic
pattern with x in its terms).

The generator's answers are never trusted: each instance's printed terms are solved
for x with SymPy (equal second differences), the general term is fitted to the four
terms at that x, and the last part's n is found by adding first differences one at a
time. All three answers are round-tripped through the verifier, and the F1 predicate
is exercised both ways.
"""

import types

import sympy

from content.problems.quad_pattern_in_x import first_past, quad_pattern_in_x
from content.scope.quad_pattern_in_x import quad_pattern_in_x_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = ["x", "general_term", "n_answer"]
_SEEDS = range(150)
_x, _n = sympy.symbols("x n")


def _eng():
    return Engine(registry=InMemoryRegistry({quad_pattern_in_x.id: quad_pattern_in_x}))


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    if overrides:
        vals.update(overrides)
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def _solve(p) -> dict:
    t = [pi * _x + qi for pi, qi in zip(p["ps"], p["qs"], strict=True)]
    (x,) = sympy.solve(t[2] - 2 * t[1] + t[0] - (t[3] - 2 * t[2] + t[1]), _x)
    v = [term.subs(_x, x) for term in t]
    a, b, c = sympy.symbols("a b c")
    fit = sympy.solve([a * k**2 + b * k + c - v[k - 1] for k in (1, 2, 3)], [a, b, c])
    general = fit[a] * _n**2 + fit[b] * _n + fit[c]
    assert general.subs(_n, 4) == v[3]  # the fourth term is on it too
    diffs, total, count = [], 0, 0
    while True:
        count += 1
        total += general.subs(_n, count + 1) - general.subs(_n, count)
        diffs.append(total)
        if (total < p["target"]) if fit[a] < 0 else (total > p["target"]):
            break
    return {"x": x, "general_term": general, "n_answer": count}


def test_every_answer_matches_a_solve_of_the_printed_terms():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(quad_pattern_in_x.id, seed=seed).params
        got = _solve(p)
        assert p["x"] == got["x"], seed
        assert sympy.expand(p["general_term"] - got["general_term"]) == 0, seed
        assert p["n_answer"] == got["n_answer"], seed


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P1 Q2.2: at x = −2 the terms are −1; 8; 11; 8, and the
    # target is −1 380 (numbers, not words)
    general = -3 * _n**2 + 18 * _n - 16
    assert [general.subs(_n, k) for k in range(1, 5)] == [-1, 8, 11, 8]
    assert first_past(-3, 18, -1380) == 24


def test_draws_exercise_variety():
    eng = _eng()
    ps = [eng.instantiate(quad_pattern_in_x.id, seed=s).params for s in _SEEDS]
    assert len({(p["a"], p["b"], p["c"]) for p in ps}) > 120
    assert {p["a"] > 0 for p in ps} == {True, False}  # less than and greater than
    assert {sum(1 for q in p["ps"] if q) for p in ps} == {2, 3}
    assert len({p["x"] for p in ps}) == 12
    assert len({p["n_answer"] for p in ps}) > 25


def test_all_correct_scores_full_and_a_wrong_answer_loses_only_its_marks():
    eng = _eng()
    for seed in range(10):
        r = _rate(eng.instantiate(quad_pattern_in_x.id, seed=seed))
        assert r.marks_awarded == 5 == r.marks_possible, seed
    inst = eng.instantiate(quad_pattern_in_x.id, seed=3)
    p = inst.params
    # the classic slip: the critical value rounded down, not the next whole n
    assert _rate(inst, {"n_answer": p["n_answer"] - 1}).marks_awarded == 4
    assert _rate(inst, {"general_term": p["general_term"] + 1}).marks_awarded == 2


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(quad_pattern_in_x.id, seed=seed)
        assert quad_pattern_in_x_in_scope(inst) == [], seed


def _source(**changes):
    # the source's terms at x = −2, written with x as 2x + 3 ; 8 ; −x + 9 ; 8
    p = {"ps": [2, 0, -1, 0], "qs": [3, 8, 9, 8], "target": -1380}
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_accepts_the_source_construction():
    assert quad_pattern_in_x_in_scope(_source()) == []


def test_predicate_rejects_terms_whose_x_cancels():
    # p₁ − 3p₂ + 3p₃ − p₄ = 0: every x satisfies the equation
    (why,) = quad_pattern_in_x_in_scope(_source(ps=[1, 1, 1, 1]))
    assert "not one value" in why


def test_predicate_rejects_a_pattern_that_is_not_quadratic():
    # at x = 1 the terms are 3; 5; 7; 9
    (why,) = quad_pattern_in_x_in_scope(_source(ps=[2, 0, 0, 0], qs=[1, 5, 7, 9]))
    assert "not quadratic" in why


def test_predicate_rejects_a_target_of_the_wrong_sign():
    # a positive target for falling differences: both critical values positive,
    # and the sums pass it after one difference, not at the larger root
    reasons = quad_pattern_in_x_in_scope(_source(target=5))
    assert any("not negative" in why for why in reasons)


# --- template + registration ------------------------------------------------


def test_template_builds_three_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.sequences import template_quad_pattern_in_x

    p = _eng().instantiate(quad_pattern_in_x.id, seed=2).params
    for detail in ("full", "short"):
        card = template_quad_pattern_in_x(p, detail=detail)
        assert [sp.marks for sp in card.subparts] == [4, 3, 4]
        assert [sp.auto_marks for sp in card.subparts] == [1, 3, 1]
        assert all(sp.memo_steps for sp in card.subparts)
    assert "x" in template_quad_pattern_in_x(p).display_math
    assert PROBLEMS[quad_pattern_in_x.id].template is template_quad_pattern_in_x


def test_the_paper_slot_takes_the_whole_question():
    from worksheets.paper import PAPERS, build_paper

    rendered = build_paper(PAPERS["2026_mj_p1"], seed=4)
    rows = [rs for rs in rendered if rs.slot.number.startswith("2.2")]
    assert [rs.slot.number for rs in rows] == ["2.2", "2.2.1", "2.2.2", "2.2.3"]
    assert [rs.slot.marks for rs in rows[1:]] == [4, 3, 4]
    assert not any(rs.warnings or rs.mark_warning for rs in rows)


# --- the problem model ---------------------------------------------------------


def _model(seed):
    from content.problems.quad_pattern_in_x import model

    return model(_eng().instantiate(quad_pattern_in_x.id, seed=seed).params)


def test_each_ask_answers_its_parts_graded_keys():
    by_part: dict[str, list[str]] = {}
    for s in quad_pattern_in_x.verifier_spec:
        by_part.setdefault(s["part"], []).append(s["param_key"])
    m = _model(1)
    assert [a.key for a in m.asks] == ["x", "general", "n_sum"]
    for a in m.asks:
        assert list(a.answers) == by_part[a.key], a.key


def test_replaying_the_ops_gives_every_stored_result():
    from content.problems.quad_pattern_in_x import OPS
    from problem_instantiation_tool.model import replay, same

    for seed in _SEEDS:
        m = _model(seed)
        got = replay(m, OPS)
        for name, value in m.results().items():
            assert same(got[name], value), (seed, name)


def test_the_first_n_past_matches_counting():
    # the op solves the quadratic inequality; first_past counts sums one by one
    from content.steps.sequences import first_n_past

    n = sympy.Symbol("n")
    for seed in _SEEDS:
        p = _eng().instantiate(quad_pattern_in_x.id, seed=seed).params
        a, b, k = p["a"], p["b"], p["target"]
        assert first_n_past(a * n**2 + (2 * a + b) * n, k) == first_past(a, b, k)


def test_a_slip_in_b_is_followed_through_to_the_general_term():
    # numbers only: 3a + b = T₂ − T₁ solved as b = (T₂ − T₁) + 3a; c and Tₙ worked
    # honestly from that b earn follow-through. (A slip in x itself usually leaves
    # terms with no constant second difference, so there is no Tₙ to follow.)
    from content.problems.quad_pattern_in_x import OPS
    from problem_instantiation_tool.model import check

    m = _model(1)
    got = m.results()
    a, f1, t1 = got["a"], got["f1"], got["t1"]
    b = f1 + 3 * a
    c = t1 - a - b
    n = sympy.Symbol("n")
    typed = {"b": b, "c": c, "general_term": a * n**2 + b * n + c}
    status = {
        v.name: v.status
        for v in check(m, OPS, typed)
        if v.ask == "general" and v.name in typed
    }
    assert status == {
        "b": "wrong",
        "c": "follow_through",
        "general_term": "follow_through",
    }
