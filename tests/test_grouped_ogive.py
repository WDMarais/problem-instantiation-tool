"""
Statistics — ``grouped_ogive`` (the shared-stem compound, NSC P2: a frequency
table of marks, its modal class, cumulative frequencies, ogive and median).

The generator's answers are never trusted: the modal class and the running totals
are recounted from the printed table, and the median is checked against a
straight-line reading of the ogive (a curve through the same points can't stray
from it by more than the grading tolerance). Every mark is round-tripped through
the verifier, and the F1 predicate is exercised both ways.
"""

import types

from content.problems.grouped_ogive import grouped_ogive, monotone_cubic, read_x
from content.scope.grouped_ogive import grouped_ogive_in_scope
from problem_instantiation_tool.engine import Engine
from problem_instantiation_tool.registry import InMemoryRegistry
from problem_instantiation_tool.schemas import SolutionAttempt, SubmittedStep

_KEYS = ["modal_class", "cum_first", "cum_last", "median"]
_SEEDS = range(200)


def _eng():
    return Engine(registry=InMemoryRegistry({grouped_ogive.id: grouped_ogive}))


def _rate(inst, overrides=None):
    vals = {key: inst.params[key] for key in _KEYS}
    if overrides:
        vals.update(overrides)
    for key in ("cum_first", "cum_last"):  # a column is submitted as a set
        vals[key] = set(vals[key])
    return inst.verifier.rate(
        SolutionAttempt(steps=[SubmittedStep(vals[key]) for key in _KEYS])
    )


def _linear_median(bounds, cum):
    half = cum[-1] / 2
    prev = 0
    for (a, b), c in zip(zip(bounds, bounds[1:]), cum):
        if c >= half:
            return a + (half - prev) / (c - prev) * (b - a)
        prev = c
    raise AssertionError("n/2 is past the last class")


def test_every_answer_matches_a_recount():
    eng = _eng()
    for seed in _SEEDS:
        p = eng.instantiate(grouped_ogive.id, seed=seed).params
        freqs, bounds = p["freqs"], p["bounds"]
        top = max(range(len(freqs)), key=freqs.__getitem__)
        assert p["modal_class"] == f"{bounds[top]} < x ≤ {bounds[top + 1]}", seed
        running = [sum(freqs[: i + 1]) for i in range(len(freqs))]
        assert list(p["cum_first"]) + list(p["cum_last"]) == running, seed
        assert len(p["cum_first"]) == len(freqs) // 2
        assert abs(p["median"] - _linear_median(bounds, running)) <= 1, seed


def test_the_curve_passes_through_every_point_and_never_falls():
    eng = _eng()
    for seed in range(40):
        pts = eng.instantiate(grouped_ogive.id, seed=seed).params["ogive_points"]
        f = monotone_cubic(pts)
        for x, y in pts:
            assert abs(f(x) - y) < 1e-9, seed
        xs = [pts[0][0] + (pts[-1][0] - pts[0][0]) * i / 400 for i in range(401)]
        ys = [f(x) for x in xs]
        assert all(b >= a - 1e-9 for a, b in zip(ys, ys[1:])), seed


def test_the_source_numbers_reproduce_its_answers():
    # 2026 May/June P2 Q2.1: frequencies 8, 14, 16, 21, 16, 9, 6, 2 on 20–100;
    # cumulative 8 … 92, median 54 (numbers only)
    freqs = [8, 14, 16, 21, 16, 9, 6, 2]
    bounds = list(range(20, 101, 10))
    cum = [sum(freqs[: i + 1]) for i in range(8)]
    assert cum == [8, 22, 38, 59, 75, 84, 90, 92]
    f = monotone_cubic([(20, 0)] + list(zip(bounds[1:], cum)))
    assert round(read_x(f, 46, 20, 100)) == 54


def test_draws_exercise_variety():
    eng = _eng()
    ps = [eng.instantiate(grouped_ogive.id, seed=s).params for s in _SEEDS]
    assert {len(p["freqs"]) for p in ps} == {6, 7, 8}
    assert {p["bounds"][0] for p in ps} == {0, 10, 20, 30}
    assert len({p["modal_class"] for p in ps}) >= 8
    assert len({p["median"] for p in ps}) > 150


def test_all_correct_scores_full_and_a_wrong_answer_loses_only_its_mark():
    eng = _eng()
    for seed in range(10):
        assert _rate(eng.instantiate(grouped_ogive.id, seed=seed)).marks_awarded == 4
    inst = eng.instantiate(grouped_ogive.id, seed=3)
    p = inst.params
    assert _rate(inst, {"median": p["median"] + 1.9}).marks_awarded == 4
    assert _rate(inst, {"median": p["median"] + 3}).marks_awarded == 3
    # the frequencies copied instead of running totals: the column's marks go
    freqs = p["freqs"]
    half = len(p["cum_first"])
    wrong = {"cum_first": tuple(freqs[:half]), "cum_last": tuple(freqs[half:])}
    assert _rate(inst, wrong).marks_awarded == 2
    other = next(lab for lab in p["labels"] if lab != p["modal_class"])
    assert _rate(inst, {"modal_class": other}).marks_awarded == 3
    assert _rate(inst, {"modal_class": "  " + p["modal_class"]}).marks_awarded == 4


# --- F1 predicate (independent, both directions) ----------------------------


def test_every_draw_is_in_scope():
    eng = _eng()
    for seed in _SEEDS:
        inst = eng.instantiate(grouped_ogive.id, seed=seed)
        assert grouped_ogive_in_scope(inst) == [], seed


def _source(**changes):
    p = {
        "bounds": list(range(20, 101, 10)),
        "freqs": [8, 14, 16, 21, 16, 9, 6, 2],
    }
    p.update(changes)
    return types.SimpleNamespace(params=p)


def test_predicate_accepts_the_source_table():
    assert grouped_ogive_in_scope(_source()) == []


def test_predicate_rejects_a_tied_mode():
    (why,) = grouped_ogive_in_scope(_source(freqs=[8, 14, 21, 21, 16, 9, 6, 2]))
    assert "share the largest" in why


def test_predicate_rejects_an_empty_class():
    (why,) = grouped_ogive_in_scope(_source(freqs=[8, 0, 16, 21, 16, 9, 6, 2]))
    assert "positive whole" in why


def test_predicate_rejects_classes_past_100():
    reasons = grouped_ogive_in_scope(_source(bounds=list(range(30, 111, 10))))
    assert any("outside 0–100" in why for why in reasons)


# --- template + registration ------------------------------------------------


def test_template_builds_four_parts_and_is_registered():
    from worksheets.generate import PROBLEMS
    from worksheets.templates.statistics import template_grouped_ogive

    p = _eng().instantiate(grouped_ogive.id, seed=2).params
    for detail in ("full", "short"):
        card = template_grouped_ogive(p, detail=detail)
        assert [sp.marks for sp in card.subparts] == [1, 2, 3, 1]
        assert [sp.auto_marks for sp in card.subparts] == [1, 2, 0, 1]
        assert all(sp.memo_steps for sp in card.subparts)
        # the filled column is the answer: it is in the memo, never the question
        assert not any(sp.display_math for sp in card.subparts)
        assert card.subparts[2].memo_svg
    assert PROBLEMS[grouped_ogive.id].template is template_grouped_ogive


def test_the_paper_slots_take_the_whole_question():
    from worksheets.paper import PAPERS, build_paper, question_of

    rendered = build_paper(PAPERS["2026_mj_p2"], seed=4)
    rows = [rs for rs in rendered if question_of(rs.slot.number) == "2"]
    assert [rs.slot.number for rs in rows] == [
        "2.1",
        "2.1.1",
        "2.1.2",
        "2.1.3",
        "2.1.4",
        "2.2",
    ]
    assert sum(rs.slot.marks for rs in rows) == 10
    assert not any(rs.warnings or rs.mark_warning for rs in rows)
